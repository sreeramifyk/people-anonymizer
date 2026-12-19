# Deployment Guide

This guide covers deploying the People Anonymizer system in various environments.

## Table of Contents

1. [Local Development](#local-development)
2. [Docker Deployment](#docker-deployment)
3. [Production Deployment](#production-deployment)
4. [Cloud Deployment](#cloud-deployment)
5. [Performance Optimization](#performance-optimization)
6. [Troubleshooting](#troubleshooting)

## Local Development

### Prerequisites

- Python 3.10+
- pip
- Webcam or video input device
- 4GB+ RAM
- Modern CPU (Intel i5/AMD Ryzen 5 or better)

### Setup

```bash
# Clone repository
git clone <repo-url>
cd SR_Project

# Create virtual environment
python -m venv venv
source venv/bin/activate  # On Windows: venv\Scripts\activate

# Install dependencies
pip install -r requirements.txt
pip install -r src/backend/requirements_backend.txt

# Create necessary directories
mkdir -p models data logs

# Download models (after training)
# Place trained models in models/ directory
cp path/to/person_yolov8n.onnx models/
cp path/to/face_yolov8n.onnx models/

# Update configuration
cp src/backend/config.py src/backend/config.py.backup
# Edit config.py with your settings
```

### Run Backend

```bash
cd src/backend
python app.py

# Or with uvicorn
uvicorn app:app --host 0.0.0.0 --port 8000 --reload
```

### Run Frontend

```bash
cd src/frontend
python -m http.server 8080

# Or use any web server
# Navigate to http://localhost:8080/templates/index.html
```

---

## Docker Deployment

### Build Image

```bash
# From project root
docker build -f docker/Dockerfile -t people-anonymizer:latest .
```

### Run Container

```bash
# Basic run
docker run -d \
  --name people-anonymizer \
  -p 8000:8000 \
  -v $(pwd)/models:/app/models \
  -v $(pwd)/data:/app/data \
  -v $(pwd)/logs:/app/logs \
  people-anonymizer:latest
```

### Docker Compose

Create `docker-compose.yml`:

```yaml
version: '3.8'

services:
  backend:
    build:
      context: .
      dockerfile: docker/Dockerfile
    container_name: people-anonymizer
    ports:
      - "8000:8000"
    volumes:
      - ./models:/app/models
      - ./data:/app/data
      - ./logs:/app/logs
    environment:
      - OMP_NUM_THREADS=4
      - DEBUG=false
      - LOG_LEVEL=INFO
    restart: unless-stopped

  frontend:
    image: nginx:alpine
    container_name: anonymizer-frontend
    ports:
      - "8080:80"
    volumes:
      - ./src/frontend:/usr/share/nginx/html
    restart: unless-stopped
```

Run with:

```bash
docker-compose up -d
```

---

## Production Deployment

### 1. System Requirements

**Minimum:**
- CPU: 4 cores, 2.5+ GHz
- RAM: 8 GB
- Storage: 20 GB (+ space for logs/data)
- OS: Linux (Ubuntu 20.04+ recommended)

**Recommended:**
- CPU: 8 cores, 3.0+ GHz
- RAM: 16 GB
- Storage: SSD with 50 GB
- OS: Ubuntu 22.04 LTS

### 2. Security Hardening

```bash
# Update system
sudo apt update && sudo apt upgrade -y

# Install fail2ban
sudo apt install fail2ban -y

# Configure firewall
sudo ufw allow 22/tcp   # SSH
sudo ufw allow 8000/tcp # Backend
sudo ufw allow 8080/tcp # Frontend (or 443 for HTTPS)
sudo ufw enable

# Create non-root user
sudo useradd -m -s /bin/bash anonymizer
sudo usermod -aG docker anonymizer
```

### 3. Setup Systemd Service

Create `/etc/systemd/system/people-anonymizer.service`:

```ini
[Unit]
Description=People Anonymizer Backend
After=network.target

[Service]
Type=simple
User=anonymizer
WorkingDirectory=/opt/people-anonymizer/src/backend
Environment="PATH=/opt/people-anonymizer/venv/bin"
ExecStart=/opt/people-anonymizer/venv/bin/uvicorn app:app --host 0.0.0.0 --port 8000 --workers 1
Restart=always
RestartSec=10

[Install]
WantedBy=multi-user.target
```

Enable and start:

```bash
sudo systemctl daemon-reload
sudo systemctl enable people-anonymizer
sudo systemctl start people-anonymizer
sudo systemctl status people-anonymizer
```

### 4. Nginx Reverse Proxy

Install Nginx:

```bash
sudo apt install nginx -y
```

Create `/etc/nginx/sites-available/people-anonymizer`:

```nginx
upstream backend {
    server 127.0.0.1:8000;
}

server {
    listen 80;
    server_name your-domain.com;

    # Frontend
    location / {
        root /opt/people-anonymizer/src/frontend;
        index templates/index.html;
        try_files $uri $uri/ =404;
    }

    # Static files
    location /static/ {
        alias /opt/people-anonymizer/src/frontend/static/;
    }

    # Backend API
    location /api/ {
        proxy_pass http://backend/;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_set_header X-Real-IP $remote_addr;
        proxy_set_header X-Forwarded-For $proxy_add_x_forwarded_for;
        proxy_set_header X-Forwarded-Proto $scheme;
    }

    # WebSocket
    location /stream {
        proxy_pass http://backend/stream;
        proxy_http_version 1.1;
        proxy_set_header Upgrade $http_upgrade;
        proxy_set_header Connection "upgrade";
        proxy_set_header Host $host;
        proxy_read_timeout 86400;
    }
}
```

Enable site:

```bash
sudo ln -s /etc/nginx/sites-available/people-anonymizer /etc/nginx/sites-enabled/
sudo nginx -t
sudo systemctl restart nginx
```

### 5. SSL/TLS with Let's Encrypt

```bash
# Install certbot
sudo apt install certbot python3-certbot-nginx -y

# Obtain certificate
sudo certbot --nginx -d your-domain.com

# Auto-renewal
sudo systemctl enable certbot.timer
```

### 6. Monitoring & Logging

**Setup log rotation** (`/etc/logrotate.d/people-anonymizer`):

```
/opt/people-anonymizer/logs/*.log {
    daily
    rotate 14
    compress
    delaycompress
    missingok
    notifempty
    create 0640 anonymizer anonymizer
}
```

**Monitor with journalctl**:

```bash
# View logs
journalctl -u people-anonymizer -f

# View last 100 lines
journalctl -u people-anonymizer -n 100
```

---

## Cloud Deployment

### AWS EC2

1. **Launch Instance**
   - AMI: Ubuntu 22.04 LTS
   - Instance Type: t3.medium or larger
   - Security Group: Allow ports 22, 80, 443
   - Storage: 30 GB gp3

2. **Setup**
   ```bash
   ssh ubuntu@your-ec2-ip
   sudo apt update && sudo apt upgrade -y

   # Install Docker
   curl -fsSL https://get.docker.com -o get-docker.sh
   sudo sh get-docker.sh

   # Deploy application
   git clone <repo-url>
   cd SR_Project
   docker-compose up -d
   ```

3. **Elastic IP**: Assign static IP
4. **Route 53**: Configure DNS
5. **CloudWatch**: Monitor metrics

### Google Cloud Platform (GCP)

1. **Create VM**
   - Machine type: e2-standard-2
   - Boot disk: Ubuntu 22.04 LTS, 30 GB
   - Firewall: Allow HTTP/HTTPS

2. **Deploy with Docker**
   ```bash
   gcloud compute ssh your-instance
   # Follow Docker deployment steps
   ```

3. **Load Balancer**: Setup for HA
4. **Cloud Monitoring**: Enable metrics

### Azure

1. **Create Virtual Machine**
   - Size: Standard_B2s or larger
   - Image: Ubuntu 22.04 LTS
   - Networking: Allow ports 80, 443

2. **Deploy**
   ```bash
   ssh azureuser@your-vm-ip
   # Follow deployment steps
   ```

---

## Performance Optimization

### CPU Optimization

1. **Set CPU Affinity**
   ```bash
   # Pin to specific cores
   taskset -c 0-3 python app.py
   ```

2. **Optimize Threading**
   ```python
   # In config.py
   NUM_THREADS = 4  # Match CPU cores
   OMP_NUM_THREADS = 4
   ```

3. **Use Quantized Models**
   ```python
   PERSON_MODEL_QUANTIZED = True
   FACE_MODEL_QUANTIZED = True
   ```

### Memory Optimization

1. **Reduce Frame Queue**
   ```python
   MAX_FRAME_QUEUE_SIZE = 5  # Lower if memory constrained
   ```

2. **Skip Frames**
   ```python
   SKIP_FRAMES = 3  # Process every 3rd frame
   ```

3. **Lower Resolution**
   ```python
   INPUT_SIZE = (416, 416)  # Reduce from (640, 480)
   ```

### Network Optimization

1. **Enable Compression**
   ```python
   ENABLE_FRAME_COMPRESSION = True
   JPEG_QUALITY = 70  # Lower quality = smaller size
   ```

2. **WebSocket Throttling**
   ```javascript
   // In main.js
   const CONFIG = {
       targetFPS: 3,  // Reduce FPS
   };
   ```

---

## Troubleshooting

### Backend Won't Start

```bash
# Check logs
journalctl -u people-anonymizer -n 50

# Common issues:
# 1. Missing models
ls models/  # Should contain .onnx files

# 2. Port already in use
sudo lsof -i :8000
sudo kill -9 <PID>

# 3. Permission errors
sudo chown -R anonymizer:anonymizer /opt/people-anonymizer
```

### Low FPS

```bash
# Check CPU usage
htop

# Solutions:
# 1. Enable quantized models
# 2. Increase SKIP_FRAMES
# 3. Reduce INPUT_SIZE
# 4. Use faster hardware
```

### WebSocket Disconnect

```bash
# Check nginx config
sudo nginx -t

# Check WebSocket timeout
# In nginx config:
proxy_read_timeout 86400;

# Check firewall
sudo ufw status
```

### High Memory Usage

```bash
# Monitor memory
free -h

# Solutions:
# 1. Reduce MAX_FRAME_QUEUE_SIZE
# 2. Lower INPUT_SIZE
# 3. Cleanup old events
curl -X POST http://localhost:8000/maintenance/cleanup
```

---

## Backup & Recovery

### Backup Strategy

```bash
# Backup script
#!/bin/bash
BACKUP_DIR="/backup/$(date +%Y%m%d)"
mkdir -p $BACKUP_DIR

# Backup database
cp /opt/people-anonymizer/data/events.db $BACKUP_DIR/

# Backup configuration
cp /opt/people-anonymizer/src/backend/config.py $BACKUP_DIR/

# Backup logs (last 7 days)
cp /opt/people-anonymizer/logs/*.log $BACKUP_DIR/

# Compress
tar -czf $BACKUP_DIR.tar.gz $BACKUP_DIR
rm -rf $BACKUP_DIR
```

### Recovery

```bash
# Restore database
tar -xzf backup.tar.gz
cp backup/events.db /opt/people-anonymizer/data/

# Restore configuration
cp backup/config.py /opt/people-anonymizer/src/backend/

# Restart service
sudo systemctl restart people-anonymizer
```

---

## Maintenance

### Regular Tasks

**Daily:**
- Check system logs
- Monitor disk space
- Verify alerts working

**Weekly:**
- Review event logs
- Check for updates
- Test backup restore

**Monthly:**
- Security audit
- Performance review
- Update dependencies

---

**For additional help, see:**
- [README.md](../README.md)
- [Privacy Guidelines](privacy.md)
- GitHub Issues
