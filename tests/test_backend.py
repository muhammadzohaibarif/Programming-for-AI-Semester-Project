"""Tests for the database and report logic (no camera or face library needed).

Run from the project folder:  python -m unittest discover tests
"""
import sys
import tempfile
import unittest
from datetime import datetime
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))

import config
import database
import enrollment
import reports


class BackendTests(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        config.DB_FILE = Path(self.tmp.name) / "test.db"
        config.OUTPUT_DIR = Path(self.tmp.name) / "output"
        database.init_db()
        database.add_student("01", "Ali")
        database.add_student("02", "Sara")
        database.add_student("03", "Hamza")

    def tearDown(self):
        self.tmp.cleanup()

    def test_folder_name_parsing(self):
        self.assertEqual(enrollment.parse_folder_name("01_Ali Khan"), ("01", "Ali Khan"))
        self.assertEqual(enrollment.parse_folder_name("07"), ("07", "07"))

    def test_mark_present_once_per_day(self):
        day = datetime(2026, 12, 7, 9, 0, 0)
        self.assertTrue(database.mark_present("01", 0.9, day))
        self.assertFalse(database.mark_present("01", 0.9, day))  # duplicate blocked
        self.assertEqual(len(database.present_on("2026-12-07")), 1)

    def test_unknown_roll_is_rejected(self):
        self.assertFalse(database.mark_present("99", 0.9, datetime(2026, 12, 7)))

    def test_absent_list(self):
        database.mark_present("01", 0.9, datetime(2026, 12, 7))
        absent = [roll for roll, _ in database.absent_on("2026-12-07")]
        self.assertEqual(absent, ["02", "03"])

    def test_summary_percentage(self):
        database.mark_present("01", 0.9, datetime(2026, 12, 7))
        database.mark_present("01", 0.9, datetime(2026, 12, 8))
        database.mark_present("02", 0.9, datetime(2026, 12, 7))
        total, rows = database.summary()
        self.assertEqual(total, 2)
        self.assertEqual({r[0]: r[2] for r in rows}, {"01": 2, "02": 1, "03": 0})

    def test_export_writes_files(self):
        database.mark_present("01", 0.9, datetime(2026, 12, 7))
        reports.export_reports()
        self.assertTrue((config.OUTPUT_DIR / "attendance_report.csv").exists())


if __name__ == "__main__":
    unittest.main()
