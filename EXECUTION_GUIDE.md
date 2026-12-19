# Execution Guide - Step-by-Step Instructions

This guide provides **exact commands** to run the People Anonymizer system from start to finish. Follow these steps in order.

## 🎯 Goal

By the end of this guide, you will have:
1. ✅ Downloaded YOLOv8 model
2. ✅ Set up the environment
3. ✅ Started backend server
4. ✅ Started frontend server
5. ✅ Tested the complete system

**Estimated Time:** 30-45 minutes

---

## Method 1: Docker (Recommended - Fastest)

### Prerequisites

- Docker Desktop installed and running
- 10GB free disk space

### Steps

**1. Download the YOLOv8 Model**

```bash
# Create models directory
mkdir -p models
cd models

# Download YOLOv8n model using Python
python3 << 'EOF'
from ultralytics import YOLO
import shutil
from pathlib import Path

# This will download yolov8n.pt
model = YOLO('yolov8n.pt')

# Find and copy the model
source = Path.home() / '.ultralytics' / 'weights' / 'yolov8n.pt'
if source.exists():
    shutil.copy(source, 'yolov8n.pt')
    print(f"✓ Model copied to: yolov8n.pt")
    print(f"✓ Size: {source.stat().st_size / 1024 / 1024:.1f} MB")
else:
    print("✗ Model not found. Check installation.")
EOF

# Verify
ls -lh yolov8n.pt

# Go back to project root
cd ..
```

**2. Configure Environment**

```bash
# Copy environment template
cp .env.example .env

# Edit the file (use your preferred editor)
# Update these lines:
#   PERSON_MODEL_PATH=models/yolov8n.pt
#   FACE_MODEL_PATH=models/yolov8n.pt

# Quick edit with sed (Linux/macOS):
sed -i '' 's|PERSON_MODEL_PATH=.*|PERSON_MODEL_PATH=models/yolov8n.pt|' .env
sed -i '' 's|FACE_MODEL_PATH=.*|FACE_MODEL_PATH=models/yolov8n.pt|' .env
```

**3. Build Docker Images**

```bash
# Build all services
docker-compose build

# This will take 5-10 minutes the first time
```

**4. Start All Services**

```bash
# Start in detached mode
docker-compose up -d

# OR start with logs visible:
docker-compose up

# Wait for "Application startup complete"
```

**5. Verify Services are Running**

```bash
# Check container status
docker-compose ps

# Should show:
# NAME                    STATUS
# anonymizer-backend      Up (healthy)
# anonymizer-frontend     Up

# Check logs
docker-compose logs backend
docker-compose logs frontend
```

**6. Access the Application**

Open in your browser:
- Frontend: http://localhost:8080
- Backend API: http://localhost:8000/docs
- Health Check: http://localhost:8000/health

**7. Test the System**

1. Click "Start Camera"
2. Allow camera access
3. Wave at camera - you should see detection boxes
4. Your face should be blurred
5. Try drawing a zone

**8. Stop Services**

```bash
# Stop all services
docker-compose down

# Stop and remove volumes (fresh start)
docker-compose down -v
```

---

## Method 2: Manual Setup (Detailed)

### Prerequisites

- Python 3.10+
- pip
- Virtual environment

### Part A: Initial Setup (One-Time)

**Step 1: Navigate to Project**

```bash
# Go to project directory
cd /path/to/SR_Project

# Verify you're in the right place
ls -l
# You should see: README.md, requirements.txt, src/, etc.
```

**Step 2: Download YOLOv8 Model**

```bash
# Install ultralytics (if not already installed)
pip install ultralytics

# Create models directory
mkdir -p models

# Download model
python3 << 'EOF'
from ultralytics import YOLO
import shutil
from pathlib import Path

print("Downloading YOLOv8 nano model...")
model = YOLO('yolov8n.pt')

source = Path.home() / '.ultralytics' / 'weights' / 'yolov8n.pt'
dest = Path('models/yolov8n.pt')

if source.exists():
    dest.parent.mkdir(exist_ok=True)
    shutil.copy(source, dest)
    print(f"✓ Model saved to: {dest}")
    print(f"✓ Size: {dest.stat().st_size / 1024 / 1024:.1f} MB")
else:
    print("✗ Error: Model not found")
    print(f"  Expected at: {source}")
EOF

# Verify download
ls -lh models/yolov8n.pt
# Should show ~6MB file
```

**Step 3: Create Virtual Environment**

```bash
# Create venv
python3 -m venv venv

# Activate venv
# On macOS/Linux:
source venv/bin/activate

# On Windows:
# venv\Scripts\activate

# Verify activation (prompt should show (venv))
which python
# Should show: /path/to/SR_Project/venv/bin/python
```

**Step 4: Install Dependencies**

```bash
# Upgrade pip
pip install --upgrade pip

# Install main requirements
pip install -r requirements.txt

# Install backend requirements
pip install -r src/backend/requirements_backend.txt

# Verify installation
python -c "import torch, cv2, fastapi, ultralytics; print('✓ All packages installed')"
```

**Step 5: Configure Environment**

```bash
# Copy template
cp .env.example .env

# Edit .env file
nano .env
# OR: code .env (VS Code)
# OR: open -a TextEdit .env (macOS)

# Update these lines:
# PERSON_MODEL_PATH=models/yolov8n.pt
# FACE_MODEL_PATH=models/yolov8n.pt

# Save and exit (Ctrl+X, Y, Enter for nano)
```

**Step 6: Initialize Database**

```bash
# Navigate to backend
cd src/backend

# Create database tables
python create_tables.py

# Expected output:
# ================================================
# People Anonymizer - Database Migration
# ================================================
#
# loading annotations into memory...
# Done (t=0.00s)
# ✓ Created 4 tables:
#   - detection_events
#   - zone_intrusion_events
#   - alert_events
#   - system_metrics
# ✓ Database initialization complete!

# Go back to project root
cd ../..
```

### Part B: Running the System (Every Time)

**Terminal 1: Start Backend**

```bash
# Activate venv (if not already activated)
source venv/bin/activate  # macOS/Linux
# OR: venv\Scripts\activate  # Windows

# Navigate to backend
cd src/backend

# Start server
python app.py

# Expected output:
# ================================================
# People Anonymizer + Zone Intrusion Alert System v1.0.0
# ================================================
#
# Loading models...
# ✓ Loaded person model: ../../models/yolov8n.pt
# ✓ Database initialized
#
# INFO:     Started server process [12345]
# INFO:     Waiting for application startup.
# INFO:     Application startup complete.
# INFO:     Uvicorn running on http://0.0.0.0:8000
#
# ✓ Server ready at http://0.0.0.0:8000
# ✓ API docs at http://0.0.0.0:8000/docs
```

**Keep this terminal open!**

**Terminal 2: Start Frontend**

Open a **NEW terminal window**:

```bash
# Navigate to project
cd /path/to/SR_Project

# Navigate to frontend
cd src/frontend

# Start HTTP server
python3 -m http.server 8080

# Expected output:
# Serving HTTP on 0.0.0.0 port 8080 (http://0.0.0.0:8080/) ...
```

**Keep this terminal open too!**

**Terminal 3: Test the System (Optional)**

Open a **THIRD terminal window**:

```bash
# Test health endpoint
curl http://localhost:8000/health

# Expected output:
# {"status":"healthy","timestamp":"2025-...","version":"1.0.0"}

# Test with browser
# Open: http://localhost:8000/docs
```

---

## Testing Checklist

Go through these tests to verify everything works:

### ✅ Test 1: Backend Health

```bash
curl http://localhost:8000/health
```

**Expected:** JSON response with `"status": "healthy"`

### ✅ Test 2: API Documentation

**Steps:**
1. Open: http://localhost:8000/docs
2. You should see Swagger UI with all endpoints listed

### ✅ Test 3: Frontend Loading

**Steps:**
1. Open: http://localhost:8080/templates/index.html
2. You should see the People Anonymizer interface
3. Check browser console (F12) for errors

### ✅ Test 4: Camera Access

**Steps:**
1. Click "Start Camera" button
2. Allow camera access when prompted
3. Video should appear in the preview

**Troubleshooting:**
- Use Chrome or Edge (best WebRTC support)
- Check camera permissions in browser settings
- Try http://localhost instead of http://127.0.0.1

### ✅ Test 5: Person Detection

**Steps:**
1. With camera running, move in front of camera
2. Green boxes should appear around you
3. Stats should update:
   - FPS: 2-5 (typical on CPU)
   - Persons: 1
   - Processing: 200-500ms

**Expected Behavior:**
- Detection boxes appear within 1-2 seconds
- Boxes track your movement
- Multiple people get multiple boxes

### ✅ Test 6: Face Anonymization

**Steps:**
1. Look at the camera directly
2. Your face should be blurred
3. Try different modes in Settings:
   - Blur (default)
   - Pixelate
   - Silhouette
   - None (debug - shows original)

**Verification:**
- Face area should be visibly altered
- Blur should be smooth
- Pixelate should show blocks
- Silhouette should be black box

### ✅ Test 7: Zone Drawing

**Steps:**
1. Click "Add Zone" button
2. Click on video to create polygon points:
   - Click point 1 (e.g., top-left)
   - Click point 2 (e.g., top-right)
   - Click point 3 (e.g., bottom-right)
   - Click point 4 (e.g., bottom-left)
3. Double-click to close polygon
4. Enter zone name: "Test Zone"
5. Click "Save Zone"

**Expected:**
- Zone appears highlighted on video
- Zone listed in "Zone Management" panel
- Yellow/cyan outline visible

### ✅ Test 8: Zone Intrusion

**Steps:**
1. Create a zone (as above)
2. Walk into the zone
3. Stay in zone for 2+ seconds
4. Check "Recent Events" panel

**Expected:**
- Event logged after 2 seconds
- Message shows: "Alert: 1 person(s) in zone 'Test Zone'"
- Event timestamp is current time

### ✅ Test 9: Settings Changes

**Steps:**
1. Change "Detection Confidence" slider
2. Toggle "Show Detection Boxes"
3. Toggle "Show Zones"
4. Change "Anonymization Mode"

**Expected:**
- Changes apply immediately
- Higher confidence = fewer detections
- Toggles show/hide respective elements

### ✅ Test 10: API Test with Image

```bash
# Download test image
curl https://images.cocodataset.org/val2017/000000039769.jpg -o test.jpg

# Send to API
curl -X POST "http://localhost:8000/predict" \
  -H "Content-Type: multipart/form-data" \
  -F "file=@test.jpg" \
  -F "anonymize=true" \
  | python -m json.tool

# Expected: JSON with detections and base64 image
```

---

## Performance Benchmarks

### Expected Performance on Common Hardware

| Hardware | FPS | Processing Time | Notes |
|----------|-----|-----------------|-------|
| Intel i5 (8th gen) | 3-4 | 250-330ms | Good for monitoring |
| Intel i7 (8th gen) | 4-5 | 200-250ms | Smooth operation |
| AMD Ryzen 5 | 4-6 | 165-250ms | Best value |
| M1 Mac | 8-12 | 80-125ms | Excellent |
| Raspberry Pi 4 | 0.5-1 | 1000-2000ms | Usable with frame skip |

### Optimization Tips

**If FPS < 2:**

1. **Reduce resolution:**
   ```python
   # In .env:
   INPUT_SIZE_WIDTH=416
   INPUT_SIZE_HEIGHT=416
   ```

2. **Skip frames:**
   ```python
   # In .env:
   SKIP_FRAMES=3  # Process every 3rd frame
   ```

3. **Use ONNX (faster):**
   ```bash
   # Export to ONNX
   python src/model/training_scripts/export.py \
     --model models/yolov8n.pt \
     --format onnx

   # Update .env:
   PERSON_MODEL_PATH=models/yolov8n.onnx
   PERSON_MODEL_FORMAT=onnx
   ```

---

## Common Issues and Solutions

### Issue: "Model not found"

```bash
# Check if model exists
ls -lh models/yolov8n.pt

# If missing, download again:
pip install ultralytics
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
cp ~/.ultralytics/weights/yolov8n.pt models/
```

### Issue: "Port already in use"

```bash
# Find process using port
lsof -i :8000  # macOS/Linux
netstat -ano | findstr :8000  # Windows

# Kill process or change port
# In .env: PORT=8001
```

### Issue: "Camera not accessible"

Solutions:
1. Use Chrome or Edge browser
2. Check camera permissions in browser settings
3. Close other apps using camera (Zoom, Skype, etc.)
4. Use localhost, not 127.0.0.1
5. Check HTTPS requirement (localhost is exempt)

### Issue: "ImportError: No module named ..."

```bash
# Ensure venv is activated
source venv/bin/activate

# Reinstall dependencies
pip install -r requirements.txt
pip install -r src/backend/requirements_backend.txt
```

### Issue: "Database locked"

```bash
# Stop all services
# Delete database
rm data/events.db

# Recreate
cd src/backend
python create_tables.py
```

---

## Stopping the System

### Method 1: Docker

```bash
# Stop all services
docker-compose down

# Stop and remove data
docker-compose down -v
```

### Method 2: Manual

1. **Stop Backend:** Press `Ctrl+C` in Terminal 1
2. **Stop Frontend:** Press `Ctrl+C` in Terminal 2
3. **Deactivate venv:** Type `deactivate` in any terminal

---

## Next Session Startup (Quick)

Once you've completed initial setup, starting the system is fast:

### Docker:

```bash
cd SR_Project
docker-compose up -d
# Open: http://localhost:8080
```

### Manual:

```bash
# Terminal 1: Backend
cd SR_Project
source venv/bin/activate
cd src/backend
python app.py

# Terminal 2: Frontend
cd SR_Project/src/frontend
python3 -m http.server 8080

# Open: http://localhost:8080/templates/index.html
```

---

## Summary

You've successfully:
- ✅ Downloaded YOLOv8 model
- ✅ Configured environment
- ✅ Started backend server
- ✅ Started frontend server
- ✅ Tested person detection
- ✅ Tested face anonymization
- ✅ Created monitoring zones
- ✅ Verified zone intrusion detection

**The system is now fully operational!**

For deployment to production, see: [docs/deployment.md](docs/deployment.md)

For understanding the code, see: [STUDENT_SETUP_GUIDE.md](STUDENT_SETUP_GUIDE.md)

---

## Quick Reference Commands

```bash
# Download model
python -c "from ultralytics import YOLO; YOLO('yolov8n.pt')"
cp ~/.ultralytics/weights/yolov8n.pt models/

# Start with Docker
docker-compose up -d

# Start manually
# Terminal 1: cd src/backend && python app.py
# Terminal 2: cd src/frontend && python3 -m http.server 8080

# Test
curl http://localhost:8000/health
# Open: http://localhost:8080/templates/index.html

# Stop Docker
docker-compose down

# Stop manual: Ctrl+C in both terminals
```

---

**Need help? See [STUDENT_SETUP_GUIDE.md](STUDENT_SETUP_GUIDE.md) for detailed explanations!**
