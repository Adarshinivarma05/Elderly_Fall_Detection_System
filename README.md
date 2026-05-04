# 🛡️ FallGuard AI — Fall Detection and Emergency Alert System

An AI-powered system that detects human falls from pre-recorded video using **YOLOv8** and triggers emergency alerts via **Twilio** (SMS + Voice Call). Built with **Flask**, **SQLite**, and a modern responsive UI.

---

## 📋 Features

- **AI Fall Detection** — YOLOv8 human detection with posture-based fall analysis
- **Multi-Frame Confirmation** — 8 consecutive frames required to confirm fall (reduces false positives)
- **Emergency SMS Alerts** — Instant Twilio SMS to all registered contacts
- **Automated Voice Calls** — Priority-based voice call to emergency contacts
- **Admin Dashboard** — User management, fall logs, Chart.js analytics
- **Caregiver Dashboard** — Personal alerts, history, profile management
- **Role-Based Access** — Admin and Caregiver roles with separate dashboards
- **Real-Time Processing** — SSE streaming for live video processing progress
- **Audible Alarm** — Web Audio API beep on fall detection

---

## 🛠️ Tech Stack

| Component | Technology |
|-----------|-----------|
| Backend | Flask (Python) |
| AI Model | YOLOv8 (Ultralytics) |
| Database | SQLite |
| Alerts | Twilio (SMS + Voice) |
| Frontend | HTML, CSS, JavaScript |
| Charts | Chart.js |
| Font | Poppins (Google Fonts) |

---

## 🚀 Quick Start

### 1. Clone & Navigate

```bash
cd Elderly_Fall_Detection_System
```

### 2. Create Virtual Environment

```bash
python -m venv venv
venv\Scripts\activate        # Windows
# source venv/bin/activate   # Linux/Mac
```

### 3. Install Dependencies

```bash
pip install -r requirements.txt
```

### 4. Configure Environment

```bash
copy .env.example .env
# Edit .env with your Twilio credentials
```

**Required `.env` values:**
```
SECRET_KEY=your-secret-key
TWILIO_ACCOUNT_SID=your-sid
TWILIO_AUTH_TOKEN=your-token
TWILIO_FROM_NUMBER=+1234567890
```

### 5. Run the Application

```bash
python app.py
```

Visit **http://127.0.0.1:5000** in your browser.

---

## 👤 Default Admin Credentials

| Field | Value |
|-------|-------|
| Email | `admin@falldetect.com` |
| Password | `Admin@123` |

The admin account is automatically created on first run.

---

## 📁 Project Structure

```
Elderly_Fall_Detection_System/
├── app.py                    # Flask entry point
├── config.py                 # Configuration & environment variables
├── requirements.txt          # Python dependencies
├── .env.example              # Environment variable template
├── README.md                 # This file
│
├── modules/
│   ├── database.py           # SQLite database operations
│   ├── detection.py          # YOLOv8 fall detection logic
│   └── alerts.py             # Twilio SMS + Voice alerts
│
├── routes/
│   ├── auth.py               # Login, register, logout
│   ├── admin.py              # Admin dashboard & user management
│   ├── caregiver.py          # Caregiver dashboard & profile
│   └── detection.py          # Video upload & SSE processing
│
├── templates/
│   ├── base.html             # Base template
│   ├── dashboard_base.html   # Dashboard layout with sidebar
│   ├── landing.html          # Landing page
│   ├── auth/                 # Login & Register
│   ├── admin/                # Admin dashboard, users, logs
│   ├── caregiver/            # Caregiver dashboard, logs, profile
│   └── detection/            # Upload & processing views
│
└── static/
    ├── css/                  # Design system & page styles
    ├── js/                   # Client-side logic
    └── uploads/              # Uploaded video files
```

---

## 🔄 System Flow

1. **Register** → Caregiver creates account with emergency contacts
2. **Login** → Session-based authentication, role-based redirect
3. **Upload Video** → Drag-and-drop or browse for video file
4. **AI Processing** → YOLOv8 detects humans, analyzes posture frame-by-frame
5. **Fall Confirmation** → Multi-frame validation confirms fall event
6. **Alert Trigger** → SMS + voice call sent via Twilio to all contacts
7. **Event Logging** → Fall event saved to SQLite database
8. **Dashboard** → View analytics, logs, and manage users

---

## ⚠️ Notes

- **Twilio** credentials are optional. Without them, falls are still detected and logged — alerts are silently skipped.
- **YOLOv8 model** (`yolov8n.pt`) auto-downloads on first run (~6MB).
- **Video processing** runs synchronously per request. For production, consider using Celery with Redis.
- The system is designed for **pre-recorded video** analysis, not real-time camera streaming.

---

## 📄 License

Built for educational and demonstration purposes. 
© 2026 FallGuard AI.
