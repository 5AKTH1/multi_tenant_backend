# Use official Python base image
FROM python:3.11-slim

# set workdir
WORKDIR /usr/src/app

# Install system deps required for some Python packages
RUN apt-get update && apt-get install -y --no-install-recommends gcc build-essential libssl-dev && \
    rm -rf /var/lib/apt/lists/*

# Copy requirements (if you have requirements.txt)
COPY requirements.txt ./

# Install Python deps
RUN pip install --no-cache-dir -r requirements.txt

# Copy app code
COPY . .

# Expose port (optional)
EXPOSE 8000

# Default command — note: docker-compose overrides with uvicorn command; keep this as a fallback
CMD ["uvicorn", "app.main:app", "--host", "0.0.0.0", "--port", "8000"]
