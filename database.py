"""
Enhanced Database module for phone monitoring system.
Uses SQLite to store device status, notifications, apps, and usage logs.
Features real-time data with SocketIO support.
"""

import sqlite3
import json
from datetime import datetime
from pathlib import Path

# Database file location
DATABASE_PATH = Path(__file__).parent / "database.db"


def get_db_connection():
    """Create a connection to the SQLite database."""
    conn = sqlite3.connect(str(DATABASE_PATH))
    conn.row_factory = sqlite3.Row
    return conn


def init_db():
    """Initialize the database with required tables."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Devices table - stores device information
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS devices (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_name TEXT UNIQUE NOT NULL,
            battery INTEGER DEFAULT 0,
            latitude REAL,
            longitude REAL,
            device_model TEXT,
            last_update DATETIME DEFAULT CURRENT_TIMESTAMP,
            connection_status TEXT DEFAULT 'offline'
        )
    """)

    # Notifications table - stores notification history
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS notifications (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id INTEGER NOT NULL,
            app_name TEXT NOT NULL,
            title TEXT,
            message TEXT NOT NULL,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(device_id) REFERENCES devices(id)
        )
    """)

    # Installed Apps table - stores list of apps
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS installed_apps (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id INTEGER NOT NULL,
            package_name TEXT NOT NULL,
            app_name TEXT NOT NULL,
            version TEXT,
            FOREIGN KEY(device_id) REFERENCES devices(id),
            UNIQUE(device_id, package_name)
        )
    """)

    # Usage Logs table - stores app usage statistics
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS usage_logs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            device_id INTEGER NOT NULL,
            app_name TEXT NOT NULL,
            duration INTEGER DEFAULT 0,
            timestamp DATETIME DEFAULT CURRENT_TIMESTAMP,
            FOREIGN KEY(device_id) REFERENCES devices(id)
        )
    """)

    # Create indexes for faster queries
    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_devices_name 
        ON devices(device_name)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_notifications_timestamp 
        ON notifications(timestamp DESC)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_notifications_device 
        ON notifications(device_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_installed_apps_device 
        ON installed_apps(device_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_usage_logs_device 
        ON usage_logs(device_id)
    """)

    cursor.execute("""
        CREATE INDEX IF NOT EXISTS idx_usage_logs_timestamp 
        ON usage_logs(timestamp DESC)
    """)

    conn.commit()
    conn.close()
    print(f"✓ Database initialized at {DATABASE_PATH}")


# ==================== DEVICE OPERATIONS ====================

def get_or_create_device(device_name, device_model=None):
    """Get or create a device entry."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("SELECT id FROM devices WHERE device_name = ?", (device_name,))
    result = cursor.fetchone()

    if result:
        device_id = result[0]
    else:
        cursor.execute("""
            INSERT INTO devices (device_name, device_model, connection_status)
            VALUES (?, ?, 'online')
        """, (device_name, device_model))
        device_id = cursor.lastrowid
        conn.commit()

    conn.close()
    return device_id


def update_device_status(device_id, battery, latitude, longitude):
    """Update device status information."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        UPDATE devices 
        SET battery = ?, latitude = ?, longitude = ?, 
            last_update = CURRENT_TIMESTAMP, connection_status = 'online'
        WHERE id = ?
    """, (battery, latitude, longitude, device_id))

    conn.commit()
    conn.close()


def get_device_status(device_id):
    """Get the latest device status."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, device_name, battery, latitude, longitude, 
               device_model, last_update, connection_status
        FROM devices WHERE id = ?
    """, (device_id,))

    result = cursor.fetchone()
    conn.close()
    return result


def get_all_devices():
    """Get all devices."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, device_name, battery, latitude, longitude, 
               device_model, last_update, connection_status
        FROM devices
    """)

    results = cursor.fetchall()
    conn.close()
    return results


# ==================== NOTIFICATION OPERATIONS ====================

def save_notification(device_id, app_name, title, message):
    """Save a notification."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO notifications (device_id, app_name, title, message, timestamp)
        VALUES (?, ?, ?, ?, CURRENT_TIMESTAMP)
    """, (device_id, app_name, title, message))

    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return new_id


def get_notifications(device_id, limit=100):
    """Get notification history for a device."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, device_id, app_name, title, message, timestamp
        FROM notifications 
        WHERE device_id = ? 
        ORDER BY timestamp DESC 
        LIMIT ?
    """, (device_id, limit))

    results = cursor.fetchall()
    conn.close()
    return results


def search_notifications(device_id, search_query, limit=50):
    """Search notification history by message content."""
    conn = get_db_connection()
    cursor = conn.cursor()

    search_pattern = f"%{search_query}%"
    cursor.execute("""
        SELECT id, device_id, app_name, title, message, timestamp
        FROM notifications 
        WHERE device_id = ? AND (message LIKE ? OR app_name LIKE ?)
        ORDER BY timestamp DESC 
        LIMIT ?
    """, (device_id, search_pattern, search_pattern, limit))

    results = cursor.fetchall()
    conn.close()
    return results


# ==================== INSTALLED APPS OPERATIONS ====================

def save_installed_apps(device_id, apps_list):
    """Save or update list of installed apps."""
    conn = get_db_connection()
    cursor = conn.cursor()

    # Clear existing apps for this device
    cursor.execute("DELETE FROM installed_apps WHERE device_id = ?", (device_id,))

    # Insert new apps
    for app in apps_list:
        cursor.execute("""
            INSERT OR REPLACE INTO installed_apps 
            (device_id, package_name, app_name, version)
            VALUES (?, ?, ?, ?)
        """, (device_id, app.get('package_name'), app.get('app_name'), app.get('version')))

    conn.commit()
    conn.close()


def get_installed_apps(device_id):
    """Get list of installed apps for a device."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, device_id, package_name, app_name, version
        FROM installed_apps 
        WHERE device_id = ? 
        ORDER BY app_name ASC
    """, (device_id,))

    results = cursor.fetchall()
    conn.close()
    return results


# ==================== USAGE LOG OPERATIONS ====================

def save_usage_log(device_id, app_name, duration=0):
    """Save app usage log."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        INSERT INTO usage_logs (device_id, app_name, duration, timestamp)
        VALUES (?, ?, ?, CURRENT_TIMESTAMP)
    """, (device_id, app_name, duration))

    new_id = cursor.lastrowid
    conn.commit()
    conn.close()
    return new_id


def get_usage_logs(device_id, limit=100):
    """Get app usage logs for a device."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT id, device_id, app_name, duration, timestamp
        FROM usage_logs 
        WHERE device_id = ? 
        ORDER BY timestamp DESC 
        LIMIT ?
    """, (device_id, limit))

    results = cursor.fetchall()
    conn.close()
    return results


def get_usage_statistics(device_id, limit=20):
    """Get aggregated app usage statistics."""
    conn = get_db_connection()
    cursor = conn.cursor()

    cursor.execute("""
        SELECT app_name, COUNT(*) as count, SUM(duration) as total_duration
        FROM usage_logs 
        WHERE device_id = ? 
        GROUP BY app_name
        ORDER BY count DESC 
        LIMIT ?
    """, (device_id, limit))

    results = cursor.fetchall()
    conn.close()
    return results


# ==================== UTILITY FUNCTIONS ====================

def format_db_row_to_dict(row):
    """Convert sqlite3.Row object to dictionary."""
    if row is None:
        return None
    return dict(row)


def format_db_rows_to_list(rows):
    """Convert list of sqlite3.Row objects to list of dicts."""
    return [dict(row) for row in rows]


if __name__ == "__main__":
    init_db()
