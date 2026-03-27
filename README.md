# 📱 Phone Monitoring System

Real-time phone monitoring system with Python Flask backend, WebSocket support, and modern web dashboard.

## ⚡ Quick Start

```bash
# 1. Create virtual environment
python3 -m venv venv
source venv/bin/activate

# 2. Install dependencies
pip install -r requirements.txt

# 3. Configure (copy example)
cp .env.example .env

# 4. Run server
python database.py  # Initialize database
python server.py    # Start server

# 5. Open browser
# http://localhost:5000
```

## ✨ Features

- **Real-time WebSocket Updates** - Instant data synchronization
- **Live Location Tracking** - GPS with Google Maps integration
- **Notification History** - Searchable notification logs
- **App Usage Analytics** - Charts and statistics
- **Responsive Dashboard** - Mobile-friendly UI
- **API Key Authentication** - Secure endpoints
- **Rate Limiting** - DDoS protection
- **SQLite Database** - Persistent storage

## 📊 Dashboard Sections

1. **System Overview** - Quick stats and charts
2. **Device Status** - Battery, device info, connection
3. **Live Location** - Map and coordinates
4. **Installed Apps** - Searchable app list
5. **Live Notifications** - Real-time notification stream
6. **App Usage Analytics** - Usage charts and stats

## 🔌 API Endpoints

| Method | Endpoint | Purpose |
|--------|----------|---------|
| POST | `/api/upload` | Upload device data |
| GET | `/api/device` | Get device status |
| GET | `/api/apps` | Get installed apps |
| GET | `/api/notifications` | Get notification history |
| GET | `/api/usage` | Get app usage logs |
| GET | `/api/devices` | List all devices |
| GET | `/health` | Health check |

**All endpoints require header:** `X-API-Key: your-secret-key`

### Example Request

```bash
curl -X POST http://localhost:5000/api/upload \
  -H "X-API-Key: your-secret-key" \
  -H "Content-Type: application/json" \
  -d '{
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
  }'
```

## 🗄️ Database Tables

- **devices** - Device information and status
- **notifications** - Notification history
- **installed_apps** - List of installed applications
- **usage_logs** - App usage statistics

## 🌐 Deployment

### Local Development
```bash
python server.py
```

### Production with Gunicorn
```bash
pip install gunicorn eventlet
gunicorn --config gunicorn.conf.py server:app
```

### Docker
```bash
docker build -t phone-monitor .
docker run -p 5000:5000 -e API_KEY=your-secret-key phone-monitor
```

### Cloud Deployment (Render/Heroku)

1. **Create Account**: Sign up at [render.com](https://render.com) or [heroku.com](https://heroku.com)

2. **Connect Repository**: Link your GitHub repository

3. **Configure Environment**:
   - **Build Command**: `pip install -r requirements.txt`
   - **Start Command**: `gunicorn --config gunicorn.conf.py server:app`
   - **Environment Variables**:
     ```
     API_KEY=your-secure-random-key-here
     FLASK_DEBUG=False
     GOOGLE_MAPS_API_KEY=your-maps-api-key-optional
     # optional local run or Render direct run
     ALLOW_UNSAFE_WERKZEUG=True
     ```

4. **Deploy**: Push to main branch or trigger deployment

**Note**: The app automatically uses the `PORT` environment variable set by the cloud platform.

### Cloud Deployment (AWS/GCP/Azure)
- Use managed Python services
- Set environment variables in cloud console
- Use managed databases if needed

## 🔐 Security

1. Change default API key in `.env`
2. Use HTTPS in production
3. Configure CORS for specific domains
4. Set backups for database
5. Monitor access logs

## 📋 Configuration

Edit `.env` file:

```env
FLASK_HOST=0.0.0.0
FLASK_PORT=5000
FLASK_DEBUG=False
API_KEY=your-secret-key-change-this
GOOGLE_MAPS_API_KEY=optional-api-key
```

## 🧪 Testing

### Automated API Tests
```bash
# Run the test script
python test_api.py
```

### Manual Testing

**Health check:**
```bash
curl http://localhost:5000/health
```

**Get devices:**
```bash
curl http://localhost:5000/api/devices
```

**Upload test data:**
```bash
curl -X POST http://localhost:5000/api/upload \
  -H "X-API-Key: your-secret-key-12345" \
  -H "Content-Type: application/json" \
  -d '{
    "device_name": "Test Phone",
    "battery": 85,
    "latitude": 40.7128,
    "longitude": -74.0060,
    "device_model": "Samsung Galaxy S21"
  }'
```

## 📚 Full Documentation

See [ADVANCED_README.md](ADVANCED_README.md) for comprehensive documentation including:
- Detailed API reference
- WebSocket events
- Database schema
- Advanced deployment
- Troubleshooting guide

## 🐛 Troubleshooting

**Port already in use:**
```bash
# Find process using port 5000
lsof -i :5000

# Kill the process
kill -9 <PID>

# Or use the helper script
./venv/bin/python -c "import os; os.system('pkill -f server.py')"
```

**Module not found:**
```bash
source venv/bin/activate
pip install -r requirements.txt
```

**Database issues:**
```bash
# Remove old database
rm database.db

# Reinitialize
python database.py
```

**Google Maps not showing:**
- Add API key to `.env`
- Enable Maps JavaScript API in Google Cloud Console

**SocketIO connection issues:**
- Check browser console for WebSocket errors
- Ensure eventlet is installed for production
- Verify CORS settings

**Cloud deployment issues:**
- Check environment variables are set correctly
- Verify PORT variable is used (not FLASK_PORT)
- Check logs for startup errors
- Ensure database file permissions allow writing

**Docker issues:**
```bash
# Build with no cache
docker build --no-cache -t phone-monitor .

# Run with environment variables
docker run -p 5000:5000 \
  -e API_KEY=your-key \
  -e GOOGLE_MAPS_API_KEY=your-maps-key \
  phone-monitor
```

## 📱 Android Integration

Send data from Android using OkHttp:

```kotlin
val client = OkHttpClient()
val request = Request.Builder()
    .url("http://your-server:5000/api/upload")
    .addHeader("X-API-Key", "your-secret-key")
    .post(RequestBody.create(json, mediaType))
    .build()

client.newCall(request).execute()
```

## 🎯 Project Structure

```
project/
│
├ server.py                 # Flask + SocketIO backend
├ database.py               # SQLite database operations
├ requirements.txt          # Python dependencies
├ runtime.txt              # Python version for cloud deployment
├ Procfile                 # Heroku/Render deployment
├ gunicorn.conf.py         # Gunicorn configuration
├ Dockerfile               # Docker containerization
├ .dockerignore            # Docker build optimization
├ .env.example             # Environment variables template
│
├ database.db               # SQLite database (auto-created)
│
├ templates/
│   dashboard.html          # Web dashboard interface
│
├ static/
│   css/
│   │   style.css           # Dashboard styling
│   js/
│     dashboard.js          # Frontend JavaScript logic
```

## 📈 Performance

- Indexes on frequently queried columns
- WebSocket for real-time updates
- Auto-refresh every 5 seconds (configurable)
- Rate limiting: 100 req/min per IP
- SQLite optimized for read-heavy workloads

## 🚀 Future Enhancements

- User authentication
- Multi-device user accounts
- Data export (CSV/JSON)
- Push notifications
- Geofencing alerts
- Advanced analytics

## 📄 License

Personal use only.

## 📞 Support

1. Check [ADVANCED_README.md](ADVANCED_README.md) for detailed docs
2. Review server logs
3. Check browser console for errors
4. Verify `.env` configuration

---

**Version**: 2.0.0 (Advanced Edition with SocketIO)
**Status**: ✅ Production Ready
**Last Updated**: March 27, 2026
