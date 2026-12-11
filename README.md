# 🎓 AI CLASSROOM ATTENDANCE SYSTEM
### Intelligent Face Recognition | Automated Attendance | Offline Processing

<p align="center">
  <img src="https://img.shields.io/badge/Python-3.10%2B-blue?style=for-the-badge&logo=python&logoColor=white" />
  <img src="https://img.shields.io/badge/AI-Face%20Recognition-purple?style=for-the-badge" />
  <img src="https://img.shields.io/badge/Database-SQLite-003B57?style=for-the-badge&logo=sqlite&logoColor=white" />
  <img src="https://img.shields.io/badge/Frontend-Flask-black?style=for-the-badge&logo=flask" />
  <img src="https://img.shields.io/badge/Mode-Offline-success?style=for-the-badge" />
</p>

<p align="center">
  <b>An intelligent classroom attendance management system powered by Artificial Intelligence and Computer Vision.</b>
</p>

<p align="center">
  Automatically recognize registered students, record attendance, manage student information, monitor attendance statistics, and generate downloadable reports — all without requiring an internet connection.
</p>

---

## 🌟 1. Project Overview

The **AI Classroom Attendance System** is a Python-based application designed to automate traditional classroom attendance using facial recognition technology.

Instead of manually calling student names or maintaining paper-based attendance registers, the system identifies students through their facial features and automatically records their attendance.

The application combines a face-recognition backend with a web-based management interface, providing both command-line and graphical ways to manage attendance.

### 🎯 Main Objectives

- Automate classroom attendance using face recognition.
- Reduce manual attendance-taking time.
- Identify registered students from classroom photographs or webcam input.
- Maintain accurate and organized attendance records.
- Prevent duplicate attendance entries.
- Generate attendance summaries and downloadable reports.
- Provide an offline attendance management solution.

---

## ✨ 2. Key Features

### 🤖 AI & Face Recognition

- Automatic face detection and recognition.
- Pretrained dlib ResNet face-encoding model.
- 128-dimensional facial feature extraction.
- Comparison against registered student encodings.
- Unknown face identification.
- Multiple face recognition in classroom photographs.
- Configurable recognition tolerance.

### 📸 Automated Attendance

- Attendance through classroom photographs.
- Real-time webcam attendance scanning.
- Automatic identification of registered students.
- Automatic Present marking.
- Duplicate attendance prevention.
- Annotated output images showing recognition results.

### 👨‍🎓 Student Management

- Register new students.
- Store student names and roll numbers.
- Organize student photographs.
- Add multiple enrollment photographs.
- Update and delete student records.
- Maintain registered student information.

### 📊 Dashboard & Reports

- Attendance dashboard.
- Daily attendance overview.
- Present and absent student records.
- Individual attendance percentages.
- Low-attendance identification.
- CSV and Excel report exports.
- Attendance history and summaries.

### 🌐 Web Application

- Browser-based attendance management.
- Admin login.
- Live Scan interface.
- Photo Attendance interface.
- Attendance Sheet with manual editing.
- Student management panel.
- Reports and Settings pages.

### 🔒 Offline Processing

- Local face recognition.
- SQLite database.
- Local image processing.
- No cloud-based face-recognition service required.
- No continuous internet connection required after dependencies and models are installed.

---

## 🧠 3. Technology Stack

| Technology | Purpose |
|---|---|
| Python | Core programming language |
| dlib | Face processing and recognition |
| face_recognition | Face detection and encoding |
| ResNet | Pretrained facial feature extraction |
| OpenCV | Image and webcam processing |
| NumPy | Numerical operations |
| SQLite | Local attendance database |
| Flask | Web application backend |
| HTML / CSS | Web interface |
| JavaScript | Frontend interactions |
| Pandas / CSV | Attendance data handling |
| OpenPyXL | Excel report generation |

---

## ⚙️ 4. System Architecture

The project follows a modular architecture, separating facial recognition, database operations, attendance processing, reporting, and user-interface functionality.

```text
              AI CLASSROOM ATTENDANCE SYSTEM
                           |
             +-------------+-------------+
             |                           |
        INPUT SOURCES                WEB INTERFACE
             |                           |
      +------+-------+              Flask Application
      |              |                    |
 Student Photos  Class Photos        Admin Dashboard
      |              |                    |
      +------+-------+                    |
             |                            |
       FACE RECOGNITION ENGINE             |
             |                            |
      +------+-------+                    |
      |              |                    |
  Face Detection  Face Encoding           |
      |              |                    |
      +------+-------+                    |
             |                            |
       FACE MATCHING                      |
             |                            |
      +------+-------+                    |
      |              |                    |
   Recognized       Unknown               |
      Students       Faces                |
      |              |                    |
      +------+-------+                    |
             |                            |
       ATTENDANCE SERVICE <---------------+
             |
       SQLite Database
             |
      +------+-------+
      |              |
   Students      Attendance
      |              |
      +------+-------+
             |
       REPORTING MODULE
             |
      +------+-------+
      |              |
    CSV Export   Excel Export
```

---

## 🗂️ 5. Project Structure

```text
attendance_backend/
│
├── main.py
├── app.py
├── config.py
├── database.py
├── face_engine.py
├── enrollment.py
├── attendance_service.py
├── reports.py
│
├── dataset/
│   └── student_photos/
│
├── class_photos/
│   └── classroom_images/
│
├── output/
│   └── annotated_images/
│
├── models/
│   └── pretrained_face_model/
│
├── tests/
│   └── test_backend.py
│
├── attendance.db
├── encodings.pkl
├── requirements.txt
│
└── README.md
```

*Note: The exact generated database, encoding, and model files depend on the project configuration. Some directories are created during setup.*

---

## 🚀 6. Installation & Setup

### Prerequisites

- Python 3.10 or 3.11 recommended for Windows compatibility.
- Webcam (optional, for live scanning).
- Windows, Linux, or macOS.
- Internet connection for initial dependency installation.

### Step 1 — Clone the Repository

```bash
git clone https://github.com/muhammadzohaibarif/Programming-for-AI-Semester-Project.git
```

### Step 2 — Open the Project

```bash
cd Programming-for-AI-Semester-Project
```

Navigate to the backend directory if the repository contains separate project folders.

### Step 3 — Install Dependencies

```bash
pip install -r requirements.txt
```

**Windows note:** The `face_recognition` library requires dlib. If installation fails, install CMake and Visual Studio Build Tools with C++ support, or use a compatible Python version and prebuilt dlib package.

### Step 4 — Verify Installation

```bash
python main.py check
```

All dependency checks should display `[ok]`.

---

## 👨‍🎓 7. Student Registration

Before taking attendance, students must be registered in the system.

Organize photographs using the following structure:

```text
dataset/
│
├── 01_Ali/
│   ├── 1.jpg
│   ├── 2.jpg
│   └── 3.jpg
│
├── 02_Ahmed/
│   ├── 1.jpg
│   ├── 2.jpg
│   └── 3.jpg
│
└── 03_Hassan/
    ├── 1.jpg
    ├── 2.jpg
    └── 3.jpg
```

### Recommended Registration Guidelines

- Use 5–10 photographs per student.
- Keep one clearly visible face in each photograph.
- Include different facial angles.
- Use different lighting conditions.
- Avoid blurry or extremely dark images.
- Ensure photographs belong to the correct student.

### Generate Face Encodings

After organizing student photographs:

```bash
python main.py enroll
```

The system processes the images, extracts facial features, and stores the resulting encodings for future recognition.

---

## 📸 8. Attendance Processing

The system supports two main attendance input methods.

### Method 1 — Classroom Photo Attendance

Place classroom photographs inside:

```text
class_photos/
```

Run:

```bash
python main.py mark class_photos/day1.jpg
```

The system:

1. Loads the classroom photograph.
2. Detects visible faces.
3. Extracts facial encodings.
4. Compares detected faces with registered students.
5. Identifies recognized and unknown individuals.
6. Records attendance for recognized students.
7. Generates an annotated output image.

### Method 2 — Live Webcam Attendance

Start the webcam attendance process:

```bash
python main.py webcam
```

The system continuously processes webcam frames and identifies registered students.

Press `q` to stop scanning.

---

## 🌐 9. Web Application — FaceAttend

The project also provides a browser-based interface called **FaceAttend**, built using Flask.

### Launch the Web Application

Install Flask if it is not already installed:

```bash
pip install flask
```

Run:

```bash
python app.py
```

Open your browser:

```text
http://127.0.0.1:5000
```

### 🔐 Default Admin Login

| Field | Default Value |
|---|---|
| Username | admin |
| Password | admin123 |

**Security:** Change the default credentials in Settings before using the application beyond a local demonstration.

### Web Application Modules

| Module | Functionality |
|---|---|
| Dashboard | Attendance overview and statistics |
| Live Scan | Webcam-based face recognition |
| Photo Attendance | Process classroom photographs |
| Attendance Sheet | View and manually edit attendance |
| Students | Add, edit, delete, and manage students |
| Reports | Generate and export attendance reports |
| Settings | Manage application configuration |

The Flask application and command-line backend share the same database.

**Webcam note:** Browser camera access is supported on localhost. Other network addresses may require HTTPS.

---

## 📊 10. Attendance Reports & Analytics

The system provides attendance reporting through the command-line interface and web application.

### Daily Attendance Report

```bash
python main.py report
```

### Report for a Specific Date

```bash
python main.py report --date 2026-12-07
```

### Student Attendance Summary

```bash
python main.py summary
```

The summary calculates individual attendance percentages and identifies students with attendance below 75%.

### Export Reports

```bash
python main.py export
```

Generated files:

```text
output/
├── attendance_report.csv
└── attendance_report.xlsx
```

These reports can be opened using spreadsheet applications for further analysis.

---

## 🔬 11. How Face Recognition Works

The system uses a pretrained **dlib ResNet face-encoding model** through the `face_recognition` library.

### Step 1 — Face Detection

The system locates faces in student and classroom photographs.

### Step 2 — Feature Extraction

Each detected face is converted into a numerical representation containing 128 facial features.

### Step 3 — Face Matching

The extracted encoding is compared with previously registered student encodings.

### Step 4 — Recognition Decision

The system calculates the distance between facial encodings.

- If the distance is within the configured tolerance, the face is considered a match.
- Otherwise, the face is classified as Unknown.

The default tolerance is 0.5 and can be modified in `config.py`.

### Step 5 — Attendance Recording

Recognized students are marked Present in the SQLite database.

Unknown individuals are not automatically registered.

---

## 🗄️ 12. Database Management

SQLite provides lightweight local storage without requiring a separate database server.

The database maintains two primary types of records:

**Students**
- Student name.
- Roll number.
- Registration information.

**Attendance**
- Student roll number.
- Attendance date.
- Attendance status.

### Duplicate Attendance Protection

The database uses a unique constraint on:

```sql
UNIQUE(roll_no, date)
```

This prevents the same student from receiving multiple attendance entries for the same date.

Running attendance processing again does not create duplicate records.

---

## ⚡ 13. Configuration & Optimization

Recognition settings can be adjusted inside `config.py`.

| Setting | Purpose |
|---|---|
| TOLERANCE | Controls face-matching strictness |
| UPSAMPLE | Helps detect smaller faces |
| WEBCAM_SCALE | Controls webcam frame resolution |
| PROCESS_EVERY_N_FRAMES | Controls processing frequency |

### Recognition Problems & Solutions

| Problem | Possible Solution |
|---|---|
| Incorrect student identification | Lower recognition tolerance |
| Registered students marked Unknown | Add more enrollment photographs |
| Small faces not detected | Increase UPSAMPLE |
| Slow webcam processing | Reduce webcam resolution |
| Poor recognition in dark images | Improve classroom lighting |

**Important:** Increasing tolerance can also increase false matches. Test configuration changes with real classroom photographs before relying on the results.

---

## 🧪 14. Testing

The project includes unit tests for database and reporting functionality.

Run:

```bash
python -m unittest discover tests
```

Test the application with different classroom photographs and verify:

- Correct student identification.
- Unknown face handling.
- Attendance record creation.
- Duplicate attendance prevention.
- Daily attendance reporting.
- Attendance percentage calculations.
- CSV and Excel exports.

Do not report assumed recognition accuracy. Measure it using a separate set of real test photographs and document the actual results.

---

## 🎤 15. Project Demonstration Workflow

For a university project exhibition or classroom demonstration, the following sequence presents the complete system:

| Step | Demonstration |
|---|---|
| 01 | Introduce the problem and project objectives |
| 02 | Show the student registration dataset |
| 03 | Demonstrate face enrollment |
| 04 | Process a classroom photograph |
| 05 | Show recognized and unknown faces |
| 06 | Demonstrate duplicate attendance protection |
| 07 | Open the FaceAttend dashboard |
| 08 | Demonstrate Live Scan and Photo Attendance |
| 09 | Show student management and attendance records |
| 10 | Generate and open Excel reports |

---

## 🔮 16. Future Improvements

Potential future enhancements include:

- Improved recognition under challenging lighting.
- Better recognition of small and partially visible faces.
- Advanced attendance analytics.
- More comprehensive audit logs.
- Role-based access control.
- Improved security for administrator accounts.
- Additional attendance visualization tools.

---

## 🎓 17. Academic Project Information

| Detail | Information |
|---|---|
| Project Name | AI Classroom Attendance System |
| Project Type | AI / Machine Learning / Computer Vision |
| Course | Programming for AI |
| Core Language | Python |
| Recognition Technology | Face Recognition |
| Database | SQLite |
| Interface | Flask Web Application |
| Processing | Local / Offline |

---

## 👨‍💻 18. Developer

**M Zohaib Arif**

**M Saad Ahmad**

**Ahmed Dar**

**M Sharjeel Waris**

