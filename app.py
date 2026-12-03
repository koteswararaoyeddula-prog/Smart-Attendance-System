
import os
import cv2
import csv
import base64
import sqlite3
import io
import numpy as np

from datetime import datetime
from zoneinfo import ZoneInfo

from flask import (
    Flask, render_template, request,
    jsonify, Response
)

app = Flask(__name__)

DB_PATH = os.environ.get("DB_PATH", "attendance.db")
ATTENDANCE_PIN = os.environ.get("ATTENDANCE_PIN", "1234")

# India Standard Time
INDIA_TZ = ZoneInfo("Asia/Kolkata")

# OpenCV face detector
cascade_path = (
    cv2.data.haarcascades
    + "haarcascade_frontalface_default.xml"
)

face_detector = cv2.CascadeClassifier(cascade_path)


def get_india_time():
    return datetime.now(INDIA_TZ)


def connect_db():
    return sqlite3.connect(DB_PATH)


def initialize_db():
    with connect_db() as db:
        db.execute("""
            CREATE TABLE IF NOT EXISTS students (
                student_id TEXT PRIMARY KEY,
                name TEXT NOT NULL
            )
        """)

        db.execute("""
            CREATE TABLE IF NOT EXISTS attendance (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id TEXT NOT NULL,
                attendance_date TEXT NOT NULL,
                attendance_time TEXT NOT NULL,
                UNIQUE(student_id, attendance_date)
            )
        """)


initialize_db()


@app.route("/")
def home():
    return render_template("index.html")


@app.route("/api/register", methods=["POST"])
def register():

    data = request.get_json(silent=True) or {}

    name = str(data.get("name", "")).strip()
    student_id = str(data.get("student_id", "")).strip()
    pin = str(data.get("pin", ""))

    if pin != ATTENDANCE_PIN:
        return jsonify({"error": "Incorrect admin PIN"}), 403

    if not name or not student_id:
        return jsonify({"error": "Enter name and student ID"}), 400

    if len(name) > 80 or len(student_id) > 30:
        return jsonify({"error": "Input is too long"}), 400

    try:
        with connect_db() as db:
            db.execute(
                "INSERT INTO students VALUES (?, ?)",
                (student_id, name)
            )

        return jsonify({"message": "Student registered!"})

    except sqlite3.IntegrityError:
        return jsonify({"error": "Student ID already exists"}), 409


@app.route("/api/attendance", methods=["POST"])
def mark_attendance():

    data = request.get_json(silent=True) or {}

    student_id = str(data.get("student_id", "")).strip()
    pin = str(data.get("pin", ""))
    image_data = data.get("image", "")

    if pin != ATTENDANCE_PIN:
        return jsonify({"error": "Incorrect admin PIN"}), 403

    if not student_id or not image_data:
        return jsonify({
            "error": "Student ID and camera image required"
        }), 400

    if not isinstance(image_data, str):
        return jsonify({"error": "Invalid camera image"}), 400

    if len(image_data) > 4_000_000:
        return jsonify({"error": "Image is too large"}), 413

    try:
        with connect_db() as db:
            student = db.execute(
                "SELECT name FROM students WHERE student_id = ?",
                (student_id,)
            ).fetchone()

        if not student:
            return jsonify({"error": "Student not registered"}), 404

        # Decode camera image
        encoded = image_data.split(",")[-1]
        raw = base64.b64decode(encoded, validate=True)

        if len(raw) > 2_000_000:
            return jsonify({"error": "Image is too large"}), 413

        image_array = np.frombuffer(raw, dtype=np.uint8)
        image = cv2.imdecode(image_array, cv2.IMREAD_COLOR)

        if image is None:
            return jsonify({
                "error": "Invalid camera image"
            }), 400

        gray = cv2.cvtColor(image, cv2.COLOR_BGR2GRAY)

        faces = face_detector.detectMultiScale(
            gray,
            scaleFactor=1.1,
            minNeighbors=5,
            minSize=(60, 60)
        )

        if len(faces) == 0:
            return jsonify({
                "error": "No face detected. Try again."
            }), 400

        # Get current Indian date and time
        now = get_india_time()

        attendance_date = now.strftime("%Y-%m-%d")
        attendance_time = now.strftime("%H:%M:%S")

        try:
            with connect_db() as db:
                db.execute("""
                    INSERT INTO attendance
                    (student_id, attendance_date, attendance_time)
                    VALUES (?, ?, ?)
                """, (
                    student_id,
                    attendance_date,
                    attendance_time
                ))

        except sqlite3.IntegrityError:
            return jsonify({
                "error": "Attendance already marked today"
            }), 409

        return jsonify({
            "message": "Attendance marked successfully!",
            "student": student[0],
            "date": attendance_date,
            "time": attendance_time,
            "timezone": "Asia/Kolkata"
        })

    except (ValueError, TypeError):
        return jsonify({
            "error": "Invalid camera image"
        }), 400


@app.route("/api/students")
def students():

    with connect_db() as db:
        rows = db.execute("""
            SELECT student_id, name
            FROM students
            ORDER BY name
        """).fetchall()

    return jsonify([
        {
            "student_id": row[0],
            "name": row[1]
        }
        for row in rows
    ])


@app.route("/api/records")
def records():

    with connect_db() as db:
        rows = db.execute("""
            SELECT a.student_id, s.name,
                   a.attendance_date, a.attendance_time
            FROM attendance a
            JOIN students s ON s.student_id = a.student_id
            ORDER BY a.id DESC
            LIMIT 200
        """).fetchall()

    return jsonify([
        {
            "student_id": r[0],
            "name": r[1],
            "date": r[2],
            "time": r[3]
        }
        for r in rows
    ])


@app.route("/api/export")
def export_csv():

    with connect_db() as db:
        rows = db.execute("""
            SELECT a.student_id, s.name,
                   a.attendance_date, a.attendance_time
            FROM attendance a
            JOIN students s ON s.student_id = a.student_id
            ORDER BY a.attendance_date DESC
        """).fetchall()

    output = io.StringIO()
    writer = csv.writer(output)

    writer.writerow([
        "Student ID", "Name", "Date", "Time"
    ])

    writer.writerows(rows)

    return Response(
        output.getvalue(),
        mimetype="text/csv",
        headers={
            "Content-Disposition":
            "attachment; filename=attendance.csv"
        }
    )


@app.route("/health")
def health():
    return jsonify({
        "status": "healthy",
        "timezone": "Asia/Kolkata",
        "current_time": get_india_time().strftime(
            "%Y-%m-%d %H:%M:%S"
        )
    })


if __name__ == "__main__":
    app.run(
        host="0.0.0.0",
        port=int(os.environ.get("PORT", 5000))
        )
    
