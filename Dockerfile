# DPR Review Assistant: one container with the app and Tesseract OCR. The local LLM (Ollama) runs as its own
# service in docker-compose.yml; without it, requests fall back to the deterministic template.
FROM python:3.14-slim

RUN apt-get update
 && apt-get install -y --no-install-recommends tesseract-ocr tesseract-ocr-eng
 && rm -rf /var/lib/apt/lists/*

WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY app ./app
COPY frontend ./frontend
COPY scripts ./scripts
COPY run.py .

# Package files and run outputs are mounted, never baked into the image (the sample data is confidential).
ENV HOST=0.0.0.0 PORT=8000 DATA_MODE=real DATA_DIR=/app/data/package PACKAGES_DIR=/app/data RUNTIME_DIR=/app/runtime \
    PYTHONUNBUFFERED=1
VOLUME ["/app/data", "/app/runtime"]
EXPOSE 8000
CMD ["python", "run.py"]
