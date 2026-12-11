# AI Classroom Attendance System - Backend

Face-recognition attendance. Runs fully offline on your laptop (command line, no frontend).
Model: pretrained dlib ResNet face-encoding model from the `face_recognition` library.

## 1. Setup (once, needs internet)
```
pip install -r requirements.txt
python main.py check
```
All lines should show `[ok]`. On Windows, `face_recognition` needs `dlib`; if install fails,
install CMake and Visual Studio Build Tools (C++), or use Python 3.10/3.11 with a prebuilt dlib wheel.
After install, nothing needs the internet.

## 2. Folder layout
```
attendance_backend/
  main.py                 command line entry point (all commands)
  config.py               settings (tolerance, detector, webcam)
  database.py             Module 5: SQLite tables students + attendance
  face_engine.py          Modules 2-4: detect, encode, match (pretrained model)
  enrollment.py           Module 1: reads dataset/, builds encodings
  attendance_service.py   marks attendance from a photo or the webcam
  reports.py              Module 6: report, summary, CSV/Excel export
  tests/test_backend.py   tests for database and reports
  dataset/                YOU add student photos here
  class_photos/           YOU add class photos here
  output/                 annotated photos and exported reports appear here
```

## 3. What YOU must add
| What | Where | Details |
|---|---|---|
| Student photos | `dataset/<roll>_<name>/` | 5-10 photos per student, one face per photo, different angles and light. Example: `dataset/01_Ali/1.jpg` |
| Class photos | `class_photos/` | Photos (or webcam) of the real class, faces clearly visible |
| Your own test results | your report | Run the tests on new photos and write your real accuracy numbers |
| Your details | slides cover | Name, roll number, course |

Use 5-8 classmates for the Monday demo. You do not need the whole class.

## 4. Commands
```
python main.py enroll                         # build encodings from dataset/
python main.py students                       # list enrolled students
python main.py mark class_photos/day1.jpg     # attendance from a class photo
python main.py webcam                         # live attendance (press q to stop)
python main.py report                         # today's present / absent
python main.py report --date 2026-12-07       # a given day
python main.py summary                        # percentage per student, LOW if under 75%
python main.py export                         # output/attendance_report.csv and .xlsx
python -m unittest discover tests             # run the tests
```

## 5. Monday demo order
1. Show the `dataset/` folders and say how photos are organised.
2. `python main.py enroll` - show how many photos were used per student.
3. `python main.py mark class_photos/<photo>.jpg` - show the annotated photo in `output/`.
4. Run the same command again - it says "already marked today" (duplicate protection).
5. `python main.py report` and `python main.py summary`.
6. `python main.py export` - open the Excel file.
7. Explain the model: a pretrained dlib ResNet turns each face into 128 numbers; two faces are the
   same person when the distance is at most 0.5 (`TOLERANCE` in `config.py`).

## 6. Improving accuracy and speed (settings in config.py)
- Too many wrong names: lower `TOLERANCE` (for example 0.45).
- Real students shown as Unknown: add more enrollment photos, or raise `TOLERANCE` slightly (0.55).
- Small faces in a big class photo: set `UPSAMPLE = 2`.
- Slow webcam: lower `WEBCAM_SCALE` or raise `PROCESS_EVERY_N_FRAMES`.

## 7. How it works
Enroll: photos -> detect face -> 128-number encoding -> saved in `encodings.pkl`, students saved in SQLite.
Mark: photo -> detect faces -> encode -> closest enrolled encoding -> if distance <= tolerance mark Present,
otherwise Unknown. `UNIQUE(roll_no, date)` allows only one Present entry per student per day.

## Web frontend (FaceAttend)

```
pip install flask
python app.py
```
Browser opens at http://127.0.0.1:5000 (webcam works only on 127.0.0.1 / localhost).
Login: `admin` / `admin123` (change it in Settings).
Pages: Dashboard, Live Scan (webcam), Photo Attendance, Attendance Sheet (manual edit),
Students (add/edit/delete + photos), Reports (CSV/Excel), Settings.
Works fully offline. The command-line (`main.py`) still works and shares the same database.
