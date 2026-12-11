"""Settings for the attendance backend. Change values here, not in the other files."""
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent

DATASET_DIR = BASE_DIR / "dataset"            # one folder per student: <roll>_<name>/
CLASS_PHOTOS_DIR = BASE_DIR / "class_photos"  # class photos used to mark attendance
OUTPUT_DIR = BASE_DIR / "output"              # annotated photos and exported reports
DB_FILE = BASE_DIR / "attendance.db"
ENCODINGS_FILE = BASE_DIR / "encodings.pkl"

# Matching: a face is accepted when its distance to the closest enrolled face is at most TOLERANCE.
# Lower = stricter (fewer wrong matches, more "Unknown"). 0.5 is a good starting point.
TOLERANCE = 0.5

# Face detector: "hog" is fast on a CPU. "cnn" is more accurate but needs a GPU to be fast.
DETECTION_MODEL = "hog"
UPSAMPLE = 1  # raise to 2 to find small faces in a big class photo (slower)

# Live webcam mode
WEBCAM_INDEX = 0
WEBCAM_SCALE = 0.5          # shrink frames before detection to speed things up
PROCESS_EVERY_N_FRAMES = 2  # skip frames for speed

LOW_ATTENDANCE_PERCENT = 75  # students below this are flagged in the summary

IMAGE_EXTENSIONS = {".jpg", ".jpeg", ".png", ".bmp", ".webp"}
