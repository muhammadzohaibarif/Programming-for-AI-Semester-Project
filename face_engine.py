"""Modules 2-4 - Face detector, encoder and matcher.

Uses the pretrained dlib models inside the `face_recognition` library:
  * detector: HOG (fast, CPU) or CNN
  * encoder : ResNet that turns a face into a vector of 128 numbers
  * matcher : Euclidean distance between two vectors; same person if distance <= TOLERANCE
Everything runs offline once the package is installed.
"""
import pickle

import config


def _fr():
    """Import face_recognition only when needed, with a clear message if it is missing."""
    try:
        import face_recognition
        return face_recognition
    except ImportError:
        raise SystemExit(
            "face_recognition is not installed. Run:  pip install -r requirements.txt\n"
            "(on Windows, dlib may need CMake and Visual Studio Build Tools - see README.md)"
        )


def load_image(path):
    return _fr().load_image_file(str(path))


def detect_faces(rgb_image):
    """Return a list of face boxes (top, right, bottom, left)."""
    return _fr().face_locations(rgb_image, number_of_times_to_upsample=config.UPSAMPLE,
                                model=config.DETECTION_MODEL)


def encode_faces(rgb_image, locations=None):
    """Return one 128-number encoding per face."""
    return _fr().face_encodings(rgb_image, known_face_locations=locations)


def best_match(encoding, known_encodings, known_ids):
    """Return (roll_no or None, distance). None means 'Unknown'."""
    if not known_encodings:
        return None, 1.0
    distances = _fr().face_distance(known_encodings, encoding)
    best = int(distances.argmin())
    distance = float(distances[best])
    if distance <= config.TOLERANCE:
        return known_ids[best], distance
    return None, distance


def save_encodings(encodings, ids):
    with open(config.ENCODINGS_FILE, "wb") as f:
        pickle.dump({"encodings": encodings, "ids": ids}, f)


def load_encodings():
    if not config.ENCODINGS_FILE.exists():
        raise SystemExit("No encodings found. Run:  python main.py enroll")
    with open(config.ENCODINGS_FILE, "rb") as f:
        data = pickle.load(f)
    return data["encodings"], data["ids"]


# ---------------------------------------------------------------- helpers used by the web app
def load_encodings_or_empty():
    """Like load_encodings() but returns empty lists instead of exiting when nothing is saved yet."""
    if not config.ENCODINGS_FILE.exists():
        return [], []
    with open(config.ENCODINGS_FILE, "rb") as f:
        data = pickle.load(f)
    return list(data["encodings"]), list(data["ids"])


def set_student_encodings(roll, new_encodings):
    """Replace all stored encodings of one student."""
    encodings, ids = load_encodings_or_empty()
    keep = [(e, i) for e, i in zip(encodings, ids) if i != roll]
    encodings = [e for e, _ in keep] + list(new_encodings)
    ids = [i for _, i in keep] + [roll] * len(new_encodings)
    save_encodings(encodings, ids)


def add_student_encodings(roll, new_encodings):
    """Append encodings for one student (keeps the ones already stored)."""
    encodings, ids = load_encodings_or_empty()
    save_encodings(encodings + list(new_encodings), ids + [roll] * len(new_encodings))


def remove_student_encodings(roll):
    set_student_encodings(roll, [])
