"""
Enhanced Phone Monitoring System - Flask Backend with Real-time WebSocket Support
Receives device data from Android phone, stores it, and broadcasts updates via SocketIO
"""

import os
import json
import logging
from datetime import datetime, timedelta
from functools import wraps
from collections import defaultdict
from flask import Flask, request, jsonify, render_template
from flask_cors import CORS
from flask_socketio import SocketIO, emit, join_room, leave_room
from dotenv import load_dotenv
from database import (
    init_db, get_or_create_device, update_device_status,
    get_device_status, get_all_devices,
    save_notification, get_notifications, search_notifications,
    save_installed_apps, get_installed_apps,
    save_usage_log, get_usage_logs, get_usage_statistics,
    format_db_row_to_dict, format_db_rows_to_list
)

# Load environment variables
load_dotenv()

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler()
    ]
)
logger = logging.getLogger(__name__)

# Initialize Flask app with SocketIO
app = Flask(__name__, template_folder='templates', static_folder='static')
CORS(app)
socketio = SocketIO(app, cors_allowed_origins="*")

# Configuration
API_KEY = os.getenv('API_KEY', 'e23c878c2c0783985a0331f304fc73ba6b0449063f756ea9b88f6bf50386f776')
app.config['JSON_AS_ASCII'] = False
app.config['JSON_SORT_KEYS'] = False

# Rate limiting dictionary: {ip_address: [timestamps]}
rate_limit_data = defaultdict(list)
RATE_LIMIT_REQUESTS = 100  # requests per minute
RATE_LIMIT_WINDOW = 60  # seconds

# Initialize database on startup
init_db()

# Connected clients tracking
connected_clients = {}


def check_rate_limit(client_ip):
    """Simple rate limiting to prevent abuse."""
    now = datetime.now().timestamp()
    window_start = now - RATE_LIMIT_WINDOW

    # Remove old timestamps
    rate_limit_data[client_ip] = [
        ts for ts in rate_limit_data[client_ip] if ts > window_start
    ]

    # Check limit
    if len(rate_limit_data[client_ip]) >= RATE_LIMIT_REQUESTS:
        return False

    # Add current timestamp
    rate_limit_data[client_ip].append(now)
    return True


def require_api_key(f):
    """Decorator to require API key authentication."""
    @wraps(f)
    def decorated_function(*args, **kwargs):
        api_key = request.headers.get('X-API-Key')
        client_ip = request.remote_addr

        # Check rate limit
        if not check_rate_limit(client_ip):
            return jsonify({'error': 'Rate limit exceeded'}), 429

        if not api_key:
            return jsonify({'error': 'Missing API key'}), 401

        if api_key != API_KEY:
            return jsonify({'error': 'Invalid API key'}), 403

        return f(*args, **kwargs)

    return decorated_function


def validate_upload_data(data):
    """Validate incoming upload data."""
    required_fields = ['device_name', 'battery']

    for field in required_fields:
        if field not in data:
            return False, f"Missing required field: {field}"

    # Validate battery
    try:
        battery = int(data['battery'])
        if not (0 <= battery <= 100):
            return False, "Battery must be between 0-100"
    except (ValueError, TypeError):
        return False, "Battery must be an integer"

    # Validate device name
    if not isinstance(data['device_name'], str) or len(data['device_name'].strip()) == 0:
        return False, "Device name must be non-empty string"

    # Validate coordinates if provided
    if 'latitude' in data and data['latitude'] is not None:
        try:
            lat = float(data['latitude'])
            if not (-90 <= lat <= 90):
                return False, "Invalid latitude"
        except (ValueError, TypeError):
            return False, "Latitude must be a valid number"

    if 'longitude' in data and data['longitude'] is not None:
        try:
            lon = float(data['longitude'])
            if not (-180 <= lon <= 180):
                return False, "Invalid longitude"
        except (ValueError, TypeError):
            return False, "Longitude must be a valid number"

    return True, None


# ==================== REST API ENDPOINTS ====================

@app.route('/api/upload', methods=['POST'])
@require_api_key
def upload_data():
    """
    Upload device data from Android phone.
    Expected JSON:
    {
        "device_name": "My Phone",
        "battery": 85,
        "latitude": 40.7128,
        "longitude": -74.0060,
        "device_model": "Samsung Galaxy S21",
        "installed_apps": [
            {"package_name": "com.whatsapp", "app_name": "WhatsApp", "version": "2.24"}
        ],
        "notifications": [
            {"app_name": "WhatsApp", "title": "John", "message": "Hello"}
        ],
        "app_usage": [
            {"app_name": "Chrome", "duration": 3600}
        ]
    }
    """
    try:
        data = request.get_json()

        if not data:
            return jsonify({'error': 'No JSON data provided'}), 400

        # Validate data
        is_valid, error_msg = validate_upload_data(data)
        if not is_valid:
            return jsonify({'error': error_msg}), 400

        # Get or create device
        device_name = data.get('device_name')
        device_model = data.get('device_model')
        device_id = get_or_create_device(device_name, device_model)

        # Update device status
        battery = int(data.get('battery'))
        latitude = data.get('latitude')
        longitude = data.get('longitude')
        update_device_status(device_id, battery, latitude, longitude)

        # Save installed apps if provided
        if 'installed_apps' in data and isinstance(data['installed_apps'], list):
            save_installed_apps(device_id, data['installed_apps'])

        # Save notifications if provided
        notifications_count = 0
        if 'notifications' in data and isinstance(data['notifications'], list):
            for notif in data['notifications']:
                if notif.get('app_name') and notif.get('message'):
                    save_notification(
                        device_id,
                        notif.get('app_name'),
                        notif.get('title', ''),
                        notif.get('message')
                    )
                    notifications_count += 1

        # Save app usage if provided
        usage_count = 0
        if 'app_usage' in data and isinstance(data['app_usage'], list):
            for usage in data['app_usage']:
                if usage.get('app_name'):
                    save_usage_log(
                        device_id,
                        usage.get('app_name'),
                        usage.get('duration', 0)
                    )
                    usage_count += 1

        # Emit real-time update via SocketIO
        device_status = get_device_status(device_id)
        socketio.emit('device_update', {
            'device': format_db_row_to_dict(device_status),
            'timestamp': datetime.now().isoformat()
        })

        return jsonify({
            'status': 'success',
            'message': 'Data received and stored',
            'device_id': device_id,
            'stored': {
                'notifications': notifications_count,
                'app_usage': usage_count
            },
            'timestamp': datetime.now().isoformat()
        }), 200

    except Exception as e:
        logger.error(f"Error in /api/upload: {str(e)}")
        return jsonify({'error': f'Server error: {str(e)}'}), 500


@app.route('/api/device', methods=['GET'])
def get_device():
    """Get latest device status."""
    try:
        device_id = request.args.get('device_id', type=int)

        if not device_id:
            # Get first/latest device
            devices = get_all_devices()
            if not devices:
                return jsonify({'status': 'no_data', 'device': None}), 200
            device_status = devices[0]
            device_id = device_status['id']
        else:
            device_status = get_device_status(device_id)

        if not device_status:
            return jsonify({'status': 'no_data', 'device': None}), 200

        return jsonify({
            'status': 'success',
            'device': format_db_row_to_dict(device_status)
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/apps', methods=['GET'])
def get_apps():
    """Get installed apps for a device."""
    try:
        device_id = request.args.get('device_id', type=int)

        if not device_id:
            devices = get_all_devices()
            if not devices:
                return jsonify({'status': 'no_data', 'apps': []}), 200
            device_id = devices[0]['id']

        apps = get_installed_apps(device_id)
        return jsonify({
            'status': 'success',
            'apps': format_db_rows_to_list(apps)
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/notifications', methods=['GET'])
def get_notif():
    """Get notification history."""
    try:
        device_id = request.args.get('device_id', type=int)
        limit = request.args.get('limit', 100, type=int)
        search = request.args.get('search', '')

        if not device_id:
            devices = get_all_devices()
            if not devices:
                return jsonify({'status': 'no_data', 'notifications': []}), 200
            device_id = devices[0]['id']

        if search:
            notifications = search_notifications(device_id, search, limit)
        else:
            notifications = get_notifications(device_id, limit)

        return jsonify({
            'status': 'success',
            'notifications': format_db_rows_to_list(notifications)
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/usage', methods=['GET'])
def get_usage():
    """Get app usage logs and statistics."""
    try:
        device_id = request.args.get('device_id', type=int)
        stats = request.args.get('stats', 'false').lower() == 'true'
        limit = request.args.get('limit', 100, type=int)

        if not device_id:
            devices = get_all_devices()
            if not devices:
                return jsonify({'status': 'no_data', 'usage': []}), 200
            device_id = devices[0]['id']

        if stats:
            usage_data = get_usage_statistics(device_id, limit)
        else:
            usage_data = get_usage_logs(device_id, limit)

        return jsonify({
            'status': 'success',
            'usage': format_db_rows_to_list(usage_data)
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/api/devices', methods=['GET'])
def list_devices():
    """Get all devices."""
    try:
        devices = get_all_devices()
        return jsonify({
            'status': 'success',
            'devices': format_db_rows_to_list(devices),
            'count': len(devices)
        }), 200

    except Exception as e:
        return jsonify({'error': str(e)}), 500


@app.route('/dashboard')
def dashboard():
    """Serve the web dashboard."""
    return render_template('dashboard.html')


@app.route('/')
def index():
    """Redirect to dashboard."""
    return render_template('dashboard.html')


@app.route('/health', methods=['GET'])
def health():
    """Health check endpoint."""
    return jsonify({
        'status': 'healthy',
        'timestamp': datetime.now().isoformat(),
        'connected_clients': len(connected_clients)
    }), 200


@app.errorhandler(404)
def not_found(error):
    return jsonify({'error': 'Endpoint not found'}), 404


@app.errorhandler(500)
def server_error(error):
    return jsonify({'error': 'Internal server error'}), 500


# ==================== SOCKETIO EVENTS ====================

@socketio.on('connect')
def handle_connect():
    """Handle client connection."""
    client_id = request.sid
    connected_clients[client_id] = {
        'connected_at': datetime.now().isoformat(),
        'ip': request.remote_addr
    }
    logger.info(f"Client connected: {client_id} from {request.remote_addr}")
    emit('connection_response', {
        'status': 'connected',
        'client_id': client_id,
        'timestamp': datetime.now().isoformat()
    })


@socketio.on('disconnect')
def handle_disconnect():
    """Handle client disconnection."""
    client_id = request.sid
    if client_id in connected_clients:
        del connected_clients[client_id]
    logger.info(f"Client disconnected: {client_id}")


@socketio.on('request_device_update')
def handle_request_update(data):
    """Handle request for device update."""
    device_id = data.get('device_id')
    try:
        device = get_device_status(device_id)
        if device:
            emit('device_updated', {
                'device': format_db_row_to_dict(device),
                'timestamp': datetime.now().isoformat()
            })
    except Exception as e:
        emit('error', {'message': str(e)})


@socketio.on('request_notifications')
def handle_request_notifications(data):
    """Handle request for notifications."""
    device_id = data.get('device_id')
    limit = data.get('limit', 50)
    try:
        notifications = get_notifications(device_id, limit)
        emit('notifications_updated', {
            'notifications': format_db_rows_to_list(notifications),
            'count': len(notifications),
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        emit('error', {'message': str(e)})


@socketio.on('request_usage')
def handle_request_usage(data):
    """Handle request for usage statistics."""
    device_id = data.get('device_id')
    limit = data.get('limit', 20)
    try:
        stats = get_usage_statistics(device_id, limit)
        emit('usage_updated', {
            'usage': format_db_rows_to_list(stats),
            'count': len(stats),
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        emit('error', {'message': str(e)})


@socketio.on('request_apps')
def handle_request_apps(data):
    """Handle request for installed apps."""
    device_id = data.get('device_id')
    try:
        apps = get_installed_apps(device_id)
        emit('apps_updated', {
            'apps': format_db_rows_to_list(apps),
            'count': len(apps),
            'timestamp': datetime.now().isoformat()
        })
    except Exception as e:
        emit('error', {'message': str(e)})


# ==================== MAIN ====================

if __name__ == '__main__':
    # Cloud deployment configuration
    host = "0.0.0.0"
    port = int(os.environ.get("PORT", 5000))
    debug = os.getenv('FLASK_DEBUG', 'False').lower() == 'true'

    print(f"\n{'='*70}")
    print("          Phone Monitoring System - Backend Server")
    print(f"{'='*70}")
    print(f"Host: {host}")
    print(f"Port: {port}")
    print(f"Debug Mode: {debug}")
    print(f"API Key: {API_KEY[:10]}***")
    print(f"Database: database.db")
    print(f"{'='*70}\n")

    # Use eventlet for better SocketIO performance in production
    try:
        import eventlet
        eventlet.monkey_patch()
        logger.info("Using eventlet for SocketIO (production optimized)")
    except ImportError:
        logger.warning("eventlet not available, using threading")

    # This flag is required in some PaaS (Render, Heroku) when Flask is run directly.
    # For production, prefer Gunicorn+eventlet to avoid Werkzeug limitation.
    allow_unsafe_werkzeug = os.getenv('ALLOW_UNSAFE_WERKZEUG', 'False').lower() in ('true', '1', 'yes')

    # If non-debug direct run and not using Gunicorn, allow Werkzeug.
    if not debug and not allow_unsafe_werkzeug and 'gunicorn' not in os.getenv('SERVER_SOFTWARE', '').lower():
        allow_unsafe_werkzeug = True

    logger.info(f"Starting server on {host}:{port} (debug={debug}, allow_unsafe_werkzeug={allow_unsafe_werkzeug})")
    socketio.run(app, host=host, port=port, debug=debug, allow_unsafe_werkzeug=True)
