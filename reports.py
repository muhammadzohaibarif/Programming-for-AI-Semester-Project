"""Module 6 - Reports: daily report, percentage summary and export."""
import csv
from datetime import datetime

import config
import database


def today():
    return datetime.now().strftime("%Y-%m-%d")


def print_report(date=None):
    date = date or today()
    present = database.present_on(date)
    absent = database.absent_on(date)
    print(f"\nAttendance report for {date}")
    print("=" * 50)
    print(f"PRESENT ({len(present)})")
    for roll, name, time, conf in present:
        extra = f"  confidence {conf:.0%}" if conf is not None else ""
        print(f"  {roll:<14}{name:<20}{time}{extra}")
    print(f"ABSENT ({len(absent)})")
    for roll, name in absent:
        print(f"  {roll:<14}{name}")


def print_summary():
    total_days, rows = database.summary()
    print(f"\nAttendance summary - {total_days} class day(s) recorded")
    print("=" * 66)
    print(f"{'Roll':<14}{'Name':<20}{'Present':>8}{'Percent':>10}")
    for roll, name, days in rows:
        pct = days / total_days * 100 if total_days else 0.0
        flag = "  LOW" if total_days and pct < config.LOW_ATTENDANCE_PERCENT else ""
        print(f"{roll:<14}{name:<20}{days:>3}/{total_days:<4}{pct:>9.1f}%{flag}")


def print_students():
    students = database.get_students()
    print(f"\nEnrolled students ({len(students)})")
    for roll, name in students.items():
        print(f"  {roll:<14}{name}")


def export_reports():
    """Write output/attendance_report.csv always, and .xlsx when pandas and openpyxl exist."""
    config.OUTPUT_DIR.mkdir(exist_ok=True)
    rows = database.all_records()
    csv_path = config.OUTPUT_DIR / "attendance_report.csv"
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        writer = csv.writer(f)
        writer.writerow(["date", "roll_no", "name", "time"])
        writer.writerows(rows)
    print(f"Exported: {csv_path}")

    try:
        import pandas as pd
        xlsx_path = config.OUTPUT_DIR / "attendance_report.xlsx"
        records = pd.DataFrame(rows, columns=["date", "roll_no", "name", "time"])
        total_days, summary_rows = database.summary()
        summary = pd.DataFrame(summary_rows, columns=["roll_no", "name", "days_present"])
        summary["total_days"] = total_days
        summary["percent"] = (summary["days_present"] / total_days * 100).round(1) if total_days else 0.0
        with pd.ExcelWriter(xlsx_path) as writer:
            records.to_excel(writer, sheet_name="Records", index=False)
            summary.to_excel(writer, sheet_name="Summary", index=False)
        print(f"Exported: {xlsx_path}")
    except ImportError:
        print("pandas/openpyxl not installed: Excel export skipped (CSV was written).")
