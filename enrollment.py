"""Module 1 - Dataset manager and enrollment.

Reads dataset/<roll>_<name>/ folders, encodes every usable photo and saves the encodings.
"""
import database
import face_engine
import config


def parse_folder_name(folder_name):
    """'01_Ali Khan' -> ('01', 'Ali Khan'). A folder without '_' uses the whole name for both."""
    roll, _, name = folder_name.partition("_")
    return roll.strip(), (name.strip() or roll.strip())


def enroll_all():
    if not config.DATASET_DIR.is_dir():
        raise SystemExit(f"Dataset folder not found: {config.DATASET_DIR}")

    database.init_db()
    folders = sorted(p for p in config.DATASET_DIR.iterdir() if p.is_dir())
    if not folders:
        raise SystemExit("dataset/ is empty. Add one folder per student, e.g. dataset/01_Ali/")

    encodings, ids = [], []
    print(f"{'Roll':<14}{'Name':<22}{'Used':>5}{'Skipped':>9}")
    print("-" * 50)
    for folder in folders:
        roll, name = parse_folder_name(folder.name)
        database.add_student(roll, name)
        used = skipped = 0
        for img in sorted(folder.iterdir()):
            if img.suffix.lower() not in config.IMAGE_EXTENSIONS:
                continue
            rgb = face_engine.load_image(img)
            faces = face_engine.encode_faces(rgb)
            if len(faces) == 1:
                encodings.append(faces[0])
                ids.append(roll)
                used += 1
            else:
                skipped += 1  # no face or more than one face: not safe for enrollment
                print(f"   skipped {img.name}: {len(faces)} faces found")
        print(f"{roll:<14}{name:<22}{used:>5}{skipped:>9}")
        if used == 0:
            print(f"   WARNING: no usable photo for {name}; this student cannot be recognized")

    face_engine.save_encodings(encodings, ids)
    print("-" * 50)
    print(f"Enrolled {len(set(ids))} students with {len(encodings)} face encodings.")
