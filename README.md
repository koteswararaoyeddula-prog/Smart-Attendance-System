Smart Attendance System

A camera-based student attendance management
system using Python and OpenCV.

Live Demo

https://smart-attendance-system-sp3v.onrender.com

GitHub Repository

https://github.com/koteswararaoyeddula-prog/Smart-Attendance-System

Features

- Student registration
- Face detection
- Camera attendance
- Duplicate attendance prevention
- Attendance records
- CSV export
- Responsive web dashboard

Technologies

- Python
- Flask
- OpenCV
- SQLite
- HTML, CSS and JavaScript

Installation

1. Clone repository

git clone https://github.com/koteswararaoyeddula-prog/Smart-Attendance-System.git

cd Smart-Attendance-System

2. Install dependencies

pip install -r requirements.txt

3. Run application

python app.py

4. Open browser

http://127.0.0.1:5000

Default Demo PIN

1234

Change the PIN using ATTENDANCE_PIN
environment variable before deployment.

Deployment

Deploy using Render Web Services.

Live Website:

https://smart-attendance-system-sp3v.onrender.com

Build Command:
pip install -r requirements.txt

Start Command:
gunicorn app:app

Important

This project performs face detection,
not face identity recognition.

It is an educational prototype.
Do not use it as a production attendance
system without authentication, persistent
database storage and security improvements.

License

MIT License
