"""Web tests: face_engine is faked so they run without dlib."""
import io, os, sys, tempfile, shutil
import numpy as np, cv2
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
import config
from pathlib import Path

import face_engine
face_engine.detect_faces = lambda rgb: [(10, 60, 60, 10)]
face_engine.encode_faces = lambda rgb, locations=None: [np.full(128, float(rgb[20, 20, 0]) / 255.0)]
def fake_match(enc, known, ids):
    if not len(known): return None, 0.0
    d = np.linalg.norm(np.array(known) - enc, axis=1); i = int(d.argmin())
    return (ids[i], 1 - float(d[i])) if d[i] < 1.0 else (None, 0.0)
face_engine.best_match = fake_match


def img(v):
    a = np.full((120, 160, 3), v, np.uint8); ok, b = cv2.imencode(".jpg", a); return b.tobytes()

import importlib
def run():
    global TMP
    TMP = tempfile.mkdtemp()
    for k, v in dict(DATASET_DIR=os.path.join(TMP, "dataset"), CLASS_PHOTOS_DIR=os.path.join(TMP, "cp"),
                     OUTPUT_DIR=os.path.join(TMP, "out"), DB_FILE=os.path.join(TMP, "a.db"),
                     ENCODINGS_FILE=os.path.join(TMP, "enc.pkl")).items():
        setattr(config, k, Path(v))
    for d in (config.DATASET_DIR, config.CLASS_PHOTOS_DIR, config.OUTPUT_DIR):
        os.makedirs(d, exist_ok=True)

    import app as webapp
    importlib.reload(webapp)
    webapp.bootstrap()
    c = webapp.app.test_client()
    assert c.get("/").status_code in (301, 302)
    assert c.post("/login", data={"username": "admin", "password": "admin123"}).status_code in (200, 302)
    for p in ["/", "/students", "/scan/live", "/scan/photo", "/attendance", "/reports", "/settings"]:
        r = c.get(p); assert r.status_code == 200, (p, r.status_code)
    r = c.post("/api/students", data={"roll_no": "0101", "name": "Ali Khan", "section": "A",
               "photos": [(io.BytesIO(img(100)), "a.jpg"), (io.BytesIO(img(102)), "b.jpg")]},
               content_type="multipart/form-data")
    assert r.status_code == 200, r.data; print("create:", r.get_json()["photos"])
    c.post("/api/students", data={"roll_no": "0102", "name": "Sara", "photos": [(io.BytesIO(img(200)), "a.jpg")]},
           content_type="multipart/form-data")
    assert c.get("/students/0101").status_code == 200
    r = c.post("/api/recognize", data=img(101), content_type="image/jpeg")
    j = r.get_json(); assert r.status_code == 200 and j["results"][0]["roll"] == "0101", j; print("recognize:", j["results"][0]["status"])
    j = c.post("/api/recognize", data=img(101), content_type="image/jpeg").get_json()
    assert j["results"][0]["status"] in ("already", "duplicate"), j
    r = c.post("/api/scan-photo", data={"photo": (io.BytesIO(img(200)), "g.jpg")}, content_type="multipart/form-data")
    assert r.status_code == 200, r.data; print("scan:", {k: r.get_json()[k] for k in ("faces", "marked")})
    r = c.post("/api/attendance/set", json={"roll_no": "0101", "date": "2026-12-01", "present": True}); assert r.status_code == 200, r.data
    assert c.get("/attendance?date=2026-12-01").status_code == 200
    for u in ["/export/sheet.csv", "/export/sheet.xlsx", "/export/records.csv", "/export/report.xlsx"]:
        assert c.get(u).status_code == 200, u
    assert c.get("/reports?from=2026-12-01&to=2026-12-31").status_code == 200
    assert c.post("/api/settings", json={"tolerance": "0.45"}).status_code == 200
    assert c.put("/api/students/0101", json={"name": "Ali K", "section": "B"}).status_code == 200
    assert c.post("/api/rebuild").status_code == 200
    assert c.post("/api/reset-attendance", json={"confirm": "RESET"}).status_code == 200
    assert c.delete("/api/students/0102").status_code == 200
    assert c.get("/logout").status_code in (200, 302)
    assert c.get("/api/rebuild").status_code in (401, 405)
    print("ALL WEB TESTS PASSED")

def test_web():
    try: run()
    finally: shutil.rmtree(TMP, ignore_errors=True)
if __name__ == "__main__":
    try: run()
    finally: shutil.rmtree(TMP, ignore_errors=True)
