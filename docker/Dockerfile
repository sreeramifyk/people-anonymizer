# CPU-Optimized Dockerfile for People Anonymizer System
# Based on Ubuntu with CPU-only PyTorch and ONNX Runtime

FROM python:3.11-slim-bullseye

# Set working directory
WORKDIR /app

# Install system dependencies
RUN apt-get update && apt-get install -y \
    libgl1-mesa-glx \
    libglib2.0-0 \
    libsm6 \
    libxext6 \
    libxrender-dev \
    libgomp1 \
    wget \
    && rm -rf /var/lib/apt/lists/*

# Set environment variables for CPU optimization
ENV OMP_NUM_THREADS=4
ENV MKL_NUM_THREADS=4
ENV OPENBLAS_NUM_THREADS=4
ENV VECLIB_MAXIMUM_THREADS=4
ENV NUMEXPR_NUM_THREADS=4

# Set PyTorch to use CPU only
ENV TORCH_DEVICE=cpu

# Copy requirements files
COPY requirements.txt /app/
COPY src/backend/requirements_backend.txt /app/

# Install Python dependencies
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt && \
    pip install --no-cache-dir -r requirements_backend.txt

# Copy application code
COPY src/ /app/src/
COPY tools/ /app/tools/

# Create directories for models and data
RUN mkdir -p /app/models /app/data /app/logs

# Copy configuration files
COPY src/backend/config.py /app/config.py

# Expose FastAPI port
EXPOSE 8000

# Health check
HEALTHCHECK --interval=30s --timeout=10s --start-period=5s --retries=3 \
    CMD python -c "import requests; requests.get('http://localhost:8000/health')" || exit 1

# Set the entrypoint
WORKDIR /app/src/backend

# Run the FastAPI server with uvicorn
CMD ["uvicorn", "app:app", "--host", "0.0.0.0", "--port", "8000", "--workers", "1"]

#for database
#VOLUME /db/data
# Notes for CPU optimization:
# 1. Use --workers 1 to avoid memory overhead on laptops
# 2. Models should be quantized INT8 for 2-3x speedup
# 3. Set OMP_NUM_THREADS based on available CPU cores
# 4. Volume mount models directory: -v $(pwd)/models:/app/models
# 5. For production, consider using gunicorn with uvicorn workers

# Example run command:
# docker run -p 8000:8000 -v $(pwd)/models:/app/models \
#   -e OMP_NUM_THREADS=4 people-anonymizer
