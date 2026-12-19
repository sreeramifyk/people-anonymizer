# Demo Video Recording Instructions

This guide helps you create an effective demonstration video of the People Anonymizer system.

## Pre-Recording Checklist

- [ ] System is fully set up and running
- [ ] Models are trained and loaded
- [ ] Camera is working and positioned correctly
- [ ] Test all features beforehand
- [ ] Prepare speaking points
- [ ] Screen recording software installed (OBS, QuickTime, etc.)

## Recommended Demo Structure

### 1. Introduction (30 seconds)

**What to show:**
- Project title screen
- Brief overview: "Privacy-first people detection and zone intrusion alerts"
- Key features list

**Script example:**
> "This is the People Anonymizer and Zone Intrusion Alert System. It provides real-time person detection with automatic face anonymization, customizable monitoring zones, and email alerts—all running on CPU for privacy-first, on-device processing."

### 2. System Overview (1 minute)

**What to show:**
- Architecture diagram (from README)
- Highlight key components:
  - Frontend (web interface)
  - Backend (FastAPI + inference)
  - Detection models (YOLOv8n)
  - Privacy features

**Talking points:**
- "Built with lightweight YOLOv8n models for CPU inference"
- "Trained on COCO person dataset and WIDER FACE"
- "All processing happens locally—no cloud required"
- "Privacy-by-design with on-device anonymization"

### 3. Live Demo - Basic Features (2 minutes)

**What to show:**

1. **Starting the system**
   - Show backend terminal starting
   - Open frontend in browser
   - Click "Start Camera"

2. **Person detection**
   - Walk in front of camera
   - Point out detection boxes
   - Show person count updating in real-time

3. **Face anonymization**
   - Show different anonymization modes:
     - Blur (default)
     - Pixelate
     - Silhouette
   - Compare with "None" mode (debug)

4. **Performance metrics**
   - Point out FPS display
   - Show processing time
   - Mention typical CPU performance (3-5 FPS)

**Script example:**
> "Let me start the camera. As you can see, the system detects me as a person and automatically blurs my face. I can switch between blur, pixelate, and silhouette modes. On my laptop's CPU, we're getting about 4 FPS, which is perfect for monitoring applications."

### 4. Zone Creation & Alerts (2 minutes)

**What to show:**

1. **Drawing a zone**
   - Click "Add Zone"
   - Draw polygon on video (e.g., doorway or restricted area)
   - Double-click to finish
   - Name the zone (e.g., "Main Entrance")

2. **Zone intrusion detection**
   - Walk into the zone
   - Show zone highlighting
   - Trigger alert after min detection time
   - Show event log updating

3. **Alert configuration**
   - Show email settings
   - Explain schedule (e.g., 9-17 for business hours)
   - Mention cooldown period

**Script example:**
> "Now I'll create a monitoring zone. I'll draw around this entrance area. When someone enters this zone for more than 2 seconds, the system logs the event and can send an email alert. Here's the schedule configuration—you can set specific hours when alerts are active."

### 5. Privacy Features (1 minute)

**What to show:**

1. **Settings panel**
   - Show privacy settings
   - Highlight "STORE_FACE_IMAGES = False"
   - Show event log (only metadata, no faces)

2. **Database inspection**
   - Open SQLite database viewer
   - Show events table (coordinates only, no images)
   - Explain data retention (7 days default)

3. **Privacy documentation**
   - Show docs/privacy.md briefly
   - Highlight key points:
     - On-device processing
     - No face storage
     - GDPR/CCPA considerations

**Script example:**
> "Privacy is a core feature. As you can see in the settings, face images are never stored—only detection coordinates are logged. All images saved are fully anonymized. The database contains only metadata like timestamps and person counts. Data is automatically deleted after 7 days."

### 6. Technical Deep Dive (2 minutes)

**What to show:**

1. **Model training (optional)**
   - Show Colab notebook briefly
   - Mention COCO and WIDER FACE datasets
   - Show export process (ONNX, quantization)

2. **Code walkthrough**
   - Show key files:
     - `inference.py` (detection + anonymization)
     - `alerts.py` (zone checking)
     - `app.py` (API endpoints)
   - Highlight clean code structure

3. **Performance optimization**
   - Show config.py settings
   - Explain CPU optimization techniques:
     - Quantized models (INT8)
     - Frame skipping
     - ONNX Runtime
     - Multi-threading

**Script example:**
> "The system uses YOLOv8n models trained on COCO and WIDER FACE datasets. Models are exported to ONNX format with INT8 quantization for 2-3x CPU speedup. The inference engine supports frame skipping and multi-threading for optimal performance on laptops."

### 7. Use Cases (1 minute)

**What to show:**
- Text slides or visuals showing:
  1. Home security monitoring
  2. Workplace safety (restricted area alerts)
  3. Retail analytics (anonymized counting)
  4. Research applications

**Script example:**
> "This system is ideal for home security, workplace safety monitoring with zone-based alerts, privacy-preserving retail analytics, and computer vision research. It's designed for scenarios where privacy is paramount but monitoring is necessary."

### 8. Closing & Next Steps (30 seconds)

**What to show:**
- GitHub repository
- Documentation links
- How to get started (README)
- License (MIT)

**Script example:**
> "The complete source code, trained models, and documentation are available on GitHub under the MIT license. Check out the README for quick start instructions, the Colab notebook for training your own models, and the privacy guide for ethical deployment. Thank you for watching!"

## Recording Tips

### Technical Setup

1. **Resolution**: 1920x1080 (1080p) minimum
2. **Frame rate**: 30 FPS
3. **Audio**: Clear microphone, no background noise
4. **Lighting**: Good lighting for camera demo

### Screen Recording Settings

**OBS Studio (recommended):**
```
Settings > Output:
- Output Mode: Advanced
- Encoder: x264
- Rate Control: CBR
- Bitrate: 6000 Kbps

Settings > Video:
- Base Resolution: 1920x1080
- Output Resolution: 1920x1080
- FPS: 30
```

**macOS QuickTime:**
- File > New Screen Recording
- Options > Maximum Quality

### Best Practices

1. **Rehearse**: Run through demo 2-3 times first
2. **Pace**: Speak clearly and not too fast
3. **Cursor**: Use a cursor highlighter tool
4. **Zoom**: Zoom in on important details
5. **Transitions**: Use smooth transitions between sections
6. **Captions**: Add captions for accessibility
7. **Edit**: Cut out mistakes and dead time

### What to Avoid

- ❌ Long pauses or "umm"s
- ❌ Fast cursor movements
- ❌ Too much text on screen
- ❌ Reading directly from documentation
- ❌ Overly technical jargon
- ❌ Security credentials visible

## Post-Production

### Editing Checklist

- [ ] Trim dead space at beginning/end
- [ ] Add title cards for each section
- [ ] Add annotations/arrows to highlight features
- [ ] Add background music (subtle, royalty-free)
- [ ] Color correction if needed
- [ ] Add end card with links
- [ ] Export in high quality (H.264, 1080p)

### Recommended Tools

- **Free**: DaVinci Resolve, OpenShot, Kdenlive
- **Paid**: Adobe Premiere Pro, Final Cut Pro, Camtasia

### Video Specifications

- **Format**: MP4 (H.264)
- **Resolution**: 1920x1080
- **Frame Rate**: 30 FPS
- **Bitrate**: 5-8 Mbps
- **Audio**: AAC, 192 kbps

## Publishing

### YouTube

1. **Title**: "People Anonymizer + Zone Intrusion Alert System - Privacy-First Computer Vision"
2. **Description**: Include:
   - Project overview
   - GitHub link
   - Timestamps for each section
   - Keywords: computer vision, privacy, anonymization, zone detection
3. **Tags**: people-detection, privacy, computer-vision, yolo, python, opencv
4. **Thumbnail**: Eye-catching, shows anonymized person + zone
5. **Category**: Science & Technology

### README Embedding

Add to your README.md:

```markdown
## 🎥 Demo Video

[![Demo Video](thumbnail.jpg)](https://youtube.com/watch?v=YOUR_VIDEO_ID)

Watch the full demonstration showing:
- Real-time person detection and anonymization
- Zone intrusion alerts
- Privacy-first design
- CPU-optimized performance
```

## Sample Timeline

| Time | Section | Content |
|------|---------|---------|
| 0:00 | Intro | Title, overview |
| 0:30 | Architecture | System diagram |
| 1:30 | Live Demo | Detection + anonymization |
| 3:30 | Zones | Create zone + alert |
| 5:30 | Privacy | Privacy features |
| 6:30 | Technical | Code + optimization |
| 8:30 | Use Cases | Application scenarios |
| 9:30 | Closing | Links + next steps |

**Total: ~10 minutes**

---

## Example Script Template

Download the full script template: [demo_script_template.txt](demo_script_template.txt)

## Questions?

If you need help with demo recording, open an issue on GitHub or consult the documentation.

---

**Good luck with your demo! 🎬**
