"""
Caregiver dashboard routes for the Fall Detection System.
Provides personal fall monitoring, alert history, and profile management.
"""

from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from functools import wraps
from modules.database import (
    get_fall_events, get_fall_stats, get_user_by_id,
    update_user, update_user_password
)

caregiver_bp = Blueprint('caregiver', __name__, url_prefix='/caregiver')


def login_required(f):
    """Decorator to require authentication."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


@caregiver_bp.route('/dashboard')
@login_required
def dashboard():
    """Caregiver dashboard with personal fall statistics and recent alerts."""
    user_id = session['user_id']
    stats = get_fall_stats(user_id=user_id)
    recent_events = get_fall_events(user_id=user_id, limit=10)
    user = get_user_by_id(user_id)

    return render_template('caregiver/dashboard.html',
                           stats=stats,
                           recent_events=recent_events,
                           user=user)


@caregiver_bp.route('/logs')
@login_required
def logs():
    """View personal fall detection event history."""
    user_id = session['user_id']
    events = get_fall_events(user_id=user_id, limit=100)
    stats = get_fall_stats(user_id=user_id)

    return render_template('caregiver/logs.html',
                           events=events,
                           stats=stats)


@caregiver_bp.route('/profile', methods=['GET', 'POST'])
@login_required
def profile():
    """View and update personal profile and emergency contacts."""
    user_id = session['user_id']

    if request.method == 'POST':
        action = request.form.get('action', 'update_contacts')

        if action == 'update_contacts':
            name = request.form.get('name', '').strip()
            contact_1 = request.form.get('contact_1', '').strip()
            contact_2 = request.form.get('contact_2', '').strip()
            contact_3 = request.form.get('contact_3', '').strip()

            if not name:
                flash('Name is required.', 'error')
            elif not contact_1:
                flash('Primary contact number is required.', 'error')
            else:
                update_user(user_id, name=name,
                            contact_1=contact_1, contact_2=contact_2, contact_3=contact_3)
                session['user_name'] = name  # Update session
                flash('Profile updated successfully.', 'success')

        elif action == 'change_password':
            current_password = request.form.get('current_password', '')
            new_password = request.form.get('new_password', '')
            confirm_password = request.form.get('confirm_password', '')

            if not current_password or not new_password:
                flash('All password fields are required.', 'error')
            elif len(new_password) < 6:
                flash('New password must be at least 6 characters.', 'error')
            elif new_password != confirm_password:
                flash('New passwords do not match.', 'error')
            else:
                from modules.database import verify_user
                user = get_user_by_id(user_id)
                verified = verify_user(user['email'], current_password)
                if verified:
                    update_user_password(user_id, new_password)
                    flash('Password changed successfully.', 'success')
                else:
                    flash('Current password is incorrect.', 'error')

        return redirect(url_for('caregiver.profile'))

    user = get_user_by_id(user_id)
    return render_template('caregiver/profile.html', user=user)


@caregiver_bp.route('/api/stats')
@login_required
def api_stats():
    """API endpoint for caregiver chart data."""
    user_id = session['user_id']
    stats = get_fall_stats(user_id=user_id)
    return jsonify(stats)
