"""FaceAttend - web interface for the AI Classroom Attendance System.

Run:   python app.py        (opens http://127.0.0.1:5000 in your browser)
Login: admin / admin123     (change it in Settings)
Works fully offline: the pages, charts and fonts are all local, only the pretrained face model is used.
"""
import csv
import io
import secrets
import threading
import webbrowser
from collections import Counter
from datetime import datetime, timedelta
from functools import wraps

from flask import (Flask, abort, jsonify, redirect, render_template, request, send_file,
                   send_from_directory, session, url_for)
from werkzeug.exceptions import HTTPException

import config
import database
import services
from services import ServiceError

app = Flask(__name__)
app.secret_key = "replaced-in-bootstrap"
app.config.update(MAX_CONTENT_LENGTH=64 * 1024 * 1024, SESSION_COOKIE_SAMESITE="Lax")


def bootstrap():
    """Create/upgrade the database, load the saved settings and set the session key."""
    database.init_db()
    key = database.get_setting("secret_key")
    if not key:
        key = secrets.token_hex(32)
        database.set_setting("secret_key", key)
    app.secret_key = key
    services.apply_settings()


# ------------------------------------------------------------------ helpers
def ok(**data):
    return jsonify(ok=True, **data)


def fail(message, status=400):
    return jsonify(ok=False, error=message), status


def login_required(view):
    @wraps(view)
    def wrapper(*args, **kwargs):
        if "user" not in session:
            if request.path.startswith("/api/"):
                return fail("Please sign in again.", 401)
            return redirect(url_for("login", next=request.path))
        return view(*args, **kwargs)
    return wrapper


def valid_date(value, default=None):
    try:
        datetime.strptime(value or "", "%Y-%m-%d")
        return value
    except ValueError:
        return default


@app.template_filter("nice_date")
def nice_date(value):
    return datetime.strptime(value, "%Y-%m-%d").strftime("%a, %d %b %Y")


@app.template_filter("short_date")
def short_date(value):
    return datetime.strptime(value, "%Y-%m-%d").strftime("%d %b")


@app.template_filter("initials")
def initials(name):
    parts = (name or "?").replace(".", " ").replace("-", " ").split()
    return "".join(p[0] for p in parts[:2]).upper() or "?"


@app.template_filter("hue")
def hue(value):
    return sum(ord(c) for c in str(value)) % 360


@app.context_processor
def inject_globals():
    ids = services.get_encodings()[1]
    return {"user": session.get("user"), "model_ready": bool(ids), "enc_students": len(set(ids)),
            "low_threshold": config.LOW_ATTENDANCE_PERCENT, "today": database.today_str()}


@app.errorhandler(ServiceError)
def on_service_error(error):
    return fail(str(error))


@app.errorhandler(413)
def on_too_large(_error):
    return fail("The upload is too large (limit 64 MB).", 413)


@app.errorhandler(404)
def on_not_found(_error):
    if request.path.startswith("/api/"):
        return fail("Not found.", 404)
    return render_template("error.html", code=404, message="This page does not exist."), 404


@app.errorhandler(Exception)
def on_error(error):
    if isinstance(error, HTTPException):
        return error
    app.logger.exception(error)
    if request.path.startswith("/api/"):
        return fail(f"Server error: {error}", 500)
    return render_template("error.html", code=500, message="Something went wrong."), 500


# ------------------------------------------------------------------ sign in / out
@app.route("/login", methods=["GET", "POST"])
def login():
    if "user" in session:
        return redirect(url_for("dashboard"))
    error = None
    if request.method == "POST":
        username, password = request.form.get("username", ""), request.form.get("password", "")
        if database.verify_user(username, password):
            session.clear()
            session["user"] = username.strip()
            target = request.args.get("next", "")
            if target.startswith("/") and not target.startswith("//"):
                return redirect(target)
            return redirect(url_for("dashboard"))
        error = "Incorrect username or password."
    return render_template("login.html", error=error, default_hint=database.is_default_password())


@app.route("/logout")
def logout():
    session.clear()
    return redirect(url_for("login"))


# ------------------------------------------------------------------ pages
@app.route("/")
@login_required
def dashboard():
    today = database.today_str()
    sheet = database.day_sheet(today)
    total = len(sheet)
    present = sum(1 for r in sheet if r["present"])
    daily = [{"label": short_date(d), "present": n, "rate": round(n / total * 100) if total else 0}
             for d, n in database.daily_counts(7)]
    class_days, rows = database.summary_range()
    low = sorted((r for r in rows if class_days and r["percent"] < config.LOW_ATTENDANCE_PERCENT),
                 key=lambda r: r["percent"])[:6]
    hour = datetime.now().hour
    greeting = "Good morning" if hour < 12 else "Good afternoon" if hour < 18 else "Good evening"
    dash = {"daily": daily, "present": present, "absent": total - present, "total": total,
            "threshold": config.LOW_ATTENDANCE_PERCENT}
    return render_template("dashboard.html", total=total, present=present, absent=total - present,
                           rate=round(present / total * 100) if total else 0, class_days=class_days,
                           low=low, recent=database.recent_activity(8), greeting=greeting, dash=dash)


@app.route("/students")
@login_required
def students():
    return render_template("students.html", students=services.students_overview())


@app.route("/students/<roll>")
@login_required
def student_detail(roll):
    student = database.get_student(roll) or abort(404)
    class_days, rows = database.summary_range()
    me = next((r for r in rows if r["roll_no"] == roll), {"days": 0, "percent": 0.0})
    photos = [p.name for p in services.photos_in(services.student_folder(roll))]
    encodings = Counter(services.get_encodings()[1]).get(roll, 0)
    return render_template("student_detail.html", s=student, history=database.student_history(roll),
                           class_days=class_days, me=me, photos=photos, encodings=encodings)


@app.route("/scan/live")
@login_required
def live_scan():
    return render_template("live_scan.html", settings=database.all_settings(),
                           present=len(database.present_on(database.today_str())),
                           total=len(database.get_students()))


@app.route("/scan/photo")
@login_required
def photo_scan():
    return render_template("photo_scan.html")


@app.route("/attendance")
@login_required
def attendance_sheet():
    day = valid_date(request.args.get("date"), database.today_str())
    sheet = database.day_sheet(day)
    current = datetime.strptime(day, "%Y-%m-%d").date()
    return render_template("attendance.html", day=day, sheet=sheet, total=len(sheet),
                           present=sum(1 for r in sheet if r["present"]),
                           prev_day=(current - timedelta(days=1)).isoformat(),
                           next_day=(current + timedelta(days=1)).isoformat())


@app.route("/reports")
@login_required
def reports():
    date_from, date_to = valid_date(request.args.get("from")), valid_date(request.args.get("to"))
    roll = request.args.get("roll") or None
    class_days, rows = database.summary_range(date_from, date_to)
    threshold = config.LOW_ATTENDANCE_PERCENT
    has_data = bool(rows) and class_days > 0
    return render_template(
        "reports.html", rows=rows, class_days=class_days, date_from=date_from or "", date_to=date_to or "",
        roll=roll or "", all_students=database.list_students(), threshold=threshold,
        average=round(sum(r["percent"] for r in rows) / len(rows), 1) if has_data else 0,
        best=max(rows, key=lambda r: r["percent"]) if has_data else None,
        lowest=min(rows, key=lambda r: r["percent"]) if has_data else None,
        low_count=sum(1 for r in rows if has_data and r["percent"] < threshold),
        records=database.attendance_records(date_from, date_to, roll, limit=300))


@app.route("/settings")
@login_required
def settings():
    ids = services.get_encodings()[1]
    stats = {"students": len(database.get_students()), "students_with_faces": len(set(ids)),
             "encodings": len(ids), "class_days": database.summary_range()[0],
             "database": config.DB_FILE.name}
    return render_template("settings.html", settings=database.all_settings(), stats=stats)


@app.route("/dataset/<roll>/<path:filename>")
@login_required
def dataset_photo(roll, filename):
    folder = services.student_folder(roll)
    if not folder:
        abort(404)
    return send_from_directory(folder, filename)


@app.route("/output/<path:name>")
@login_required
def output_file(name):
    return send_from_directory(config.OUTPUT_DIR, name)


# ------------------------------------------------------------------ student API
@app.post("/api/students")
@login_required
def api_create_student():
    form = request.form
    student = services.create_student(form.get("roll_no"), form.get("name"), form.get("section"))
    blobs = [f.read() for f in request.files.getlist("photos")]
    photos = services.add_photos(student["roll_no"], blobs) if blobs else \
        {"used": 0, "rejected": [], "encodings": 0}
    return ok(student=student, photos=photos)


@app.put("/api/students/<roll>")
@login_required
def api_update_student(roll):
    body = request.get_json(silent=True) or {}
    return ok(student=services.update_student(roll, body.get("name"), body.get("section")))


@app.delete("/api/students/<roll>")
@login_required
def api_delete_student(roll):
    services.delete_student(roll)
    return ok()


@app.post("/api/students/<roll>/photos")
@login_required
def api_add_photos(roll):
    blobs = [f.read() for f in request.files.getlist("photos")]
    if not blobs:
        return fail("Choose at least one photo.")
    return ok(photos=services.add_photos(roll, blobs))


@app.delete("/api/students/<roll>/photos/<path:filename>")
@login_required
def api_delete_photo(roll, filename):
    services.delete_photo(roll, filename)
    return ok()


@app.post("/api/rebuild")
@login_required
def api_rebuild():
    return ok(**services.rebuild_all())


# ------------------------------------------------------------------ scanning API
@app.post("/api/recognize")
@login_required
def api_recognize():
    """One webcam frame (JPEG bytes) in, recognized faces out. Attendance is marked automatically."""
    if not services.get_encodings()[1]:
        return fail("No face data yet. Add students with photos first.", 409)
    data = request.get_data()
    if not data:
        return fail("No image received.")
    try:
        _, rgb = services.decode_image(data, 640)
    except ValueError:
        return fail("Invalid image.")
    results = services.recognize(rgb, mark=True, source="live")
    return ok(results=results, width=int(rgb.shape[1]), height=int(rgb.shape[0]),
              present_today=len(database.present_on(database.today_str())),
              total=len(database.get_students()))


@app.post("/api/scan-photo")
@login_required
def api_scan_photo():
    photo = request.files.get("photo")
    if not photo:
        return fail("Choose a class photo first.")
    if not services.get_encodings()[1]:
        return fail("No face data yet. Add students with photos first.", 409)
    items, name = services.scan_photo(photo.read(), valid_date(request.form.get("date")))
    count = Counter(i["status"] for i in items)
    recognized = [{"roll_no": i["roll"], "name": i["name"], "confidence": i["confidence"],
                   "status": i["status"]} for i in items if i["roll"]]
    return ok(faces=len(items), marked=count["marked"], already=count["already"],
              unknown=count["unknown"], duplicate=count["duplicate"], recognized=recognized,
              image=url_for("output_file", name=name))


# ------------------------------------------------------------------ attendance / settings API
@app.post("/api/attendance/set")
@login_required
def api_set_attendance():
    body = request.get_json(silent=True) or {}
    roll, day = body.get("roll_no"), valid_date(body.get("date"))
    if not roll or not day or not database.get_student(roll):
        return fail("Invalid request.")
    database.set_attendance(roll, day, bool(body.get("present")))
    sheet = database.day_sheet(day)
    row = next(r for r in sheet if r["roll_no"] == roll)
    return ok(row=row, present=sum(1 for r in sheet if r["present"]), total=len(sheet))


@app.post("/api/settings")
@login_required
def api_settings():
    body = request.get_json(silent=True) or {}
    try:
        values = {
            "tolerance": float(body.get("tolerance", 0.5)),
            "upsample": int(body.get("upsample", 1)),
            "low_attendance": int(body.get("low_attendance", 75)),
            "live_interval_ms": int(body.get("live_interval_ms", 900)),
        }
    except (TypeError, ValueError):
        return fail("Settings contain an invalid number.")
    model = body.get("detection_model", "hog")
    if not (0.3 <= values["tolerance"] <= 0.7 and 1 <= values["upsample"] <= 3
            and 1 <= values["low_attendance"] <= 100 and 300 <= values["live_interval_ms"] <= 5000
            and model in ("hog", "cnn")):
        return fail("A setting is outside its allowed range.")
    for key, value in {**values, "detection_model": model}.items():
        database.set_setting(key, value)
    services.apply_settings()
    return ok(settings=database.all_settings())


@app.post("/api/password")
@login_required
def api_password():
    body = request.get_json(silent=True) or {}
    username = session["user"]
    if not database.verify_user(username, body.get("current", "")):
        return fail("Current password is incorrect.")
    new = body.get("new", "")
    if len(new) < 6:
        return fail("New password must be at least 6 characters.")
    database.set_password(username, new)
    return ok()


@app.post("/api/reset-attendance")
@login_required
def api_reset_attendance():
    if (request.get_json(silent=True) or {}).get("confirm") != "RESET":
        return fail("Type RESET to confirm.")
    database.reset_attendance()
    return ok()


# ------------------------------------------------------------------ exports
def send_table(rows, columns, fmt, name):
    if fmt == "csv":
        buffer = io.StringIO()
        writer = csv.writer(buffer)
        writer.writerow(columns)
        writer.writerows(rows)
        data = io.BytesIO(buffer.getvalue().encode("utf-8-sig"))  # BOM so Excel opens it correctly
        return send_file(data, mimetype="text/csv", as_attachment=True, download_name=f"{name}.csv")
    if fmt == "xlsx":
        import pandas as pd
        out = io.BytesIO()
        pd.DataFrame(rows, columns=columns).to_excel(out, index=False, sheet_name="Attendance")
        out.seek(0)
        return send_file(out, as_attachment=True, download_name=f"{name}.xlsx",
                         mimetype="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet")
    abort(404)


@app.route("/export/sheet.<fmt>")
@login_required
def export_sheet(fmt):
    day = valid_date(request.args.get("date"), database.today_str())
    rows = [[r["roll_no"], r["name"], r["section"], "Present" if r["present"] else "Absent", r["time"] or ""]
            for r in database.day_sheet(day)]
    return send_table(rows, ["Roll No", "Name", "Section", "Status", "Time"], fmt, f"attendance_{day}")


@app.route("/export/records.<fmt>")
@login_required
def export_records(fmt):
    records = database.attendance_records(valid_date(request.args.get("from")),
                                          valid_date(request.args.get("to")),
                                          request.args.get("roll") or None, limit=100000)
    rows = [[r["date"], r["time"], r["roll_no"], r["name"],
             round(r["confidence"] * 100) if r["confidence"] is not None else "", r["source"] or ""]
            for r in records]
    return send_table(rows, ["Date", "Time", "Roll No", "Name", "Confidence %", "Source"], fmt,
                      "attendance_records")


@app.route("/export/report.<fmt>")
@login_required
def export_report(fmt):
    class_days, summary = database.summary_range(valid_date(request.args.get("from")),
                                                 valid_date(request.args.get("to")))
    rows = [[r["roll_no"], r["name"], r["section"], r["days"], class_days, r["percent"]] for r in summary]
    return send_table(rows, ["Roll No", "Name", "Section", "Days Present", "Class Days", "Percentage"],
                      fmt, "attendance_report")


# ------------------------------------------------------------------ run
def run(open_browser=True):
    bootstrap()
    url = "http://127.0.0.1:5000"
    print("\n  FaceAttend is starting...")
    print(f"  Open {url}  (login: admin / admin123)")
    print("  Press Ctrl+C in this window to stop.\n")
    if open_browser:
        threading.Timer(1.5, lambda: webbrowser.open(url)).start()
    app.run(host="127.0.0.1", port=5000, debug=False, threaded=True)


if __name__ == "__main__":
    run()
