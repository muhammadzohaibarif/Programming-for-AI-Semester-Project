"""Higher-level operations used by the web app: students, photos and face recognition."""
import re
import shutil
import threading
import time
from collections import Counter
from datetime import datetime
from pathlib import Path

import numpy as np

import config
import database
import face_engine
from enrollment import parse_folder_name

ROLL_RE = re.compile(r"^[A-Za-z0-9.\-]{1,30}$")
_dlib_lock = threading.Lock()  # dlib models are not meant to run in parallel threads
_cache = {"key": None, "enc": [], "ids": []}


class ServiceError(Exception):
    """A problem the user can fix (shown as a message in the web app)."""


# ------------------------------------------------------------------ settings
def apply_settings():
    s = database.all_settings()
    try:
        config.TOLERANCE = min(0.8, max(0.2, float(s["tolerance"])))
        config.UPSAMPLE = min(3, max(1, int(s["upsample"])))
        config.LOW_ATTENDANCE_PERCENT = min(100, max(1, int(float(s["low_attendance"]))))
    except ValueError:
        pass
    config.DETECTION_MODEL = s["detection_model"] if s["detection_model"] in ("hog", "cnn") else "hog"


# ------------------------------------------------------------------ images
def decode_image(data, max_side=None):
    """Bytes -> (bgr, rgb) numpy images. EXIF rotation is applied; big photos are shrunk."""
    import cv2

    bgr = cv2.imdecode(np.frombuffer(data, np.uint8), cv2.IMREAD_COLOR)
    if bgr is None:
        raise ValueError("Not a valid image")
    h, w = bgr.shape[:2]
    if max_side and max(h, w) > max_side:
        scale = max_side / max(h, w)
        bgr = cv2.resize(bgr, (int(w * scale), int(h * scale)), interpolation=cv2.INTER_AREA)
    rgb = np.ascontiguousarray(cv2.cvtColor(bgr, cv2.COLOR_BGR2RGB))
    return bgr, rgb


def encode_jpeg(bgr, quality=92):
    import cv2
    ok, buf = cv2.imencode(".jpg", bgr, [cv2.IMWRITE_JPEG_QUALITY, quality])
    if not ok:
        raise ValueError("Could not encode image")
    return buf.tobytes()


# ------------------------------------------------------------------ encodings cache
def get_encodings():
    path = config.ENCODINGS_FILE
    if not path.exists():
        return [], []
    stat = path.stat()
    key = (stat.st_mtime_ns, stat.st_size)
    if _cache["key"] != key:
        enc, ids = face_engine.load_encodings_or_empty()
        _cache.update(key=key, enc=enc, ids=ids)
    return _cache["enc"], _cache["ids"]


def _invalidate():
    _cache["key"] = None


# ------------------------------------------------------------------ students and photos
def clean_name(name):
    return re.sub(r"[^\w .\-]|_", "", (name or "")).strip()[:60]


def student_folder(roll):
    if not config.DATASET_DIR.is_dir():
        return None
    for p in config.DATASET_DIR.iterdir():
        if p.is_dir() and parse_folder_name(p.name)[0] == roll:
            return p
    return None


def photos_in(folder):
    if not folder:
        return []
    return sorted(p for p in folder.iterdir() if p.suffix.lower() in config.IMAGE_EXTENSIONS)


def students_overview():
    counts = Counter(get_encodings()[1])
    _, rows = database.summary_range()
    percent = {r["roll_no"]: r["percent"] for r in rows}
    out = []
    for s in database.list_students():
        roll = s["roll_no"]
        out.append({**s, "photos": len(photos_in(student_folder(roll))),
                    "encodings": counts.get(roll, 0), "percent": percent.get(roll, 0.0)})
    return out


def create_student(roll, name, section=""):
    roll, name, section = (roll or "").strip(), clean_name(name), (section or "").strip()[:30]
    if not ROLL_RE.match(roll):
        raise ServiceError("Roll number can use letters, numbers, dot and hyphen only (max 30 characters).")
    if not name:
        raise ServiceError("Student name is required.")
    if database.get_student(roll) or student_folder(roll):
        raise ServiceError(f"Roll number {roll} already exists.")
    config.DATASET_DIR.mkdir(parents=True, exist_ok=True)
    (config.DATASET_DIR / f"{roll}_{name}").mkdir()
    database.add_student(roll, name, section)
    return database.get_student(roll)


def update_student(roll, name, section=""):
    student = database.get_student(roll)
    if not student:
        raise ServiceError("Student not found.")
    name, section = clean_name(name), (section or "").strip()[:30]
    if not name:
        raise ServiceError("Student name is required.")
    folder = student_folder(roll)
    if folder and name != student["name"]:
        target = folder.with_name(f"{roll}_{name}")
        if target.exists():
            raise ServiceError("A folder with that name already exists.")
        folder.rename(target)
    database.update_student(roll, name, section)
    return database.get_student(roll)


def delete_student(roll):
    if not database.get_student(roll):
        raise ServiceError("Student not found.")
    folder = student_folder(roll)
    if folder:
        shutil.rmtree(folder, ignore_errors=True)
    face_engine.remove_student_encodings(roll)
    _invalidate()
    database.delete_student(roll)


def add_photos(roll, blobs):
    """Validate uploaded photos (exactly one face each), save them and update the encodings."""
    if not database.get_student(roll):
        raise ServiceError("Student not found.")
    folder = student_folder(roll)
    if folder is None:
        folder = config.DATASET_DIR / f"{roll}_{database.get_student(roll)['name']}"
        folder.mkdir(parents=True, exist_ok=True)
    used, rejected, new_encodings = 0, [], []
    stamp = int(time.time() * 1000)
    for i, data in enumerate(blobs):
        try:
            bgr, rgb = decode_image(data, 1280)
        except ValueError:
            rejected.append({"index": i + 1, "reason": "not a valid image"})
            continue
        with _dlib_lock:
            faces = face_engine.encode_faces(rgb)
        if len(faces) != 1:
            reason = "no face found" if not faces else f"{len(faces)} faces found (need exactly 1)"
            rejected.append({"index": i + 1, "reason": reason})
            continue
        (folder / f"web_{stamp}_{i}.jpg").write_bytes(encode_jpeg(bgr))
        new_encodings.append(faces[0])
        used += 1
    if new_encodings:
        face_engine.add_student_encodings(roll, new_encodings)
        _invalidate()
    total = Counter(face_engine.load_encodings_or_empty()[1]).get(roll, 0)
    return {"used": used, "rejected": rejected, "encodings": total}


def _encode_folder(folder):
    encodings = []
    for img in photos_in(folder):
        try:
            _, rgb = decode_image(img.read_bytes(), 1280)
        except ValueError:
            continue
        with _dlib_lock:
            faces = face_engine.encode_faces(rgb)
        if len(faces) == 1:
            encodings.append(faces[0])
    return encodings


def delete_photo(roll, filename):
    folder = student_folder(roll)
    path = folder / Path(filename).name if folder else None
    if not path or not path.is_file():
        raise ServiceError("Photo not found.")
    path.unlink()
    face_engine.set_student_encodings(roll, _encode_folder(folder))
    _invalidate()


def rebuild_all():
    """Re-read every photo in dataset/ and rebuild all encodings (also adds folders as students)."""
    if not config.DATASET_DIR.is_dir():
        raise ServiceError("The dataset folder does not exist.")
    encodings, ids, report = [], [], []
    for folder in sorted(p for p in config.DATASET_DIR.iterdir() if p.is_dir()):
        roll, name = parse_folder_name(folder.name)
        database.add_student(roll, name)
        found = _encode_folder(folder)
        encodings += found
        ids += [roll] * len(found)
        report.append({"roll_no": roll, "name": name, "used": len(found),
                       "photos": len(photos_in(folder))})
    face_engine.save_encodings(encodings, ids)
    _invalidate()
    return {"students": len(report), "encodings": len(encodings), "report": report}


# ------------------------------------------------------------------ recognition
def recognize(rgb, mark=True, source="live", when=None):
    """Find and identify every face in an RGB image; optionally mark attendance."""
    known_enc, known_ids = get_encodings()
    with _dlib_lock:
        boxes = face_engine.detect_faces(rgb)
        encodings = face_engine.encode_faces(rgb, boxes)
    names = database.get_students()
    items = []
    for box, enc in zip(boxes, encodings):
        roll, distance = face_engine.best_match(enc, known_enc, known_ids)
        if roll not in names:
            roll = None
        item = {"box": [int(v) for v in box], "distance": round(float(distance), 3),
                "confidence": round(max(0.0, 1 - float(distance)), 3),
                "roll": roll, "name": names.get(roll, "Unknown"),
                "status": "unknown" if roll is None else "match"}
        items.append(item)
    seen = set()
    for item in sorted((i for i in items if i["roll"]), key=lambda i: i["distance"]):
        if item["roll"] in seen:
            item["status"] = "duplicate"  # same student matched by a second face in this image
            continue
        seen.add(item["roll"])
        if mark:
            newly = database.mark_present(item["roll"], confidence=item["confidence"],
                                          when=when, source=source)
            item["status"] = "marked" if newly else "already"
    return items


COLORS = {"marked": (160, 212, 45), "already": (255, 140, 79), "match": (255, 140, 79),
          "duplicate": (77, 184, 255), "unknown": (115, 93, 255)}  # BGR


def annotate(bgr, items):
    import cv2
    image = bgr.copy()
    thick = max(2, round(max(image.shape[:2]) / 500))
    scale = max(0.5, max(image.shape[:2]) / 1600)
    for item in items:
        top, right, bottom, left = item["box"]
        color = COLORS.get(item["status"], (255, 255, 255))
        cv2.rectangle(image, (left, top), (right, bottom), color, thick)
        label = item["name"] if item["roll"] else "Unknown"
        label = f"{label} {item['confidence']:.0%}" if item["roll"] else label
        (tw, th), _ = cv2.getTextSize(label, cv2.FONT_HERSHEY_SIMPLEX, scale, thick)
        cv2.rectangle(image, (left, bottom), (left + tw + 12, bottom + th + 14), color, cv2.FILLED)
        cv2.putText(image, label, (left + 6, bottom + th + 6), cv2.FONT_HERSHEY_SIMPLEX,
                    scale, (20, 12, 8), thick)
    return image


def scan_photo(data, date_str=None):
    """Recognize a class photo, mark attendance for the date, save an annotated copy."""
    try:
        bgr, rgb = decode_image(data, 1800)
    except ValueError:
        raise ServiceError("That file is not a valid image.")
    when = None
    if date_str:
        try:
            when = datetime.combine(datetime.strptime(date_str, "%Y-%m-%d").date(), datetime.now().time())
        except ValueError:
            raise ServiceError("Invalid date.")
    items = recognize(rgb, mark=True, source="photo", when=when)
    config.OUTPUT_DIR.mkdir(parents=True, exist_ok=True)
    name = f"scan_{datetime.now().strftime('%Y%m%d_%H%M%S')}.jpg"
    (config.OUTPUT_DIR / name).write_bytes(encode_jpeg(annotate(bgr, items), 90))
    return items, name
