"""AI Classroom Attendance System - backend (offline, command line).

Commands:
  python main.py check                  check that everything is installed and ready
  python main.py enroll                 build face encodings from dataset/
  python main.py students               list enrolled students
  python main.py mark class_photos/day1.jpg    mark attendance from a class photo
  python main.py webcam                 mark attendance live from the webcam (q to quit)
  python main.py report [--date YYYY-MM-DD]    present / absent list for a day
  python main.py summary                attendance percentage per student
  python main.py export                 write output/attendance_report.csv and .xlsx
"""
import argparse
import importlib

import config


def cmd_check(_args):
    print("Environment check")
    for module in ("face_recognition", "cv2", "numpy", "pandas", "openpyxl"):
        try:
            importlib.import_module(module)
            print(f"  [ok]      {module}")
        except ImportError:
            print(f"  [MISSING] {module}")
    folders = [p for p in config.DATASET_DIR.iterdir() if p.is_dir()] if config.DATASET_DIR.is_dir() else []
    print(f"  dataset folders : {len(folders)}")
    print(f"  encodings file  : {'found' if config.ENCODINGS_FILE.exists() else 'not built yet (run enroll)'}")
    print(f"  database        : {'found' if config.DB_FILE.exists() else 'will be created on first run'}")


def main():
    parser = argparse.ArgumentParser(description="AI Classroom Attendance System (backend)")
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("check")
    sub.add_parser("enroll")
    sub.add_parser("students")
    p_mark = sub.add_parser("mark")
    p_mark.add_argument("photo")
    p_mark.add_argument("--no-annotate", action="store_true", help="do not save an annotated photo")
    sub.add_parser("webcam")
    p_report = sub.add_parser("report")
    p_report.add_argument("--date", help="YYYY-MM-DD (default: today)")
    sub.add_parser("summary")
    sub.add_parser("export")
    args = parser.parse_args()

    if args.command == "check":
        cmd_check(args)
    elif args.command == "enroll":
        import enrollment
        enrollment.enroll_all()
    elif args.command == "students":
        import database, reports
        database.init_db()
        reports.print_students()
    elif args.command == "mark":
        import attendance_service
        attendance_service.mark_from_photo(args.photo, save_annotated=not args.no_annotate)
    elif args.command == "webcam":
        import attendance_service
        attendance_service.mark_from_webcam()
    elif args.command == "report":
        import database, reports
        database.init_db()
        reports.print_report(args.date)
    elif args.command == "summary":
        import database, reports
        database.init_db()
        reports.print_summary()
    elif args.command == "export":
        import database, reports
        database.init_db()
        reports.export_reports()


if __name__ == "__main__":
    main()
