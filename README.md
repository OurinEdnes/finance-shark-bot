# 🦈 Finance Shark Bot

**Asisten Keuangan Pribadi Berbasis AI & Teman Mengobrol Pintar di Telegram**

Finance Shark Bot adalah aplikasi Telegram Bot cerdas yang dirancang untuk membantu Anda mengelola keuangan pribadi dengan ketajaman seekor hiu! Dilengkapi dengan pemrosesan bahasa alami (NLP), pemindai nota belanja (OCR), analisis grafis visual, serta pencadangan cloud otomatis ke Google Drive.

---

## ✨ Fitur Unggulan

1. **💬 Pencatatan Bahasa Alami (Natural Language)**
   Cukup ketik kalimat sehari-hari di obrolan bot, misalnya:
   - *"Beli kopi susu 18000"*
   - *"Bayar tagihan listrik rumah 350rb"*
   - *"Dapat gajian proyek freelance 4,5jt"*
   Bot akan otomatis mendeteksi apakah itu pemasukan atau pengeluaran, nominal angka, keterangan, dan mengategorikannya!

2. **📸 Pemindaian Nota Belanja Otomatis (OCR)**
   Kirimkan foto struk atau nota belanja fisik Anda. Teknologi *EasyOCR* dipadukan dengan AI akan membaca total belanja dan kategori barang secara otomatis.

3. **📊 Analisis Keuangan & Laporan Visual**
   - Dapatkan ringkasan saldo bulanan secara real-time.
   - Bangkitkan **Diagram Kue (Pie Chart)** pengeluaran bulanan visual langsung di obrolan Telegram.
   - Ekspor riwayat transaksi ke format **Excel (.xlsx)**, **CSV**, atau **PDF** profesional.

4. **🤖 Asisten AI & Teman Mengobrol 24/7**
   Konsultasikan kondisi keuangan Anda atau sekadar mengobrol santai kapan saja. AI memahami konteks riwayat saldo Anda dan siap memberi saran finansial yang bijak.

5. **🎯 Manajemen Anggaran & Pengingat Harian**
   - Setel batas anggaran bulanan per kategori agar tidak keborosan.
   - Notifikasi pengingat harian otomatis setiap pukul **21:00 WIB** untuk mencatat transaksi hari tersebut.

6. **☁️ Pencadangan Otomatis ke Google Drive**
   Seluruh data database Anda aman dicadangkan (backup) dalam format terkompresi `.zip` ke Google Drive setiap malam pukul **23:59 WIB**.

---

## 🛠️ Teknologi yang Digunakan

- **Bahasa & Framework**: Python 3.11+, aiogram 3.x (Async Telegram Bot)
- **Database ORM**: SQLAlchemy 2.0 Async (support SQLite & PostgreSQL) + Alembic Migration
- **Kecerdasan Buatan**: Google Gemini API (Mudah diganti ke OpenAI / Ollama melalui `BaseAIEngine`)
- **Optical Character Recognition**: EasyOCR + OpenCV
- **Pelaporan & Grafik**: Pandas, OpenPyXL, ReportLab, Matplotlib
- **Penjadwalan Tugas**: APScheduler Async (Zona waktu Asia/Jakarta)
- **Cloud Storage**: Google Drive API (Service Account)

---

## 🚀 Panduan Instalasi & Menjalankan Bot (Lokal)

### 1. Prasyarat Sistem
Pastikan komputer atau server Anda telah terinstal:
- **Python 3.11** atau lebih baru
- Git

### 2. Kloning & Persiapan Direktori
```bash
cd "C:\Project Folder\AI\finance-shark-bot"
```

### 3. Buat Virtual Environment
```bash
# Buat virtual environment
python -m venv venv

# Aktifkan virtual environment (Windows PowerShell)
.\venv\Scripts\Activate.ps1

# Instal seluruh dependensi
pip install -r requirements.txt
```

### 4. Konfigurasi Environment Variables (`.env`)
Salin file konfigurasi contoh dan sesuaikan dengan kredensial Anda:
```bash
copy .env.example .env
```
Buka file `.env` menggunakan teks editor dan isi parameter berikut:
- `BOT_TOKEN`: Dapatkan token bot Telegram dari [@BotFather](https://t.me/BotFather).
- `GEMINI_API_KEY`: Dapatkan kunci API gratis dari [Google AI Studio](https://aistudio.google.com/).
- `GDRIVE_FOLDER_ID`: (Opsional) ID Folder Google Drive tempat menyimpan cadangan.

### 5. Konfigurasi Google Drive API (Opsional untuk Backup)
1. Buat Service Account di [Google Cloud Console](https://console.cloud.google.com/).
2. Unduh file kunci JSON Service Account, ganti namanya menjadi `service_account.json`, dan letakkan di root folder proyek ini.
3. Bagikan (Share) folder Google Drive tujuan Anda ke alamat email Service Account tersebut dengan hak akses *Editor*.

### 6. Inisialisasi Database
Jalankan seeder untuk membuat tabel database dan mengisi data percontohan awal:
```bash
python -m app.database.seed
```

### 7. Jalankan Bot
```bash
python -m app.main
```
Bot kini aktif 24 jam dan siap menerima perintah di Telegram Anda! 🎉

---

## 🐳 Menjalankan dengan Docker (Production Ready)

Jika Anda ingin menjalankan bot di server cloud (VPS) menggunakan Docker:

```bash
# Bangun image Docker
docker build -t finance-shark-bot .

# Jalankan container di background
docker run -d --name finance_shark --env-file .env -v $(pwd)/data:/app/data finance-shark-bot
```

---

## 🧪 Menjalankan Pengujian Unit (Unit Testing)

Aplikasi ini dilengkapi dengan pengujian otomatis untuk memvalidasi pemformatan angka, logika penguraian teks, dan operasi database asinkron:

```bash
pytest tests/ -v
```

---

## 📖 Daftar Perintah Bot Telegram

| Perintah | Deskripsi |
| :--- | :--- |
| `/start` | Memulai interaksi dan menyambut pengguna |
| `/help` | Menampilkan panduan dan contoh penggunaan |
| `/summary` | Cek ringkasan saldo bulanan (Pemasukan, Pengeluaran, Net) |
| `/history` | Cek 10 daftar riwayat transaksi terakhir |
| `/income <nom> <ket>` | Catat pemasukan manual (Contoh: `/income 5000000 Gaji`) |
| `/expense <nom> <ket>` | Catat pengeluaran manual (Contoh: `/expense 45000 Makan`) |
| `/report` | Buat grafik pie chart pengeluaran bulanan visual |
| `/export` | Unduh laporan lengkap format Excel (.xlsx), CSV, atau PDF |
| `/budget <kat> <nom>` | Atur batas anggaran pengeluaran (Contoh: `/budget Belanja 1jt`) |
| `/reminder` | Aktifkan/nonaktifkan pengingat otomatis harian (21:00 WIB) |
| `/backup` | Jalankan proses cadangan database manual ke Google Drive |
| `/settings` | Tampilkan menu pengaturan dan tombol interaktif |
| `/chat` | Aktifkan mode konsultasi obrolan bebas dengan AI |

---

## 🏗️ Struktur Arsitektur Proyek (Clean Architecture)

```text
finance-shark-bot/
├── app/
│   ├── config/          # Pengaturan sistem dan validasi environment (.env)
│   ├── database/        # Lapisan asinkron SQLAlchemy, ORM Models, CRUD & Seeder
│   ├── ai/              # Abstraksi AI Engine, prompt persona, dan memori obrolan
│   ├── ocr/             # Pemindai gambar EasyOCR + OpenCV
│   ├── google/          # Integrasi Google Drive API & Service Account
│   ├── services/        # Logika bisnis utama (Finance, Report, Receipt, Backup)
│   ├── bot/             # Lapisan presentasi Telegram Bot
│   │   ├── middlewares/ # Middleware pendaftaran user otomatis & injeksi sesi DB
│   │   ├── keyboards/   # Tombol menu interaktif Inline Keyboard
│   │   ├── commands/    # Registrasi menu komando Telegram
│   │   └── handlers/    # Router penangan perintah, foto nota, dan pesan alami
│   ├── scheduler/       # Penjadwal latar belakang APScheduler (Reminder & Backup)
│   ├── utils/           # Fungsi bantu (Formatter Rupiah, Validator nominal, Timezone)
│   └── main.py          # Entry point utama penggerak bot
├── tests/               # Unit testing automated menggunakan pytest & pytest-asyncio
├── data/                # Tempat penyimpanan file database SQLite lokal
├── Dockerfile           # Konfigurasi container untuk deployment siap produksi
├── requirements.txt     # Daftar pustaka dependensi Python
└── README.md            # Dokumentasi panduan lengkap
```

---
*Dibuat dengan ❤️ untuk pengelolaan finansial yang lebih bijak dan tajam.* 🦈💰
