"""
Admin dashboard routes for the Fall Detection System.
Provides user management, fall event logs, and analytics for administrators.
"""

from flask import Blueprint, render_template, request, redirect, url_for, session, flash, jsonify
from functools import wraps
from modules.database import (
    get_all_users, get_fall_events, get_fall_stats,
    get_total_users, update_user, delete_user, get_user_by_id
)

admin_bp = Blueprint('admin', __name__, url_prefix='/admin')


def admin_required(f):
    """Decorator to require admin role for access."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        if 'user_id' not in session:
            flash('Please login to access this page.', 'error')
            return redirect(url_for('auth.login'))
        if session.get('user_role') != 'admin':
            flash('Access denied. Admin privileges required.', 'error')
            return redirect(url_for('auth.login'))
        return f(*args, **kwargs)
    return decorated_function


@admin_bp.route('/dashboard')
@admin_required
def dashboard():
    """Admin dashboard with overview statistics and analytics."""
    stats = get_fall_stats()
    total_users = get_total_users()
    recent_events = get_fall_events(limit=10)

    return render_template('admin/dashboard.html',
                           stats=stats,
                           total_users=total_users,
                           recent_events=recent_events)


@admin_bp.route('/users')
@admin_required
def users():
    """View and manage all registered users."""
    all_users = get_all_users()
    return render_template('admin/users.html', users=all_users)


@admin_bp.route('/users/<int:user_id>/edit', methods=['POST'])
@admin_required
def edit_user(user_id):
    """Edit a user's details."""
    name = request.form.get('name', '').strip()
    email = request.form.get('email', '').strip().lower()
    role = request.form.get('role', 'caregiver')
    contact_1 = request.form.get('contact_1', '').strip()
    contact_2 = request.form.get('contact_2', '').strip()
    contact_3 = request.form.get('contact_3', '').strip()

    if not name or not email or not contact_1:
        flash('Name, email, and primary contact are required.', 'error')
        return redirect(url_for('admin.users'))

    success = update_user(user_id,
                          name=name, email=email, role=role,
                          contact_1=contact_1, contact_2=contact_2, contact_3=contact_3)

    if success:
        flash(f'User "{name}" updated successfully.', 'success')
    else:
        flash('Failed to update user.', 'error')

    return redirect(url_for('admin.users'))


@admin_bp.route('/users/<int:user_id>/delete', methods=['POST'])
@admin_required
def remove_user(user_id):
    """Delete a user from the system."""
    user = get_user_by_id(user_id)
    if user and user['role'] == 'admin':
        flash('Cannot delete admin users.', 'error')
        return redirect(url_for('admin.users'))

    delete_user(user_id)
    flash('User deleted successfully.', 'success')
    return redirect(url_for('admin.users'))


@admin_bp.route('/logs')
@admin_required
def logs():
    """View all fall detection event logs."""
    events = get_fall_events(limit=100)
    stats = get_fall_stats()
    return render_template('admin/logs.html', events=events, stats=stats)


@admin_bp.route('/api/stats')
@admin_required
def api_stats():
    """API endpoint for dashboard chart data."""
    stats = get_fall_stats()
    return jsonify(stats)
