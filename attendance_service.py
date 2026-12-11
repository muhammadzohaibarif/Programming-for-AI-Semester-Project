"""Marks attendance from a class photo or from the live webcam."""
from pathlib import Path

import config
import database
import face_engine


def _draw(image_bgr, box, label, known):
    import cv2
    top, right, bottom, left = box
    color = (0, 170, 0) if known else (0, 0, 220)
    cv2.rectangle(image_bgr, (left, top), (right, bottom), color, 2)
    cv2.rectangle(image_bgr, (left, bottom), (right, bottom + 28), color, cv2.FILLED)
    cv2.putText(image_bgr, label, (left + 4, bottom + 20), cv2.FONT_HERSHEY_SIMPLEX, 0.6, (255, 255, 255), 2)


def mark_from_photo(photo_path, save_annotated=True):
    """Detect and recognize every face in a photo, mark attendance, return a result dict."""
    photo_path = Path(photo_path)
    if not photo_path.exists():
        raise SystemExit(f"Photo not found: {photo_path}")

    database.init_db()
    known_enc, known_ids = face_engine.load_encodings()
    names = database.get_students()

    rgb = face_engine.load_image(photo_path)
    boxes = face_engine.detect_faces(rgb)
    encs = face_engine.encode_faces(rgb, boxes)
    print(f"Faces detected: {len(boxes)}")

    best = {}      # roll_no -> best (smallest) distance seen in this photo
    labeled = []   # (box, label, known)
    unknown = 0
    for box, enc in zip(boxes, encs):
        roll, dist = face_engine.best_match(enc, known_enc, known_ids)
        if roll is None:
            unknown += 1
            labeled.append((box, f"Unknown ({1 - dist:.0%})", False))
        else:
            best[roll] = min(dist, best.get(roll, 1.0))
            labeled.append((box, f"{names.get(roll, roll)} ({1 - dist:.0%})", True))

    newly, already = [], []
    for roll in sorted(best):
        (newly if database.mark_present(roll, confidence=round(1 - best[roll], 3)) else already).append(roll)

    for roll in newly:
        print(f"  PRESENT  {roll:<6}{names.get(roll, ''):<20}confidence {1 - best[roll]:.0%}")
    for roll in already:
        print(f"  already marked today: {roll} {names.get(roll, '')}")
    if unknown:
        print(f"  {unknown} unknown face(s) not marked")

    out_file = None
    if save_annotated:
        try:
            import cv2
            bgr = cv2.cvtColor(rgb, cv2.COLOR_RGB2BGR)
            for box, label, known in labeled:
                _draw(bgr, box, label, known)
            config.OUTPUT_DIR.mkdir(exist_ok=True)
            out_file = config.OUTPUT_DIR / f"annotated_{photo_path.stem}.jpg"
            cv2.imwrite(str(out_file), bgr)
            print(f"Annotated photo saved: {out_file}")
        except ImportError:
            print("OpenCV not installed: annotated photo skipped.")

    return {"faces": len(boxes), "newly_marked": newly, "already_marked": already,
            "unknown": unknown, "annotated_file": out_file}


def mark_from_webcam():
    """Live recognition. Press q in the video window to stop."""
    import cv2

    database.init_db()
    known_enc, known_ids = face_engine.load_encodings()
    names = database.get_students()

    cam = cv2.VideoCapture(config.WEBCAM_INDEX)
    if not cam.isOpened():
        raise SystemExit("Could not open the webcam. Check config.WEBCAM_INDEX.")

    scale = config.WEBCAM_SCALE
    back = 1 / scale
    frame_no, last = 0, []
    print("Webcam running. Press q to stop.")
    while True:
        ok, frame = cam.read()
        if not ok:
            break
        if frame_no % config.PROCESS_EVERY_N_FRAMES == 0:
            small = cv2.resize(frame, (0, 0), fx=scale, fy=scale)
            rgb = cv2.cvtColor(small, cv2.COLOR_BGR2RGB)
            boxes = face_engine.detect_faces(rgb)
            encs = face_engine.encode_faces(rgb, boxes)
            last = []
            for box, enc in zip(boxes, encs):
                roll, dist = face_engine.best_match(enc, known_enc, known_ids)
                big_box = tuple(int(v * back) for v in box)
                if roll is None:
                    last.append((big_box, "Unknown", False))
                else:
                    if database.mark_present(roll, confidence=round(1 - dist, 3)):
                        print(f"  PRESENT  {roll} {names.get(roll, '')}")
                    last.append((big_box, names.get(roll, roll), True))
        for box, label, known in last:
            _draw(frame, box, label, known)
        cv2.imshow("Attendance (q to quit)", frame)
        if cv2.waitKey(1) & 0xFF == ord("q"):
            break
        frame_no += 1
    cam.release()
    cv2.destroyAllWindows()
