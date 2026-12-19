#!/bin/bash
# Git Repository Initialization Script
# This script initializes the git repository and creates the initial commit

set -e  # Exit on error

echo "=================================================="
echo "  Git Repository Initialization"
echo "=================================================="
echo ""

# Check if git is installed
if ! command -v git &> /dev/null; then
    echo "Error: git is not installed. Please install git first."
    exit 1
fi

# Check if already a git repository
if [ -d ".git" ]; then
    echo "Warning: This is already a git repository."
    read -p "Do you want to continue anyway? (y/n): " -n 1 -r
    echo
    if [[ ! $REPLY =~ ^[Yy]$ ]]; then
        echo "Aborted."
        exit 0
    fi
fi

# Initialize git repository
echo "1. Initializing git repository..."
git init

# Configure git (optional)
echo ""
echo "2. Git configuration (optional, press Enter to skip):"
read -p "   Enter your name: " git_name
read -p "   Enter your email: " git_email

if [ -n "$git_name" ]; then
    git config user.name "$git_name"
    echo "   ✓ Set user.name to: $git_name"
fi

if [ -n "$git_email" ]; then
    git config user.email "$git_email"
    echo "   ✓ Set user.email to: $git_email"
fi

# Add all files
echo ""
echo "3. Adding files to git..."
git add .

# Show status
echo ""
echo "4. Git status:"
git status --short

# Create initial commit
echo ""
echo "5. Creating initial commit..."
cat > /tmp/commit_msg.txt << 'EOF'
Initial commit: People Anonymizer + Zone Intrusion Alert System

Complete CPU-friendly surveillance system with:

Features:
- Real-time person detection (YOLOv8n on COCO)
- Face detection and anonymization (WIDER FACE)
- Zone intrusion detection with alerts
- Email notifications (SMTP)
- SQLite event logging
- Privacy-first design

Components:
- Backend: FastAPI + ONNX Runtime + SQLite
- Frontend: HTML/CSS/JS with WebRTC + WebSocket
- Training: Google Colab notebook + scripts
- Testing: pytest unit tests
- DevOps: Docker + GitHub Actions CI

Documentation:
- Complete README with quick start
- Privacy & ethics guidelines (GDPR/CCPA)
- Deployment guide (local, Docker, production)
- Demo video recording instructions

Privacy Features:
- On-device processing (no cloud)
- No face image storage
- Anonymization by default
- Configurable retention (7 days)
- Clear consent requirements

Performance:
- CPU-optimized inference (3-5 FPS typical)
- INT8 quantization support
- Multi-threading
- Frame skipping

License: MIT with ethical use notice

🤖 Generated with [Claude Code](https://claude.com/claude-code)

Co-Authored-By: Claude <noreply@anthropic.com>
EOF

git commit -F /tmp/commit_msg.txt
rm /tmp/commit_msg.txt

echo ""
echo "=================================================="
echo "  ✓ Git repository initialized successfully!"
echo "=================================================="
echo ""
echo "Repository summary:"
echo "  - Commit: $(git rev-parse --short HEAD)"
echo "  - Files: $(git ls-files | wc -l)"
echo "  - Size: $(du -sh .git | cut -f1)"
echo ""
echo "Next steps:"
echo "  1. Create GitHub repository"
echo "  2. Add remote: git remote add origin <repo-url>"
echo "  3. Push: git push -u origin main"
echo ""
echo "Or view the commit:"
echo "  git show"
echo ""
