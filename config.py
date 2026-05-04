"""
Configuration module for the Fall Detection System.
Loads environment variables and defines application constants.
"""

import os
from dotenv import load_dotenv

# Load environment variables from .env file
load_dotenv()


class Config:
    """Application configuration class."""

    # Flask
    SECRET_KEY = os.getenv('SECRET_KEY', 'falldetect-secret-key-change-in-production')
    DEBUG = os.getenv('FLASK_DEBUG', 'True').lower() == 'true'

    # Database
    DATABASE_PATH = os.getenv('DATABASE_PATH', 'fall_detection.db')

    # File Upload
    UPLOAD_FOLDER = os.getenv('UPLOAD_FOLDER', 'static/uploads')
    ALLOWED_EXTENSIONS = {'mp4', 'avi', 'mov', 'mkv', 'wmv'}
    MAX_CONTENT_LENGTH = 500 * 1024 * 1024  # 500MB max upload

    # Twilio
    TWILIO_ACCOUNT_SID = os.getenv('TWILIO_ACCOUNT_SID', '')
    TWILIO_AUTH_TOKEN = os.getenv('TWILIO_AUTH_TOKEN', '')
    TWILIO_FROM_NUMBER = os.getenv('TWILIO_FROM_NUMBER', '')
    # Optional: use a Messaging Service SID for SMS (recommended for US A2P 10DLC).
    # When set, SMS uses this instead of TWILIO_FROM_NUMBER; voice still uses TWILIO_FROM_NUMBER.
    TWILIO_MESSAGING_SERVICE_SID = os.getenv('TWILIO_MESSAGING_SERVICE_SID', '').strip()

    # Detection Settings
    YOLO_MODEL = 'yolov8n-pose.pt'
    FALL_ANGLE_THRESHOLD = 45          # Angle to horizontal (degrees). Below this = fallen
    FALL_CONFIRMATION_FRAMES = 4       # consecutive frames to confirm fall
    FALL_COOLDOWN_SECONDS = 30         # minimum time between alerts
    DETECTION_CONFIDENCE = 0.5         # YOLO confidence threshold

    # Admin Seed
    ADMIN_EMAIL = 'admin@falldetect.com'
    ADMIN_PASSWORD = 'Admin@123'
    ADMIN_NAME = 'System Admin'
