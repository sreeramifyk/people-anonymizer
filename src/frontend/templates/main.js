// People Anonymizer - Frontend JavaScript
// Handles WebRTC camera access, WebSocket communication, and UI interactions

// Configuration
const CONFIG = {
    wsUrl: 'ws://localhost:8000/stream',
    apiUrl: 'http://localhost:8000',
    targetFPS: 8,
    jpegQuality: 0.5,
};

// Global state
const state = {
    ws: null,
    stream: null,
    isStreaming: false,
    waitingForReply: false,
    zones: [],
    drawingZone: false,
    // Rectangle drag state
    dragStart: null,    // {x, y} where mousedown happened
    dragCurrent: null,  // {x, y} current mouse position while dragging
    isDragging: false,  // true while mouse is held down
    drawnRect: null,    // final {x1,y1,x2,y2} after mouseup
    stats: {
        fps: 0,
        personCount: 0,
        processingTime: 0,
    },
};

// DOM Elements
const elements = {
    video: document.getElementById('videoElement'),
    canvas: document.getElementById('canvas'),
    startBtn: document.getElementById('startBtn'),
    stopBtn: document.getElementById('stopBtn'),
    snapshotBtn: document.getElementById('snapshotBtn'),
    statusIndicator: document.getElementById('statusIndicator'),
    statusText: document.getElementById('statusText'),
    recordingIndicator: document.getElementById('recordingIndicator'),
    fpsDisplay: document.getElementById('fpsDisplay'),
    personCount: document.getElementById('personCount'),
    processingTime: document.getElementById('processingTime'),
    anonymizationMode: document.getElementById('anonymizationMode'),
    detectionConfidence: document.getElementById('detectionConfidence'),
    confidenceValue: document.getElementById('confidenceValue'),
    enableAlerts: document.getElementById('enableAlerts'),
    showDetections: document.getElementById('showDetections'),
    showZones: document.getElementById('showZones'),
    addZoneBtn: document.getElementById('addZoneBtn'),
    zoneList: document.getElementById('zoneList'),
    alertEmail: document.getElementById('alertEmail'),
    alertSchedule: document.getElementById('alertSchedule'),
    testAlertBtn: document.getElementById('testAlertBtn'),
    eventLog: document.getElementById('eventLog'),
    zoneModal: document.getElementById('zoneModal'),
    zoneName: document.getElementById('zoneName'),
    saveZoneBtn: document.getElementById('saveZoneBtn'),
    cancelZoneBtn: document.getElementById('cancelZoneBtn'),
};

// Initialize canvas context
const ctx = elements.canvas.getContext('2d');

// ==================== Camera Management ====================

async function startCamera() {
    try {
        state.stream = await navigator.mediaDevices.getUserMedia({
            video: {
                width: { ideal: 640 },
                height: { ideal: 480 },
                facingMode: 'user',
            },
            audio: false,
        });

        elements.video.srcObject = state.stream;

        // Wait for video metadata
        await new Promise((resolve) => {
            elements.video.onloadedmetadata = resolve;
        });

        // Set canvas size to match video
        elements.canvas.width = elements.video.videoWidth;
        elements.canvas.height = elements.video.videoHeight;

        // Connect WebSocket
        connectWebSocket();

        // Update UI
        elements.startBtn.disabled = true;
        elements.stopBtn.disabled = false;
        elements.snapshotBtn.disabled = false;
        elements.recordingIndicator.classList.add('active');

        console.log('Camera started successfully');
    } catch (error) {
        console.error('Error starting camera:', error);
        alert('Failed to access camera. Please check permissions.');
    }
}

function stopCamera() {
    if (state.stream) {
        state.stream.getTracks().forEach(track => track.stop());
        state.stream = null;
    }

    if (state.ws) {
        state.ws.close();
        state.ws = null;
    }

    state.isStreaming = false;

    // Update UI
    elements.startBtn.disabled = false;
    elements.stopBtn.disabled = true;
    elements.snapshotBtn.disabled = true;
    elements.recordingIndicator.classList.remove('active');
    elements.statusText.textContent = 'Disconnected';
    elements.statusIndicator.querySelector('.status-dot').classList.remove('connected');

    console.log('Camera stopped');
}

function takeSnapshot() {
    const canvas = document.createElement('canvas');
    canvas.width = elements.video.videoWidth;
    canvas.height = elements.video.videoHeight;
    const ctx = canvas.getContext('2d');
    ctx.drawImage(elements.video, 0, 0);

    // Download snapshot
    canvas.toBlob((blob) => {
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `snapshot_${Date.now()}.jpg`;
        a.click();
        URL.revokeObjectURL(url);
    }, 'image/jpeg', CONFIG.jpegQuality);
}

// ==================== WebSocket Communication ====================

function connectWebSocket() {
    state.ws = new WebSocket(CONFIG.wsUrl);

    state.ws.onopen = () => {
        console.log('WebSocket connected');
        elements.statusText.textContent = 'Connected';
        elements.statusIndicator.querySelector('.status-dot').classList.add('connected');
        state.isStreaming = true;
        state.waitingForReply = false;
        startStreaming();
    };

    state.ws.onmessage = (event) => {
        state.waitingForReply = false;
        handleServerMessage(JSON.parse(event.data));
    };

    state.ws.onerror = (error) => {
        console.error('WebSocket error:', error);
        elements.statusText.textContent = 'Error';
    };

    state.ws.onclose = () => {
        console.log('WebSocket disconnected');
        elements.statusText.textContent = 'Disconnected';
        elements.statusIndicator.querySelector('.status-dot').classList.remove('connected');
        state.isStreaming = false;
    };
}

async function startStreaming() {
    const frameInterval = 1000 / CONFIG.targetFPS;
    let lastFrameTime = 0;

    async function sendFrame(timestamp) {
        if (!state.isStreaming || !state.ws || state.ws.readyState !== WebSocket.OPEN) {
            return;
        }

        // Throttle frame rate
        if (timestamp - lastFrameTime < frameInterval) {
            requestAnimationFrame(sendFrame);
            return;
        }

        // Backpressure — don't send if server hasn't replied yet
        if (state.waitingForReply) {
            requestAnimationFrame(sendFrame);
            return;
        }

        lastFrameTime = timestamp;

        // Capture frame from video
        const tempCanvas = document.createElement('canvas');
        tempCanvas.width = 416;
        tempCanvas.height = 416;
        const tempCtx = tempCanvas.getContext('2d');
        tempCtx.drawImage(elements.video, 0, 0, 416, 416);

        // Convert to base64 JPEG
        const frameData = tempCanvas.toDataURL('image/jpeg', CONFIG.jpegQuality);
        const base64Data = frameData.split(',')[1];

        // Send to server
        state.ws.send(JSON.stringify({
            frame: base64Data,
            timestamp: Date.now(),
        }));

        state.waitingForReply = true;

        requestAnimationFrame(sendFrame);
    }

    requestAnimationFrame(sendFrame);
}

function handleServerMessage(data) {
    // Update stats
    if (data.detections) {
        state.stats.fps = data.detections.fps || 0;
        state.stats.personCount = data.detections.persons?.length || 0;
        state.stats.processingTime = data.detections.detection_time_ms || 0;

        updateStatsDisplay();
    }

    // Display processed frame
    if (data.frame) {
        const img = new Image();
        img.onload = () => {
            ctx.clearRect(0, 0, elements.canvas.width, elements.canvas.height);
            ctx.drawImage(img, 0, 0, elements.canvas.width, elements.canvas.height);
            drawZonesOverlay();
        };
        img.src = 'data:image/jpeg;base64,' + data.frame;
    }

    // Handle zone events
    if (data.zone_events && data.zone_events.length > 0) {
        data.zone_events.forEach(event => {
            if (event.alert_sent) {
                addEventToLog(`Alert: ${event.num_persons} person(s) in zone "${event.zone_name}"`);
            }
        });
    }
}

// ==================== UI Updates ====================

function updateStatsDisplay() {
    elements.fpsDisplay.textContent = state.stats.fps.toFixed(1);
    elements.personCount.textContent = state.stats.personCount;
    elements.processingTime.textContent = Math.round(state.stats.processingTime) + 'ms';
}

function addEventToLog(message) {
    const eventItem = document.createElement('div');
    eventItem.className = 'event-item';

    const time = new Date().toLocaleTimeString();
    eventItem.innerHTML = `
        <div class="event-time">${time}</div>
        <div class="event-message event-alert">${message}</div>
    `;

    elements.eventLog.insertBefore(eventItem, elements.eventLog.firstChild);

    // Keep only last 50 events
    while (elements.eventLog.children.length > 50) {
        elements.eventLog.removeChild(elements.eventLog.lastChild);
    }
}

// ==================== Zone Management ====================
function drawZonesOverlay() {
    if (!elements.showZones.checked) return;

    ctx.strokeStyle = 'yellow';
    ctx.lineWidth = 2;

    state.zones.forEach(zone => {
        if (!zone.polygon || zone.polygon.length < 2) return;

        ctx.beginPath();
        ctx.moveTo(zone.polygon[0][0], zone.polygon[0][1]);

        for (let i = 1; i < zone.polygon.length; i++) {
            ctx.lineTo(zone.polygon[i][0], zone.polygon[i][1]);
        }

        ctx.closePath();
        ctx.stroke();
    });
}

function startDrawingZone() {
    state.drawingZone  = true;
    state.dragStart    = null;
    state.dragCurrent  = null;
    state.isDragging   = false;
    state.drawnRect    = null;
    elements.addZoneBtn.textContent = '⏹ Cancel Drawing';
    elements.addZoneBtn.classList.add('btn-danger');
    elements.canvas.classList.add('drawing');
    addEventToLog('Click and drag on video to draw a zone rectangle.');
}

function stopDrawingZone() {
    state.drawingZone  = false;
    state.dragStart    = null;
    state.dragCurrent  = null;
    state.isDragging   = false;
    state.drawnRect    = null;
    elements.addZoneBtn.textContent = '➕ Add Zone';
    elements.addZoneBtn.classList.remove('btn-danger');
    elements.canvas.classList.remove('drawing');
}

// Convert mouse event to canvas pixel coordinates
function getCanvasPos(e) {
    const rect = elements.canvas.getBoundingClientRect();
    return {
        x: Math.round((e.clientX - rect.left) * (elements.canvas.width  / rect.width)),
        y: Math.round((e.clientY - rect.top)  * (elements.canvas.height / rect.height)),
    };
}

// Draw the live rectangle preview while dragging
function drawRectPreview(start, current) {
    const x = Math.min(start.x, current.x);
    const y = Math.min(start.y, current.y);
    const w = Math.abs(current.x - start.x);
    const h = Math.abs(current.y - start.y);

    ctx.clearRect(0, 0, elements.canvas.width, elements.canvas.height);
    ctx.strokeStyle = 'rgba(255, 200, 0, 0.9)';
    ctx.lineWidth   = 2;
    ctx.setLineDash([6, 3]);
    ctx.strokeRect(x, y, w, h);
    ctx.fillStyle = 'rgba(255, 200, 0, 0.08)';
    ctx.fillRect(x, y, w, h);
    ctx.setLineDash([]);
}

async function saveZone() {
    const name = elements.zoneName.value.trim();

    if (!name) {
        alert('Please enter a zone name');
        return;
    }

    if (!state.drawnRect) {
        alert('Please draw a zone first');
        return;
    }

    const { x1, y1, x2, y2 } = state.drawnRect;

    // Rectangle as 4-point polygon (what the backend expects)
    const polygon = [[x1, y1], [x2, y1], [x2, y2], [x1, y2]];

    const zone = {
        id: `zone_${Date.now()}`,
        name: name,
        polygon: polygon,
        enabled: true,
        alert_cooldown: 300,
    };

    try {
        const response = await fetch(`${CONFIG.apiUrl}/zones`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(zone),
        });

        if (response.ok) {
            state.zones.push(zone);
            renderZones();
            elements.zoneModal.classList.remove('active');
            elements.zoneName.value = '';
            stopDrawingZone();
            addEventToLog(`Zone "${name}" created`);
        } else {
            alert('Failed to create zone');
        }
    } catch (error) {
        console.error('Error creating zone:', error);
        alert('Failed to create zone');
    }
}

async function deleteZone(zoneId) {
    if (!confirm('Delete this zone?')) {
        return;
    }

    try {
        const response = await fetch(`${CONFIG.apiUrl}/zones/${zoneId}`, {
            method: 'DELETE',
        });

        if (response.ok) {
            state.zones = state.zones.filter(z => z.id !== zoneId);
            renderZones();
            addEventToLog('Zone deleted');
        }
    } catch (error) {
        console.error('Error deleting zone:', error);
    }
}

function renderZones() {
    elements.zoneList.innerHTML = '';

    state.zones.forEach(zone => {
        const zoneItem = document.createElement('div');
        zoneItem.className = 'zone-item';
        zoneItem.innerHTML = `
            <span class="zone-item-name">${zone.name}</span>
            <div class="zone-item-actions">
                <button class="btn btn-danger btn-small" onclick="deleteZone('${zone.id}')">
                    Delete
                </button>
            </div>
        `;
        elements.zoneList.appendChild(zoneItem);
    });
}

async function loadZones() {
    try {
        const response = await fetch(`${CONFIG.apiUrl}/zones`);
        const data = await response.json();
        state.zones = data.zones || [];
        renderZones();
    } catch (error) {
        console.error('Error loading zones:', error);
    }
}

// ==================== Settings Management ====================

async function updateSettings() {
    const settings = {
        detection_confidence: parseFloat(elements.detectionConfidence.value),
        anonymization_mode: elements.anonymizationMode.value,
        enable_alerts: elements.enableAlerts.checked,
    };

    try {
        await fetch(`${CONFIG.apiUrl}/settings`, {
            method: 'POST',
            headers: { 'Content-Type': 'application/json' },
            body: JSON.stringify(settings),
        });
    } catch (error) {
        console.error('Error updating settings:', error);
    }
}

// ==================== Event Listeners ====================

// Camera controls
elements.startBtn.addEventListener('click', startCamera);
elements.stopBtn.addEventListener('click', stopCamera);
elements.snapshotBtn.addEventListener('click', takeSnapshot);

// Zone drawing
elements.addZoneBtn.addEventListener('click', () => {
    if (state.drawingZone) {
        stopDrawingZone();
    } else {
        startDrawingZone();
    }
});

// Zone drawing — rectangle drag
elements.canvas.addEventListener('mousedown', (e) => {
    if (!state.drawingZone) return;
    e.preventDefault();
    state.dragStart   = getCanvasPos(e);
    state.dragCurrent = getCanvasPos(e);
    state.isDragging  = true;
    state.drawnRect   = null;
});

elements.canvas.addEventListener('mousemove', (e) => {
    if (!state.drawingZone || !state.isDragging) return;
    e.preventDefault();
    state.dragCurrent = getCanvasPos(e);
    drawRectPreview(state.dragStart, state.dragCurrent);
});

elements.canvas.addEventListener('mouseup', (e) => {
    if (!state.drawingZone || !state.isDragging) return;
    e.preventDefault();
    state.isDragging = false;

    const end = getCanvasPos(e);
    const x1 = Math.min(state.dragStart.x, end.x);
    const y1 = Math.min(state.dragStart.y, end.y);
    const x2 = Math.max(state.dragStart.x, end.x);
    const y2 = Math.max(state.dragStart.y, end.y);

    // Reject tiny accidental clicks
    if (x2 - x1 < 10 || y2 - y1 < 10) {
        ctx.clearRect(0, 0, elements.canvas.width, elements.canvas.height);
        addEventToLog('Zone too small — drag a larger rectangle.');
        return;
    }

    // Store final rect and draw it solid
    state.drawnRect = { x1, y1, x2, y2 };
    ctx.clearRect(0, 0, elements.canvas.width, elements.canvas.height);
    ctx.strokeStyle = 'rgba(255, 200, 0, 1)';
    ctx.lineWidth   = 2;
    ctx.setLineDash([]);
    ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
    ctx.fillStyle = 'rgba(255, 200, 0, 0.1)';
    ctx.fillRect(x1, y1, x2 - x1, y2 - y1);

    // Open naming modal
    elements.zoneModal.classList.add('active');
    setTimeout(() => elements.zoneName.focus(), 50);
});

// Zone modal
elements.saveZoneBtn.addEventListener('click', saveZone);
elements.cancelZoneBtn.addEventListener('click', () => {
    elements.zoneModal.classList.remove('active');
    elements.zoneName.value = '';
    stopDrawingZone();
});

// Settings
elements.detectionConfidence.addEventListener('input', (e) => {
    elements.confidenceValue.textContent = parseFloat(e.target.value).toFixed(2);
});

elements.detectionConfidence.addEventListener('change', updateSettings);
elements.anonymizationMode.addEventListener('change', updateSettings);
elements.enableAlerts.addEventListener('change', updateSettings);

// Test alert
elements.testAlertBtn.addEventListener('click', async () => {
    try {
        const res = await fetch(`${CONFIG.apiUrl}/test-alert`, {
            method: "POST"
        });

        const data = await res.json();

        if (data.status === "success") {
            addEventToLog("Test email alert sent successfully");
            alert("Email sent. Check inbox.");
        } else {
            alert("Email failed: " + data.message);
        }
    } catch (error) {
        console.error(error);
        alert("Error sending email");
    }
});

// ==================== Initialize ====================

window.addEventListener('load', () => {
    console.log('People Anonymizer initialized');
    loadZones();
});

// Cleanup on page unload
window.addEventListener('beforeunload', () => {
    stopCamera();
});