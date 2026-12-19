# CPU-Friendly People Anonymizer + Zone Intrusion Alert System

A privacy-first, CPU-optimized surveillance system that detects people, anonymizes their identities in real-time, and triggers zone-based intrusion alerts on a configurable schedule.

## 🎯 Project Overview

This system provides:
- **Real-time people detection** using lightweight models (YOLOv8n/YOLOv5n)
- **Face anonymization** with multiple modes (blur, pixelate, silhouette)
- **Zone intrusion detection** with customizable alert zones
- **Schedule-based alerts** via email notifications
- **CPU-optimized inference** for laptop deployment (3-5 FPS typical)
- **Privacy-by-design** with on-device processing and no face storage

## 🚀 Quick Start

### Development Setup

```bash
# Clone the repository
git clone <repo-url>
cd SR_Project

# Install dependencies
pip install -r requirements.txt
pip install -r src/backend/requirements_backend.txt

# Run the backend server
cd src/backend
python app.py

# Open frontend (in another terminal)
cd src/frontend
python -m http.server 8080
# Navigate to http://localhost:8080
```

### Docker Deployment

```bash
# Build CPU-optimized container
docker build -f docker/Dockerfile -t people-anonymizer .

# Run container
docker run -p 8000:8000 -v $(pwd)/models:/app/models people-anonymizer
```

## 📊 Datasets

This project uses publicly available datasets for training:

1. **COCO Dataset (Person Detection)**
   - Download: https://cocodataset.org/#download
   - We use the "person" class only
   - ~64k training images with person annotations

2. **WIDER FACE (Face Detection)**
   - Download: http://shuoyang1213.me/WIDERFACE/
   - 32k images with face bounding boxes
   - Used for fine-tuning face detector

## 🎓 Training on Google Colab

1. Open `src/model/train_colab_notebook.ipynb` in Google Colab
2. Enable GPU runtime (Runtime > Change runtime type > GPU)
3. Run all cells to:
   - Download COCO person subset
   - Fine-tune YOLOv8n on person detection
   - Train BlazeFace on WIDER FACE
   - Export to ONNX/TorchScript with quantization
4. Download exported models to `models/` directory

**Expected Training Time:**
- Person detector: ~2-3 hours on Colab T4 GPU
- Face detector: ~1-2 hours on Colab T4 GPU

## 💻 CPU Performance

**Expected Performance on Typical Laptop:**
- Intel i5/i7 (8th gen+): 3-5 FPS at 640x480
- AMD Ryzen 5/7: 4-6 FPS at 640x480
- M1/M2 Mac: 8-12 FPS at 640x480

**Optimization Tips:**
- Use quantized INT8 models (2-3x speedup)
- Reduce input resolution to 320x320
- Skip frames (process every 2nd or 3rd frame)
- Use ONNX Runtime with CPU optimizations

## 🏗️ Architecture

```
┌─────────────┐      ┌──────────────┐      ┌─────────────┐
│   Browser   │─WS──→│    FastAPI   │────→│  Inference  │
│  (WebRTC)   │←─────│    Server    │←────│   Engine    │
└─────────────┘      └──────────────┘      └─────────────┘
                            │                      │
                            ↓                      ↓
                     ┌──────────────┐      ┌─────────────┐
                     │   SQLite DB  │      │   Models    │
                     │ (Event Logs) │      │ (ONNX/PT)   │
                     └──────────────┘      └─────────────┘
                            │
                            ↓
                     ┌──────────────┐
                     │ Email Alerts │
                     │  (Schedule)  │
                     └──────────────┘
```

## 🔒 Privacy & Ethics

**This project prioritizes privacy:**

- ✅ All processing happens **on-device** by default
- ✅ **No face data is stored** (only detection coordinates logged)
- ✅ Anonymization is applied **before** any network transmission
- ✅ Users must **opt-in** to video monitoring
- ✅ Clear visual indicators when monitoring is active
- ✅ Configurable data retention (default: 7 days)

**Ethical Considerations:**

⚠️ **This system is designed for legitimate security use cases only:**
- Home security monitoring
- Workplace safety compliance
- Retail customer counting (anonymized)

❌ **Inappropriate Uses:**
- Covert surveillance without consent
- Tracking individuals across locations
- Facial recognition or identification
- Any use violating local privacy laws (GDPR, CCPA, etc.)

**See [docs/privacy.md](docs/privacy.md) for detailed privacy guidelines.**

## 📁 Project Structure

```
SR_Project/
├── README.md
├── LICENSE
├── requirements.txt
├── docker/
│   └── Dockerfile
├── .github/
│   └── workflows/
│       └── ci.yml
├── src/
│   ├── model/
│   │   ├── train_colab_notebook.ipynb
│   │   └── training_scripts/
│   │       ├── train.py
│   │       ├── dataset_prep.py
│   │       └── export.py
│   ├── backend/
│   │   ├── app.py
│   │   ├── inference.py
│   │   ├── alerts.py
│   │   ├── db.py
│   │   ├── config.py
│   │   └── requirements_backend.txt
│   ├── frontend/
│   │   ├── static/
│   │   │   ├── style.css
│   │   │   └── main.js
│   │   └── templates/
│   │       └── index.html
│   └── tests/
│       ├── test_inference.py
│       └── test_alerts.py
├── tools/
│   ├── sample_images/
│   │   └── download_samples.py
│   └── utils/
│       ├── visualization.py
│       └── image_utils.py
├── docs/
│   ├── privacy.md
│   └── deployment.md
└── extras/
    └── demo_video_instructions.md
```

## 🛠️ Configuration

Key configuration in `src/backend/config.py`:

```python
# Detection settings
DETECTION_CONFIDENCE = 0.5
FACE_CONFIDENCE = 0.6
INPUT_SIZE = (640, 480)

# Anonymization
ANONYMIZATION_MODE = "blur"  # blur, pixelate, silhouette

# Alerts
ALERT_EMAIL = "security@example.com"
ALERT_SCHEDULE = "0-24"  # 24/7 monitoring
ALERT_COOLDOWN = 300  # 5 minutes between alerts

# Performance
SKIP_FRAMES = 2  # Process every 2nd frame
USE_QUANTIZED_MODEL = True
```

## 🧪 Testing

```bash
# Run unit tests
pytest src/tests/

# Run with coverage
pytest --cov=src src/tests/

# Lint code
flake8 src/
black src/ --check
```

## 🐛 Troubleshooting

### Low FPS Performance

1. Enable quantized models in `config.py`
2. Reduce resolution: `INPUT_SIZE = (416, 416)`
3. Increase frame skip: `SKIP_FRAMES = 3`
4. Use ONNX Runtime: `pip install onnxruntime`

### Camera Not Working

1. Check browser permissions (Camera access)
2. Use HTTPS or localhost (required for WebRTC)
3. Try different browsers (Chrome/Edge recommended)

### Email Alerts Not Sending

1. Verify SMTP credentials in `config.py`
2. Enable "Less secure app access" for Gmail
3. Check firewall rules for SMTP ports (587/465)

### Model Loading Errors

1. Download models: Run Colab notebook or use `tools/download_models.sh`
2. Check model path in `config.py`
3. Verify ONNX Runtime installation: `python -c "import onnxruntime"`

## 📝 License

MIT License - see [LICENSE](LICENSE) for details.

## 🤝 Contributing

Contributions welcome! Please:
1. Fork the repository
2. Create a feature branch
3. Add tests for new functionality
4. Ensure all tests pass
5. Submit a pull request

## 📚 Additional Resources

- [Privacy Guidelines](docs/privacy.md)
- [Deployment Guide](docs/deployment.md)
- [Demo Video Instructions](extras/demo_video_instructions.md)

## ⚖️ Legal Disclaimer

Users are responsible for compliance with local surveillance and privacy laws. This software is provided "as is" without warranty. The authors assume no liability for misuse.

---

**Built with ❤️ for privacy-conscious security applications**
