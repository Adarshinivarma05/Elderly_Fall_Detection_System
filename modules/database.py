"""
Database module for the Fall Detection System.
Handles SQLite database initialization, user management, and fall event logging.
"""

import sqlite3
import os
from datetime import datetime
from werkzeug.security import generate_password_hash, check_password_hash
from config import Config


def get_db_connection():
    """Create and return a database connection with row factory."""
    conn = sqlite3.connect(Config.DATABASE_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db():
    """Initialize the database with required tables and seed admin user."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Create users table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS users (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL,
            email TEXT UNIQUE NOT NULL,
            password_hash TEXT NOT NULL,
            role TEXT NOT NULL DEFAULT 'caregiver',
            contact_1 TEXT NOT NULL,
            contact_2 TEXT DEFAULT '',
            contact_3 TEXT DEFAULT '',
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    ''')

    # Create fall_events table
    cursor.execute('''
        CREATE TABLE IF NOT EXISTS fall_events (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL,
            timestamp TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            status TEXT NOT NULL DEFAULT 'detected',
            video_filename TEXT DEFAULT '',
            frame_number INTEGER DEFAULT 0,
            alert_sent INTEGER DEFAULT 0,
            notes TEXT DEFAULT '',
            FOREIGN KEY (user_id) REFERENCES users(id) ON DELETE CASCADE
        )
    ''')

    conn.commit()

    # Seed admin user if not exists
    admin = cursor.execute(
        'SELECT id FROM users WHERE email = ?', (Config.ADMIN_EMAIL,)
    ).fetchone()

    if not admin:
        cursor.execute('''
            INSERT INTO users (name, email, password_hash, role, contact_1)
            VALUES (?, ?, ?, 'admin', '+0000000000')
        ''', (
            Config.ADMIN_NAME,
            Config.ADMIN_EMAIL,
            generate_password_hash(Config.ADMIN_PASSWORD)
        ))
        conn.commit()
        print(f"[DB] Admin user seeded: {Config.ADMIN_EMAIL} / {Config.ADMIN_PASSWORD}")

    conn.close()
    print("[DB] Database initialized successfully.")


# ─── User Operations ───────────────────────────────────────────────

def create_user(name, email, password, contact_1, contact_2='', contact_3='', role='caregiver'):
    """Create a new user with hashed password. Returns user id or None on error."""
    conn = get_db_connection()
    try:
        cursor = conn.cursor()
        cursor.execute('''
            INSERT INTO users (name, email, password_hash, role, contact_1, contact_2, contact_3)
            VALUES (?, ?, ?, ?, ?, ?, ?)
        ''', (name, email, generate_password_hash(password), role, contact_1, contact_2, contact_3))
        conn.commit()
        return cursor.lastrowid
    except sqlite3.IntegrityError:
        return None
    finally:
        conn.close()


def get_user_by_email(email):
    """Fetch a user by email address."""
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE email = ?', (email,)).fetchone()
    conn.close()
    return user


def get_user_by_id(user_id):
    """Fetch a user by their ID."""
    conn = get_db_connection()
    user = conn.execute('SELECT * FROM users WHERE id = ?', (user_id,)).fetchone()
    conn.close()
    return user


def verify_user(email, password):
    """Verify user credentials. Returns user row or None."""
    user = get_user_by_email(email)
    if user and check_password_hash(user['password_hash'], password):
        return user
    return None


def get_all_users():
    """Fetch all registered users."""
    conn = get_db_connection()
    users = conn.execute('SELECT * FROM users ORDER BY created_at DESC').fetchall()
    conn.close()
    return users


def update_user(user_id, **kwargs):
    """Update user fields. Accepts any valid column name as keyword argument."""
    conn = get_db_connection()
    allowed_fields = ['name', 'email', 'role', 'contact_1', 'contact_2', 'contact_3']
    updates = []
    values = []

    for field, value in kwargs.items():
        if field in allowed_fields:
            updates.append(f"{field} = ?")
            values.append(value)

    if not updates:
        conn.close()
        return False

    values.append(user_id)
    query = f"UPDATE users SET {', '.join(updates)} WHERE id = ?"
    conn.execute(query, values)
    conn.commit()
    conn.close()
    return True


def update_user_password(user_id, new_password):
    """Update a user's password with proper hashing."""
    conn = get_db_connection()
    conn.execute(
        'UPDATE users SET password_hash = ? WHERE id = ?',
        (generate_password_hash(new_password), user_id)
    )
    conn.commit()
    conn.close()
    return True


def delete_user(user_id):
    """Delete a user by ID."""
    conn = get_db_connection()
    conn.execute('DELETE FROM users WHERE id = ?', (user_id,))
    conn.commit()
    conn.close()
    return True


def get_user_contacts(user_id):
    """Get the emergency contacts for a user in priority order."""
    user = get_user_by_id(user_id)
    if not user:
        return []
    contacts = []
    for field in ['contact_1', 'contact_2', 'contact_3']:
        if user[field] and user[field].strip():
            contacts.append(user[field].strip())
    return contacts


# ─── Fall Event Operations ──────────────────────────────────────────

def log_fall_event(user_id, status='detected', video_filename='', frame_number=0, notes=''):
    """Log a new fall detection event."""
    conn = get_db_connection()
    cursor = conn.cursor()
    cursor.execute('''
        INSERT INTO fall_events (user_id, status, video_filename, frame_number, notes)
        VALUES (?, ?, ?, ?, ?)
    ''', (user_id, status, video_filename, frame_number, notes))
    conn.commit()
    event_id = cursor.lastrowid
    conn.close()
    return event_id


def update_fall_event(event_id, **kwargs):
    """Update a fall event's fields."""
    conn = get_db_connection()
    allowed_fields = ['status', 'alert_sent', 'notes']
    updates = []
    values = []

    for field, value in kwargs.items():
        if field in allowed_fields:
            updates.append(f"{field} = ?")
            values.append(value)

    if updates:
        values.append(event_id)
        query = f"UPDATE fall_events SET {', '.join(updates)} WHERE id = ?"
        conn.execute(query, values)
        conn.commit()

    conn.close()


def get_fall_events(user_id=None, limit=50):
    """Get fall events, optionally filtered by user_id."""
    conn = get_db_connection()
    if user_id:
        events = conn.execute('''
            SELECT fe.*, u.name as user_name, u.email as user_email
            FROM fall_events fe
            JOIN users u ON fe.user_id = u.id
            WHERE fe.user_id = ?
            ORDER BY fe.timestamp DESC
            LIMIT ?
        ''', (user_id, limit)).fetchall()
    else:
        events = conn.execute('''
            SELECT fe.*, u.name as user_name, u.email as user_email
            FROM fall_events fe
            JOIN users u ON fe.user_id = u.id
            ORDER BY fe.timestamp DESC
            LIMIT ?
        ''', (limit,)).fetchall()
    conn.close()
    return events


def get_fall_stats(user_id=None):
    """Get fall detection statistics for dashboards."""
    conn = get_db_connection()
    stats = {}

    # Base WHERE clause
    user_filter = "WHERE fe.user_id = ?" if user_id else ""
    params = (user_id,) if user_id else ()

    # Total falls
    stats['total'] = conn.execute(
        f"SELECT COUNT(*) FROM fall_events fe {user_filter}", params
    ).fetchone()[0]

    # Falls today
    stats['today'] = conn.execute(
        f"SELECT COUNT(*) FROM fall_events fe {user_filter} {'AND' if user_id else 'WHERE'} DATE(fe.timestamp) = DATE('now')",
        params
    ).fetchone()[0]

    # Falls this week
    stats['this_week'] = conn.execute(
        f"SELECT COUNT(*) FROM fall_events fe {user_filter} {'AND' if user_id else 'WHERE'} fe.timestamp >= datetime('now', '-7 days')",
        params
    ).fetchone()[0]

    # Falls this month
    stats['this_month'] = conn.execute(
        f"SELECT COUNT(*) FROM fall_events fe {user_filter} {'AND' if user_id else 'WHERE'} fe.timestamp >= datetime('now', '-30 days')",
        params
    ).fetchone()[0]

    # Alerts sent
    stats['alerts_sent'] = conn.execute(
        f"SELECT COUNT(*) FROM fall_events fe {user_filter} {'AND' if user_id else 'WHERE'} fe.alert_sent = 1",
        params
    ).fetchone()[0]

    # Falls per day (last 7 days)
    daily_query = f'''
        SELECT DATE(fe.timestamp) as day, COUNT(*) as count
        FROM fall_events fe
        {user_filter}
        GROUP BY DATE(fe.timestamp)
        ORDER BY day DESC
        LIMIT 7
    '''
    stats['daily'] = [dict(row) for row in conn.execute(daily_query, params).fetchall()]

    # Falls per week (last 4 weeks) — group by ISO week
    weekly_query = f'''
        SELECT strftime('%Y-W%W', fe.timestamp) as week, COUNT(*) as count
        FROM fall_events fe
        {user_filter}
        GROUP BY strftime('%Y-W%W', fe.timestamp)
        ORDER BY week DESC
        LIMIT 4
    '''
    stats['weekly'] = [dict(row) for row in conn.execute(weekly_query, params).fetchall()]

    conn.close()
    return stats


def get_total_users():
    """Count total registered users (excluding admin)."""
    conn = get_db_connection()
    count = conn.execute(
        "SELECT COUNT(*) FROM users WHERE role != 'admin'"
    ).fetchone()[0]
    conn.close()
    return count
