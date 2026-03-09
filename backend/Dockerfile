FROM python:3.13-slim

# Set working directory
WORKDIR /app

# Install system dependencies needed by scipy/numpy
RUN apt-get update && apt-get install -y --no-install-recommends \
    gcc \
    && rm -rf /var/lib/apt/lists/*

# Copy and install Python dependencies first (layer cache)
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Copy application code
COPY api/ ./api/
COPY excel_engine/ ./excel_engine/

# Expose port (Railway/Render inject $PORT at runtime)
EXPOSE 8000

# Warm-up happens at startup via lifespan handler in main.py
CMD ["python", "-m", "uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
