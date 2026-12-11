"""Make 5 extra variants of a student's photo (flip, brighter, darker, tilt left, tilt right).

Use it when you have only ONE photo per student:
  dataset/01_Ali/photo.jpg   ->   also creates aug_1_flip.jpg ... aug_5_tilt_right.jpg in the same folder

Run:  python augment.py
Then: python main.py enroll
Safe to run again: students that already have aug_ files are skipped.
"""
import cv2
import numpy as np

import config


def read(path):
    data = np.fromfile(str(path), dtype=np.uint8)  # works with any file name on Windows
    return cv2.imdecode(data, cv2.IMREAD_COLOR)


def write(path, image):
    ok, buf = cv2.imencode(".jpg", image, [cv2.IMWRITE_JPEG_QUALITY, 95])
    if ok:
        buf.tofile(str(path))


def rotate(image, angle):
    h, w = image.shape[:2]
    matrix = cv2.getRotationMatrix2D((w / 2, h / 2), angle, 1.0)
    return cv2.warpAffine(image, matrix, (w, h), borderMode=cv2.BORDER_REPLICATE)


def variants(image):
    return [
        ("aug_1_flip", cv2.flip(image, 1)),
        ("aug_2_bright", cv2.convertScaleAbs(image, alpha=1.1, beta=30)),
        ("aug_3_dark", cv2.convertScaleAbs(image, alpha=0.8, beta=-25)),
        ("aug_4_tilt_left", rotate(image, 8)),
        ("aug_5_tilt_right", rotate(image, -8)),
    ]


def main():
    folders = sorted(p for p in config.DATASET_DIR.iterdir() if p.is_dir())
    if not folders:
        raise SystemExit("dataset/ has no student folders.")
    for folder in folders:
        photos = [p for p in sorted(folder.iterdir())
                  if p.suffix.lower() in config.IMAGE_EXTENSIONS and not p.name.startswith("aug_")]
        if not photos:
            print(f"{folder.name}: no photo found, skipped")
            continue
        if any(p.name.startswith("aug_") for p in folder.iterdir()):
            print(f"{folder.name}: already has aug_ photos, skipped")
            continue
        image = read(photos[0])
        if image is None:
            print(f"{folder.name}: could not read {photos[0].name}, skipped")
            continue
        for name, img in variants(image):
            write(folder / f"{name}.jpg", img)
        print(f"{folder.name}: 5 variants created from {photos[0].name}")


if __name__ == "__main__":
    main()
