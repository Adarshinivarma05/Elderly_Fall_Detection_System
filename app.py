"""
FallGuard AI — Fall Detection and Emergency Alert System
=========================================================
Main Flask application entry point.

This system detects human falls from pre-recorded video using YOLOv8
and triggers emergency alerts (SMS + voice call) via Twilio API.
It logs events in SQLite and provides dashboards for caregivers and admins.

Author: FallGuard AI Team
"""

import os
from flask import Flask, redirect, url_for, session
from config import Config
from modules.database import init_db

# Import route blueprints
from routes.auth import auth_bp
from routes.admin import admin_bp
from routes.caregiver import caregiver_bp
from routes.detection import detection_bp


def create_app():
    """Application factory to create and configure the Flask app."""
    app = Flask(__name__)

    # Load configuration
    app.config['SECRET_KEY'] = Config.SECRET_KEY
    app.config['MAX_CONTENT_LENGTH'] = Config.MAX_CONTENT_LENGTH
    app.config['UPLOAD_FOLDER'] = Config.UPLOAD_FOLDER

    # Ensure upload directory exists
    upload_dir = os.path.join(os.path.dirname(__file__), Config.UPLOAD_FOLDER)
    os.makedirs(upload_dir, exist_ok=True)

    # Initialize database
    init_db()

    # Register blueprints
    app.register_blueprint(auth_bp)
    app.register_blueprint(admin_bp)
    app.register_blueprint(caregiver_bp)
    app.register_blueprint(detection_bp)

    # ─── Root Route ─────────────────────────────────────────
    @app.route('/')
    def index():
        """Landing page or redirect to dashboard if logged in."""
        if 'user_id' in session:
            if session.get('user_role') == 'admin':
                return redirect(url_for('admin.dashboard'))
            else:
                return redirect(url_for('caregiver.dashboard'))
        from flask import render_template
        return render_template('landing.html')

    # ─── Error Handlers ────────────────────────────────────
    @app.errorhandler(404)
    def not_found(e):
        from flask import render_template
        return render_template('landing.html'), 404

    @app.errorhandler(413)
    def file_too_large(e):
        from flask import flash
        flash('File too large. Maximum size is 500MB.', 'error')
        return redirect(url_for('detection.upload'))

    @app.errorhandler(500)
    def server_error(e):
        from flask import render_template
        return render_template('landing.html'), 500

    return app


# ─── Application Entry Point ───────────────────────────────────
if __name__ == '__main__':
    app = create_app()
    print("\n" + "=" * 60)
    print("🛡️  FallGuard AI — Fall Detection System")
    print("=" * 60)
    print(f"  🌐 Running on: http://127.0.0.1:5000")
    print(f"  👤 Admin Login: {Config.ADMIN_EMAIL} / {Config.ADMIN_PASSWORD}")
    print(f"  📁 Upload Dir:  {Config.UPLOAD_FOLDER}")
    print(f"  🗄️  Database:    {Config.DATABASE_PATH}")
    print(f"  📡 Twilio:      {'✅ Configured' if Config.TWILIO_ACCOUNT_SID else '❌ Not configured'}")
    print("=" * 60 + "\n")

    app.run(
        host='0.0.0.0',
        port=5000,
        debug=Config.DEBUG,
        threaded=True
    )
