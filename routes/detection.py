"""
Detection routes for the Fall Detection System.
Handles video upload, processing with YOLOv8, real-time SSE streaming,
and serving the processed output video.
"""

import os
import json
from flask import (Blueprint, render_template, request, redirect,
                   url_for, session, flash, Response, send_from_directory)
from functools import wraps
from werkzeug.utils import secure_filename
from config import Config
from modules.detection import process_video

detection_bp = Blueprint('detection', __name__, url_prefix='/detection')


def login_required(f):
    """Decorator to require authentication."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


def allowed_file(filename):
    """Check if the file extension is in the allowed set."""
    return ('.' in filename and
            filename.rsplit('.', 1)[1].lower() in Config.ALLOWED_EXTENSIONS)


def get_upload_dir():
    """Return the absolute path to the uploads directory."""
    return os.path.join(os.path.dirname(os.path.dirname(__file__)),
                        Config.UPLOAD_FOLDER)


@detection_bp.route('/', methods=['GET', 'POST'])
@login_required
def upload():
    """Video upload page and file handling."""
    if request.method == 'POST':
        if 'video' not in request.files:
            flash('No video file selected.', 'error')
            return redirect(request.url)

        file = request.files['video']
        if not file or file.filename == '':
            flash('No video file selected.', 'error')
            return redirect(request.url)

        if not allowed_file(file.filename):
            flash('Invalid format. Allowed: MP4, AVI, MOV, MKV, WMV', 'error')
            return redirect(request.url)

        import time as _time
        filename = secure_filename(file.filename)
        name, ext = os.path.splitext(filename)
        filename = f"{name}_{int(_time.time())}{ext}"

        upload_dir = get_upload_dir()
        os.makedirs(upload_dir, exist_ok=True)

        filepath = os.path.join(upload_dir, filename)
        file.save(filepath)

        flash('Video uploaded — analysis starting…', 'success')
        return render_template('detection/process.html', filename=filename)

    return render_template('detection/upload.html')


@detection_bp.route('/process/<filename>')
@login_required
def process(filename):
    """SSE endpoint — streams preview frames + progress as JSON events."""
    video_path = os.path.join(get_upload_dir(), secure_filename(filename))

    if not os.path.exists(video_path):
        def err():
            yield f"data: {json.dumps({'type': 'error', 'message': 'Video not found.'})}\n\n"
        return Response(err(), mimetype='text/event-stream')

    user_id = session.get('user_id', 1)

    def generate():
        try:
            for event in process_video(video_path, user_id):
                yield event
        except Exception as exc:
            yield f"data: {json.dumps({'type': 'error', 'message': str(exc)})}\n\n"

    return Response(
        generate(),
        mimetype='text/event-stream',
        headers={
            'Cache-Control':    'no-cache',
            'X-Accel-Buffering': 'no',
            'Connection':       'keep-alive',
        }
    )


@detection_bp.route('/video/<filename>')
@login_required
def serve_video(filename):
    """Serve a processed (or original) video file from the uploads directory."""
    upload_dir = get_upload_dir()
    safe_name  = secure_filename(filename)
    full_path  = os.path.join(upload_dir, safe_name)

    if not os.path.exists(full_path):
        return "Video not found", 404

    return send_from_directory(upload_dir, safe_name,
                               mimetype='video/mp4')
