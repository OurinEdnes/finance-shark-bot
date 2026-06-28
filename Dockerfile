# Gunakan image Python 3.11 slim untuk efisiensi ukuran kontainer
FROM python:3.11-slim

# Set working directory di dalam kontainer
WORKDIR /app

# Set environment variables untuk mencegah Python menulis file .pyc dan memonitor stdout secara real-time
ENV PYTHONDONTWRITEBYTECODE=1 \
    PYTHONUNBUFFERED=1 \
    TZ=Asia/Jakarta

# Install system dependencies yang dibutuhkan oleh OpenCV dan EasyOCR
RUN apt-get update && apt-get install -y --no-install-recommends \
    build-essential \
    libgl1 \
    libglib2.0-0 \
    tzdata \
    && ln -snf /usr/share/zoneinfo/$TZ /etc/localtime && echo $TZ > /etc/timezone \
    && rm -rf /var/lib/apt/lists/*

# Salin file requirements terlebih dahulu untuk memanfaatkan Docker cache
COPY requirements.txt .

# Install dependensi Python
RUN pip install --no-cache-dir --upgrade pip && \
    pip install --no-cache-dir -r requirements.txt

# Salin seluruh kode proyek ke dalam kontainer
COPY . .

# Buat folder direktori data lokal jika belum ada
RUN mkdir -p data/uploads data/reports data/backups

# Perintah utama untuk menjalankan aplikasi Telegram Bot
CMD ["python", "-m", "app.main"]
