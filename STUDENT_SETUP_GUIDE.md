# Student Setup Guide - People Anonymizer System

This guide is designed for students with theoretical ML knowledge who want to run this project end-to-end. No prior deployment experience required!

## 📋 Table of Contents

1. [Prerequisites](#prerequisites)
2. [Understanding the System](#understanding-the-system)
3. [Quick Start (Recommended)](#quick-start-recommended)
4. [Detailed Setup Steps](#detailed-setup-steps)
5. [Troubleshooting](#troubleshooting)

---

## Prerequisites

### What You Need

**Hardware:**
- Computer with 8GB+ RAM
- Intel i5/AMD Ryzen 5 or better CPU
- 10GB free disk space
- Webcam (for testing)

**Software:**
- Operating System: Windows 10/11, macOS, or Linux
- Python 3.10 or newer ([Download](https://www.python.org/downloads/))
- Git ([Download](https://git-scm.com/downloads))
- Docker Desktop (optional but recommended) ([Download](https://www.docker.com/products/docker-desktop))
- A code editor (VS Code recommended) ([Download](https://code.visualstudio.com/))

### Installation Check

Open terminal/command prompt and verify:

```bash
# Check Python
python --version
# Should show: Python 3.10.x or newer

# Check pip
pip --version

# Check Git
git --version

# Check Docker (if using Docker method)
docker --version
docker-compose --version
```

---

## Understanding the System

### What Does This System Do?

This is a **Privacy-First Computer Vision System** that:

1. **Detects People** using YOLOv8 (You Only Look Once) neural network
2. **Detects Faces** using the same YOLOv8 model
3. **Anonymizes Faces** by blurring/pixelating before showing or storing
4. **Monitors Zones** (areas you draw on screen) for intrusions
5. **Sends Alerts** via email when someone enters a restricted zone
6. **Logs Events** in a database for review

### System Architecture

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│   Browser   │─WS──→│    FastAPI   │────→│  YOLOv8     │
│  (Frontend) │←─────│   (Backend)  │←────│  Inference  │
└─────────────┘      └──────────────┘      └─────────────┘
                            │                      │
                            ↓                      ↓
                     ┌──────────────┐      ┌─────────────┐
                     │   SQLite DB  │      │   Models    │
                     │ (Event Logs) │      │ (.pt files) │
                     └──────────────┘      └─────────────┘
```

**Components:**
- **Frontend**: Web interface (HTML/CSS/JavaScript)
- **Backend**: FastAPI server (Python)
- **Inference**: YOLOv8 model for detection
- **Database**: SQLite for storing events
- **Alerts**: Email notifications

---

## Quick Start (Recommended)

### Method 1: Docker (Easiest - Recommended for Beginners)

**Step 1: Download YOLOv8 Model**

```bash
# Create models directory
mkdir -p models

# Download YOLOv8 nano model (smallest, fastest)
# Visit: https://github.com/ultralytics/assets/releases
# Download: yolov8n.pt
# Save it to: models/yolov8n.pt

# OR use Python:
pip install ultralytics
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
# This downloads the model to ~/.ultralytics/
# Copy it to your models/ folder
```

**Step 2: Configure Environment**

```bash
# Copy environment template
cp .env.example .env

# Edit .env file with your settings (use Notepad/TextEdit)
# At minimum, set:
# - PERSON_MODEL_PATH=models/yolov8n.pt
# - FACE_MODEL_PATH=models/yolov8n.pt
```

**Step 3: Run with Docker**

```bash
# Build and start all services
docker-compose up --build

# Wait for "Application startup complete" message
# Then open: http://localhost:8080
```

That's it! The system is now running.

### Method 2: Manual Setup (For Learning)

See [Detailed Setup Steps](#detailed-setup-steps) below.

---

## Detailed Setup Steps

### Step 1: Clone/Download the Repository

```bash
# If using Git:
git clone <repository-url>
cd SR_Project

# OR: Download ZIP and extract it
```

### Step 2: Download YOLOv8 Models

**Why YOLOv8?**
- **Fast**: Can run on CPU at 3-5 FPS
- **Accurate**: State-of-the-art object detection
- **Pre-trained**: No training required for basic usage
- **Small**: Nano version is only ~6MB

**How to Download:**

**Option A: Automatic Download (Recommended)**

```bash
# Install Ultralytics
pip install ultralytics

# Run Python script to download
python << EOF
from ultralytics import YOLO
import shutil
from pathlib import Path

# Download YOLOv8n model
print("Downloading YOLOv8 nano model...")
model = YOLO('yolov8n.pt')

# Find downloaded model
source = Path.home() / '.ultralytics' / 'weights' / 'yolov8n.pt'

# Copy to models directory
Path('models').mkdir(exist_ok=True)
shutil.copy(source, 'models/yolov8n.pt')

print(f"✓ Model copied to: models/yolov8n.pt")
print(f"✓ Model size: {source.stat().st_size / 1024 / 1024:.1f} MB")
EOF
```

**Option B: Manual Download**

1. Visit: https://github.com/ultralytics/assets/releases
2. Download: `yolov8n.pt` (smallest version, ~6MB)
3. Save to: `SR_Project/models/yolov8n.pt`

**Verify Download:**

```bash
# Check file exists and size
ls -lh models/yolov8n.pt
# Should show ~6MB file
```

### Step 3: Set Up Python Environment

**Why Virtual Environment?**
- Isolates project dependencies
- Prevents conflicts with other projects
- Easy to clean up

**Create Virtual Environment:**

```bash
# Navigate to project directory
cd SR_Project

# Create virtual environment
python -m venv venv

# Activate it
# On Windows:
venv\Scripts\activate

# On macOS/Linux:
source venv/bin/activate

# Your prompt should now show (venv)
```

### Step 4: Install Dependencies

```bash
# Upgrade pip first
pip install --upgrade pip

# Install main dependencies
pip install -r requirements.txt

# Install backend dependencies
pip install -r src/backend/requirements_backend.txt

# Verify installation
python -c "import torch; import cv2; import fastapi; print('✓ All dependencies installed')"
```

**Installation Time:** ~5-10 minutes depending on internet speed

### Step 5: Configure Settings

```bash
# Copy environment template
cp .env.example .env

# Open .env in text editor
# Windows: notepad .env
# macOS: open -a TextEdit .env
# Linux: nano .env
```

**Essential Settings:**

```bash
# Models (update these paths)
PERSON_MODEL_PATH=models/yolov8n.pt
FACE_MODEL_PATH=models/yolov8n.pt

# Detection settings
DETECTION_CONFIDENCE=0.5
FACE_CONFIDENCE=0.6

# Privacy (keep these as-is for maximum privacy)
STORE_FACE_IMAGES=false
ANONYMIZE_BEFORE_STORAGE=true

# Alerts (optional - configure later)
ENABLE_ALERTS=true
ALERT_EMAIL=your-email@example.com
# Leave SMTP settings blank for now
```

**Save and close the file.**

### Step 6: Initialize Database

```bash
# Navigate to backend directory
cd src/backend

# Run database migration
python create_tables.py

# You should see:
# ✓ Created 4 tables:
#   - detection_events
#   - zone_intrusion_events
#   - alert_events
#   - system_metrics
# ✓ Database initialization complete!
```

**What This Does:**
- Creates SQLite database file at `data/events.db`
- Creates tables for storing detection events, zones, and alerts
- Sets up database schema

### Step 7: Start Backend Server

```bash
# Make sure you're in src/backend/
pwd  # Should show: .../SR_Project/src/backend

# Start server
python app.py

# OR use uvicorn for development:
uvicorn app:app --reload --host 0.0.0.0 --port 8000
```

**You should see:**

```
================================================
People Anonymizer v1.0.0
================================================

Loading models...
✓ Loaded person model: models/yolov8n.pt
✓ Loaded face model: models/yolov8n.pt
✓ Database initialized

✓ Server ready at http://0.0.0.0:8000
✓ API docs at http://0.0.0.0:8000/docs
```

**Keep this terminal open!**

### Step 8: Start Frontend

Open a **NEW terminal** (keep backend running):

```bash
# Navigate to frontend directory
cd SR_Project/src/frontend

# Start simple HTTP server
# Python 3:
python -m http.server 8080

# You should see:
# Serving HTTP on 0.0.0.0 port 8080 (http://0.0.0.0:8080/) ...
```

### Step 9: Access the Application

1. Open your web browser
2. Go to: **http://localhost:8080/templates/index.html**
3. You should see the People Anonymizer interface!

---

## Testing the System

### Test 1: Health Check

Open in browser: http://localhost:8000/health

You should see:

```json
{
  "status": "healthy",
  "timestamp": "2025-...",
  "version": "1.0.0"
}
```

### Test 2: API Documentation

Open in browser: http://localhost:8000/docs

You'll see interactive API documentation (Swagger UI).

### Test 3: Camera Access

1. Go to: http://localhost:8080/templates/index.html
2. Click "Start Camera" button
3. Allow camera access when prompted
4. You should see your webcam feed

### Test 4: Person Detection

1. With camera running, walk in front of it
2. Green boxes should appear around detected persons
3. Your face should be blurred automatically
4. Stats should update (FPS, person count, processing time)

### Test 5: Zone Drawing

1. Click "Add Zone" button
2. Click on video to draw polygon points (at least 3 points)
3. Double-click to finish drawing
4. Enter zone name (e.g., "Restricted Area")
5. Click "Save Zone"
6. Zone should appear highlighted on video

### Test 6: Zone Intrusion

1. Create a zone
2. Walk into the zone
3. After 2 seconds, event should be logged
4. Check "Recent Events" panel for notification

---

## Using the System

### Main Features

**1. Anonymization Modes**

Switch between modes in Settings panel:
- **Blur**: Gaussian blur over face (default)
- **Pixelate**: Pixelated face
- **Silhouette**: Black box over face
- **None**: No anonymization (debug only)

**2. Detection Settings**

Adjust in Settings panel:
- **Detection Confidence**: Higher = fewer false positives
- **Show Detection Boxes**: Toggle detection overlays
- **Show Zones**: Toggle zone highlights

**3. Zone Management**

Create monitoring zones:
1. Click "Add Zone"
2. Draw polygon on video
3. Set name and save
4. Zone monitors for intrusions automatically

**4. Alert Configuration**

Set up email alerts:
1. Enter email address
2. Set schedule (e.g., "9-17" for business hours)
3. Test alert button to verify

**5. Event Log**

View recent events:
- Person detection events
- Zone intrusion alerts
- System notifications

---

## Troubleshooting

### Problem: "ModuleNotFoundError"

**Solution:**

```bash
# Make sure virtual environment is activated
# You should see (venv) in prompt

# Reinstall dependencies
pip install -r requirements.txt
pip install -r src/backend/requirements_backend.txt
```

### Problem: "Model file not found"

**Solution:**

```bash
# Check model exists
ls -lh models/yolov8n.pt

# If missing, re-download:
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"

# Copy to models/
cp ~/.ultralytics/weights/yolov8n.pt models/
```

### Problem: Backend won't start - "Address already in use"

**Solution:**

```bash
# Find process using port 8000
# On macOS/Linux:
lsof -i :8000

# On Windows:
netstat -ano | findstr :8000

# Kill the process or change port in .env:
PORT=8001
```

### Problem: "Camera not found" or Permission Denied

**Solution:**

1. Check browser permissions (camera access)
2. Use HTTPS or localhost (required for WebRTC)
3. Try different browser (Chrome/Edge recommended)
4. Check if another app is using camera

### Problem: Low FPS (< 1 FPS)

**Solutions:**

1. **Use smaller input size:**
   ```python
   # In .env:
   INPUT_SIZE_WIDTH=416
   INPUT_SIZE_HEIGHT=416
   ```

2. **Skip more frames:**
   ```python
   # In .env:
   SKIP_FRAMES=3
   ```

3. **Use ONNX model (faster):**
   ```bash
   # Export to ONNX:
   python src/model/training_scripts/export.py \
     --model models/yolov8n.pt \
     --format onnx
   ```

### Problem: Database errors

**Solution:**

```bash
# Reinitialize database
rm data/events.db
python src/backend/create_tables.py
```

### Problem: Docker container won't start

**Solution:**

```bash
# Check logs
docker-compose logs backend

# Rebuild
docker-compose down
docker-compose up --build

# Check model mounted correctly
docker-compose exec backend ls -l /app/models
```

---

## Next Steps

### 1. Train Custom Model (Optional)

See: `src/model/train_colab_notebook.ipynb`

- Upload to Google Colab
- Train on your own dataset
- Export and use in this system

### 2. Deploy to Production

See: `docs/deployment.md`

- Deploy to cloud (AWS, GCP, Azure)
- Set up HTTPS with SSL certificate
- Configure email alerts
- Set up monitoring

### 3. Customize

- Modify anonymization algorithms
- Add new detection models
- Enhance UI/UX
- Integrate with other systems

### 4. Improve Privacy

See: `docs/privacy.md`

- Review privacy settings
- Understand GDPR/CCPA compliance
- Configure data retention
- Set up consent mechanisms

---

## Getting Help

### Resources

- **API Documentation**: http://localhost:8000/docs
- **Project README**: [README.md](README.md)
- **Privacy Guide**: [docs/privacy.md](docs/privacy.md)
- **Deployment Guide**: [docs/deployment.md](docs/deployment.md)

### Common Questions

**Q: Can I use this without a webcam?**
A: Yes! Use the `/predict` endpoint to upload images.

**Q: Do I need a GPU?**
A: No. This system is optimized for CPU inference.

**Q: Can I use my own trained model?**
A: Yes! Replace the model file and update the path in `.env`.

**Q: Is my data stored anywhere?**
A: Only anonymized data is stored locally. No cloud upload.

**Q: Can I deploy this to production?**
A: Yes! See deployment guide for instructions.

---

## Summary Checklist

Before considering setup complete, verify:

- [ ] Python 3.10+ installed
- [ ] Virtual environment created and activated
- [ ] All dependencies installed
- [ ] YOLOv8 model downloaded to `models/yolov8n.pt`
- [ ] `.env` file configured
- [ ] Database initialized
- [ ] Backend server starts without errors
- [ ] Frontend accessible at http://localhost:8080
- [ ] Camera access works
- [ ] Person detection works
- [ ] Face anonymization works
- [ ] Zone drawing works

---

**Congratulations! You've successfully set up the People Anonymizer system! 🎉**

For step-by-step execution instructions, see: [EXECUTION_GUIDE.md](EXECUTION_GUIDE.md)
