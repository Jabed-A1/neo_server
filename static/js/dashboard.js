/**
 * Phone Monitoring Dashboard - Frontend Application
 * Real-time WebSocket communication with Flask backend
 * Uses Chart.js for analytics and Google Maps for location tracking
 */

// ==================== CONFIGURATION ====================

const CONFIG = {
    API_BASE: window.location.origin,
    SOCKET_OPTS: {
        reconnection: true,
        reconnectionDelay: 1000,
        reconnectionDelayMax: 5000,
        reconnectionAttempts: 5
    }
};

// ==================== GLOBAL STATE ====================

const STATE = {
    socket: null,
    deviceId: null,
    currentDevice: null,
    map: null,
    mapMarker: null,
    charts: {},
    autoUpdate: true
};

// ==================== INITIALIZATION ====================

document.addEventListener('DOMContentLoaded', function() {
    console.log('Dashboard initializing...');
    
    setupSocketIO();
    setupEventListeners();
    initializeMap();
    requestDeviceData();
    
    // Auto-update data every 5 seconds
    setInterval(requestDeviceData, 5000);
});

// ==================== SOCKETIO SETUP ====================

function setupSocketIO() {
    STATE.socket = io(CONFIG.API_BASE, CONFIG.SOCKET_OPTS);

    STATE.socket.on('connect', function() {
        console.log('✓ Connected to server');
        updateConnectionStatus(true);
        showToast('Connected to server', 'success');
        requestDeviceData();
    });

    STATE.socket.on('disconnect', function() {
        console.log('✗ Disconnected from server');
        updateConnectionStatus(false);
        showToast('Disconnected from server', 'error');
    });

    STATE.socket.on('device_update', function(data) {
        if (data && data.device) {
            STATE.currentDevice = data.device;
            STATE.deviceId = data.device.id;
            updateDeviceDisplay(data.device);
            updateLastSyncTime(data.timestamp);
        }
    });

    STATE.socket.on('devices_updated', function(data) {
        updateDeviceDisplay(data.device);
    });

    STATE.socket.on('notifications_updated', function(data) {
        updateNotificationsDisplay(data.notifications);
    });

    STATE.socket.on('usage_updated', function(data) {
        updateUsageDisplay(data.usage);
    });

    STATE.socket.on('apps_updated', function(data) {
        updateAppsDisplay(data.apps);
    });

    STATE.socket.on('connection_response', function(data) {
        console.log('Socket ID:', data.client_id);
    });

    STATE.socket.on('error', function(data) {
        console.error('Socket error:', data.message);
        showToast('Error: ' + data.message, 'error');
    });
}

// ==================== EVENT LISTENERS ====================

function setupEventListeners() {
    // Section navigation
    document.querySelectorAll('.nav-link').forEach(link => {
        link.addEventListener('click', function(e) {
            e.preventDefault();
            const section = this.dataset.section;
            navigateToSection(section);
        });
    });

    // Refresh button
    const refreshBtn = document.getElementById('refresh-btn');
    if (refreshBtn) {
        refreshBtn.addEventListener('click', requestDeviceData);
    }

    // App search
    const appsSearchInput = document.getElementById('apps-search-input');
    if (appsSearchInput) {
        appsSearchInput.addEventListener('input', filterApps);
    }

    // Notification search
    const notifSearchInput = document.getElementById('notif-search-input');
    if (notifSearchInput) {
        notifSearchInput.addEventListener('input', searchNotifications);
    }

    // Clear notifications
    const clearNotifBtn = document.getElementById('clear-notif-btn');
    if (clearNotifBtn) {
        clearNotifBtn.addEventListener('click', function() {
            document.getElementById('live-notifications').innerHTML = 
                '<p class="empty-state">Notifications cleared</p>';
        });
    }
}

// ==================== NAVIGATION ====================

function navigateToSection(sectionName) {
    // Hide all sections
    document.querySelectorAll('.section').forEach(section => {
        section.classList.remove('active');
    });

    // Show selected section
    const section = document.getElementById(sectionName);
    if (section) {
        section.classList.add('active');
    }

    // Update nav links
    document.querySelectorAll('.nav-link').forEach(link => {
        if (link.dataset.section === sectionName) {
            link.classList.add('active');
        } else {
            link.classList.remove('active');
        }
    });

    // Update page title
    const titles = {
        overview: 'Dashboard Overview',
        device: 'Device Status',
        location: 'Live Location',
        apps: 'Installed Applications',
        notifications: 'Live Notifications',
        usage: 'App Usage Analytics'
    };
    document.getElementById('page-title').textContent = titles[sectionName] || 'Dashboard';

    // Request relevant data
    if (STATE.deviceId) {
        if (sectionName === 'apps') {
            STATE.socket.emit('request_apps', { device_id: STATE.deviceId });
        } else if (sectionName === 'notifications') {
            STATE.socket.emit('request_notifications', { device_id: STATE.deviceId });
        } else if (sectionName === 'usage') {
            STATE.socket.emit('request_usage', { device_id: STATE.deviceId });
        }
    }
}

// ==================== DATA REQUEST ====================

async function requestDeviceData() {
    try {
        // Fetch device list first
        const devicesRes = await fetch('/api/devices');
        const devicesData = await devicesRes.json();

        if (devicesData.devices && devicesData.devices.length > 0) {
            const device = devicesData.devices[0];
            STATE.deviceId = device.id;
            STATE.currentDevice = device;

            updateDeviceDisplay(device);
            updateLastSyncTime(new Date().toISOString());

            // Request additional data
            requestDeviceApps();
            requestNotifications();
            requestUsageData();
        } else {
            showEmptyState();
        }
    } catch (error) {
        console.error('Error fetching device data:', error);
        showToast('Failed to load device data', 'error');
    }
}

async function requestDeviceApps() {
    if (!STATE.deviceId) return;

    try {
        const res = await fetch(`/api/apps?device_id=${STATE.deviceId}`);
        const data = await res.json();
        updateAppsDisplay(data.apps || []);
    } catch (error) {
        console.error('Error fetching apps:', error);
    }
}

async function requestNotifications() {
    if (!STATE.deviceId) return;

    try {
        const res = await fetch(`/api/notifications?device_id=${STATE.deviceId}&limit=100`);
        const data = await res.json();
        updateNotificationsDisplay(data.notifications || []);
    } catch (error) {
        console.error('Error fetching notifications:', error);
    }
}

async function requestUsageData() {
    if (!STATE.deviceId) return;

    try {
        const res = await fetch(`/api/usage?device_id=${STATE.deviceId}&stats=true&limit=20`);
        const data = await res.json();
        updateUsageDisplay(data.usage || []);
        renderUsageCharts(data.usage || []);
    } catch (error) {
        console.error('Error fetching usage data:', error);
    }
}

// ==================== DISPLAY UPDATES ====================

function updateDeviceDisplay(device) {
    if (!device) return;

    // Overview section
    document.getElementById('overview-battery').textContent = device.battery + '%';
    document.getElementById('overview-battery-status').textContent = getBatteryStatus(device.battery);
    document.getElementById('overview-device').textContent = device.device_name || 'Unknown';
    document.getElementById('overview-model').textContent = device.device_model || 'Unknown Model';
    document.getElementById('overview-update').textContent = formatTime(device.last_update);
    document.getElementById('overview-status').textContent = device.connection_status || 'Offline';

    // Device section
    document.getElementById('device-name-display').textContent = device.device_name || '--';
    document.getElementById('device-model-display').textContent = device.device_model || '--';
    document.getElementById('device-status-display').textContent = device.connection_status || '--';
    document.getElementById('device-update-display').textContent = formatDateTime(device.last_update);

    // Update battery display
    const batteryFill = document.getElementById('battery-indicator');
    const batteryText = document.getElementById('battery-text');
    
    if (batteryFill && batteryText) {
        batteryFill.style.width = device.battery + '%';
        batteryText.textContent = device.battery + '%';

        // Color coding
        batteryFill.classList.remove('critical', 'warning');
        if (device.battery < 20) {
            batteryFill.classList.add('critical');
            document.getElementById('battery-health').textContent = 'Critical - Charge immediately';
        } else if (device.battery < 50) {
            batteryFill.classList.add('warning');
            document.getElementById('battery-health').textContent = 'Warning - Battery low';
        } else {
            document.getElementById('battery-health').textContent = 'Excellent condition';
        }
    }

    // Update battery chart
    updateBatteryChart(device.battery);

    // Update location
    if (device.latitude && device.longitude) {
        updateLocationDisplay(device.latitude, device.longitude);
        updateMapLocation(device.latitude, device.longitude);
    }
}

function updateAppsDisplay(apps) {
    const appsList = document.getElementById('apps-list');
    const appCount = document.getElementById('app-count');

    if (!apps || apps.length === 0) {
        appsList.innerHTML = '<p class="empty-state">No apps installed yet...</p>';
        appCount.textContent = '0 apps';
        return;
    }

    document.getElementById('overview-apps').textContent = apps.length;
    appCount.textContent = apps.length + ' apps';

    const html = apps.map(app => `
        <div class="app-item" title="${app.package_name}">
            <div class="app-icon">📦</div>
            <div class="app-name">${escapeHtml(app.app_name)}</div>
            <div class="app-package">${escapeHtml(app.package_name).substring(0, 20)}...</div>
        </div>
    `).join('');

    appsList.innerHTML = html;
    window.allApps = apps; // Store for filtering
}

function updateNotificationsDisplay(notifications) {
    const container = document.getElementById('live-notifications');

    if (!notifications || notifications.length === 0) {
        container.innerHTML = '<p class="empty-state">No notifications yet...</p>';
        return;
    }

    const html = notifications.map(notif => `
        <div class="notification-item">
            <div class="notification-app">${escapeHtml(notif.app_name)}</div>
            ${notif.title ? `<div class="notification-title">${escapeHtml(notif.title)}</div>` : ''}
            <div class="notification-message">${escapeHtml(notif.message)}</div>
            <div class="notification-time">${formatTime(notif.timestamp)}</div>
        </div>
    `).join('');

    container.innerHTML = html;
}

function updateUsageDisplay(usage) {
    const container = document.getElementById('usage-logs-list');

    if (!usage || usage.length === 0) {
        container.innerHTML = '<p class="empty-state">No usage data yet...</p>';
        return;
    }

    const html = usage.map(log => `
        <div class="log-item">
            <div>
                <div class="log-app-name">${escapeHtml(log.app_name)}</div>
                <div class="log-time">${formatTime(log.timestamp)}</div>
            </div>
            <div class="log-duration">${log.usage_count || log.duration || 0} uses</div>
        </div>
    `).join('');

    container.innerHTML = html;
}

function updateLocationDisplay(latitude, longitude) {
    document.getElementById('location-latitude').textContent = latitude.toFixed(6);
    document.getElementById('location-longitude').textContent = longitude.toFixed(6);
    document.getElementById('location-coordinates').textContent = 
        `${latitude.toFixed(6)}, ${longitude.toFixed(6)}`;
}

function updateConnectionStatus(connected) {
    const indicator = document.getElementById('status-indicator');
    const text = document.getElementById('status-text');

    if (connected) {
        indicator.classList.remove('disconnected');
        indicator.classList.add('connected');
        text.textContent = 'Connected';
    } else {
        indicator.classList.remove('connected');
        indicator.classList.add('disconnected');
        text.textContent = 'Disconnected';
    }
}

function updateLastSyncTime(timestamp) {
    const time = new Date(timestamp).toLocaleTimeString();
    document.getElementById('last-sync-time').textContent = time;
}

function showEmptyState() {
    document.getElementById('overview-device').textContent = 'No Device Data';
    document.getElementById('overview-battery').textContent = '--%';
    document.getElementById('overview-apps').textContent = '0';
    document.getElementById('device-name-display').textContent = '--';
    document.getElementById('device-model-display').textContent = '--';
    document.getElementById('location-latitude').textContent = '--';
    document.getElementById('location-longitude').textContent = '--';
    document.getElementById('apps-list').innerHTML = '<p class="empty-state">Waiting for device data...</p>';
    document.getElementById('live-notifications').innerHTML = '<p class="empty-state">Waiting for device data...</p>';
    document.getElementById('usage-logs-list').innerHTML = '<p class="empty-state">Waiting for device data...</p>';
    showToast('No device data available. Please upload data from your phone.', 'info');
}

// ==================== SEARCH & FILTER ====================

function filterApps(e) {
    const searchTerm = e.target.value.toLowerCase();
    const appItems = document.querySelectorAll('.app-item');

    appItems.forEach(item => {
        const appName = item.querySelector('.app-name').textContent.toLowerCase();
        const appPackage = item.querySelector('.app-package').textContent.toLowerCase();

        if (appName.includes(searchTerm) || appPackage.includes(searchTerm)) {
            item.style.display = '';
        } else {
            item.style.display = 'none';
        }
    });
}

async function searchNotifications(e) {
    const searchTerm = e.target.value;

    if (searchTerm.length < 2) {
        requestNotifications();
        return;
    }

    if (!STATE.deviceId) return;

    try {
        const res = await fetch(
            `/api/notifications?device_id=${STATE.deviceId}&search=${encodeURIComponent(searchTerm)}`
        );
        const data = await res.json();
        updateNotificationsDisplay(data.notifications || []);
    } catch (error) {
        console.error('Error searching notifications:', error);
    }
}

// ==================== MAP FUNCTIONALITY ====================

function initializeMap() {
    const mapEl = document.getElementById('map');
    if (!mapEl) return;

    if (typeof google === 'undefined') {
        mapEl.innerHTML = '<p style="padding: 20px; text-align: center;">Google Maps not available</p>';
        return;
    }

    STATE.map = new google.maps.Map(mapEl, {
        zoom: 15,
        center: { lat: 40.7128, lng: -74.0060 }, // Default: NYC
        mapTypeControl: true,
        streetViewControl: false,
        fullscreenControl: true,
        zoomControl: true
    });
}

function updateMapLocation(latitude, longitude) {
    if (!STATE.map) {
        initializeMap();
    }

    const position = { lat: parseFloat(latitude), lng: parseFloat(longitude) };

    // Remove old marker
    if (STATE.mapMarker) {
        STATE.mapMarker.setMap(null);
    }

    // Add new marker
    STATE.mapMarker = new google.maps.Marker({
        position: position,
        map: STATE.map,
        title: 'Device Location',
        icon: {
            path: google.maps.SymbolPath.CIRCLE,
            scale: 10,
            fillColor: '#2563eb',
            fillOpacity: 1,
            strokeColor: '#ffffff',
            strokeWeight: 2
        }
    });

    // Center map
    STATE.map.setCenter(position);
}

// ==================== CHARTS ====================

function updateBatteryChart(battery) {
    const canvas = document.getElementById('battery-chart');
    if (!canvas) return;

    // Destroy existing chart
    if (STATE.charts.battery) {
        STATE.charts.battery.destroy();
    }

    const now = new Date();
    const labels = [];
    for (let i = 5; i >= 0; i--) {
        const time = new Date(now - i * 60000);
        labels.push(time.toLocaleTimeString([], { hour: '2-digit', minute: '2-digit' }));
    }

    STATE.charts.battery = new Chart(canvas, {
        type: 'line',
        data: {
            labels: labels,
            datasets: [{
                label: 'Battery %',
                data: [battery, battery, battery, battery, battery, battery],
                borderColor: '#2563eb',
                backgroundColor: 'rgba(37, 99, 235, 0.1)',
                tension: 0.4,
                fill: true,
                pointRadius: 4,
                pointBackgroundColor: '#2563eb'
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: {
                    beginAtZero: true,
                    max: 100,
                    min: 0
                }
            }
        }
    });
}

function renderUsageCharts(usageData) {
    renderUsageBarChart(usageData);
    renderUsagePieChart(usageData);
    renderTopAppsChart(usageData);
}

function renderUsageBarChart(usageData) {
    const canvas = document.getElementById('usage-chart');
    if (!canvas) return;

    if (STATE.charts.usage) {
        STATE.charts.usage.destroy();
    }

    const labels = usageData.slice(0, 10).map(u => u.app_name);
    const data = usageData.slice(0, 10).map(u => u['count'] || u['usage_count'] || u['total_duration'] || 0);

    STATE.charts.usage = new Chart(canvas, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Usage Count',
                data: data,
                backgroundColor: '#2563eb',
                borderColor: '#1e40af',
                borderWidth: 1
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            indexAxis: 'y',
            plugins: {
                legend: { display: false }
            }
        }
    });
}

function renderUsagePieChart(usageData) {
    const canvas = document.getElementById('distribution-chart');
    if (!canvas) return;

    if (STATE.charts.distribution) {
        STATE.charts.distribution.destroy();
    }

    const topApps = usageData.slice(0, 6);
    const labels = topApps.map(u => u.app_name);
    const data = topApps.map(u => u['count'] || u['usage_count'] || u['total_duration'] || 0);

    const colors = ['#2563eb', '#10b981', '#f59e0b', '#ef4444', '#8b5cf6', '#ec4899'];

    STATE.charts.distribution = new Chart(canvas, {
        type: 'doughnut',
        data: {
            labels: labels,
            datasets: [{
                data: data,
                backgroundColor: colors,
                borderColor: '#ffffff',
                borderWidth: 2
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: { position: 'bottom' }
            }
        }
    });
}

function renderTopAppsChart(usageData) {
    const canvas = document.getElementById('top-apps-chart');
    if (!canvas) return;

    if (STATE.charts.topApps) {
        STATE.charts.topApps.destroy();
    }

    const topApps = usageData.slice(0, 5);
    const labels = topApps.map(u => u.app_name);
    const data = topApps.map(u => u['count'] || u['usage_count'] || u['total_duration'] || 0);

    STATE.charts.topApps = new Chart(canvas, {
        type: 'bar',
        data: {
            labels: labels,
            datasets: [{
                label: 'Usage Count',
                data: data,
                backgroundColor: ['#2563eb', '#1e40af', '#1e3a8a', '#174ea6', '#0c4a6e'],
                borderRadius: 5
            }]
        },
        options: {
            responsive: true,
            maintainAspectRatio: true,
            plugins: {
                legend: { display: false }
            },
            scales: {
                y: { beginAtZero: true }
            }
        }
    });
}

// ==================== UTILITY FUNCTIONS ====================

function formatTime(timestamp) {
    if (!timestamp) return '--';

    try {
        const date = new Date(timestamp);
        const now = new Date();
        const diffInSeconds = Math.floor((now - date) / 1000);

        if (diffInSeconds < 60) return 'just now';
        if (diffInSeconds < 3600) {
            const minutes = Math.floor(diffInSeconds / 60);
            return `${minutes}m ago`;
        }
        if (diffInSeconds < 86400) {
            const hours = Math.floor(diffInSeconds / 3600);
            return `${hours}h ago`;
        }

        return date.toLocaleDateString();
    } catch {
        return '--';
    }
}

function formatDateTime(timestamp) {
    if (!timestamp) return '--';

    try {
        const date = new Date(timestamp);
        return date.toLocaleString();
    } catch {
        return '--';
    }
}

function getBatteryStatus(battery) {
    if (battery >= 80) return 'Excellent';
    if (battery >= 50) return 'Good';
    if (battery >= 20) return 'Low';
    return 'Critical';
}

function escapeHtml(text) {
    if (!text) return '';
    const map = {
        '&': '&amp;',
        '<': '&lt;',
        '>': '&gt;',
        '"': '&quot;',
        "'": '&#039;'
    };
    return text.replace(/[&<>"']/g, m => map[m]);
}

function showToast(message, type = 'info') {
    const container = document.getElementById('toast-container');
    const toast = document.createElement('div');
    toast.className = `toast ${type}`;
    toast.textContent = message;
    container.appendChild(toast);

    setTimeout(() => {
        toast.remove();
    }, 4000);
}
