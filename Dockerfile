FROM python:3.12-slim

WORKDIR /app

# System deps for sentence-transformers/torch wheels
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    && rm -rf /var/lib/apt/lists/*

COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

COPY . .

# HF Spaces sets $PORT; default matches the Space's expected port (7860)
ENV PORT=7860
EXPOSE 7860

# Writable dir for a non-root user (HF Spaces runs containers as a non-root user by default)
RUN useradd -m -u 1000 appuser && chown -R appuser:appuser /app
USER appuser

CMD ["python", "-m", "api.server"]
