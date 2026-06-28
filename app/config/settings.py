"""
Modul konfigurasi aplikasi menggunakan Pydantic Settings.

Modul ini bertanggung jawab untuk membaca variabel lingkungan dari file .env
dan memberikan validasi tipe data secara otomatis. Modul ini memudahkan pengelolaan
kredensial API agar tidak ditulis secara hardcode di dalam source code.
"""

from pathlib import Path
from typing import Optional
from pydantic_settings import BaseSettings, SettingsConfigDict


class Settings(BaseSettings):
    """
    Kelas pengaturan utama yang merepresentasikan environment variables.
    
    Attributes:
        BOT_TOKEN (str): Token bot Telegram dari @BotFather.
        AI_PROVIDER (str): Penyedia layanan AI ("gemini", "openai", "ollama").
        GEMINI_API_KEY (str): Kunci API Google Gemini.
        OPENAI_API_KEY (str): Kunci API OpenAI (opsional jika menggunakan Gemini).
        OLLAMA_BASE_URL (str): URL server Ollama lokal.
        AI_MODEL_NAME (str): Nama model AI yang digunakan (misal: "gemini-1.5-flash").
        DATABASE_URL (str): String koneksi database SQLAlchemy.
        GDRIVE_CREDENTIALS_PATH (str): Path ke file JSON service account Google.
        GDRIVE_SERVICE_ACCOUNT_JSON (Optional[str]): Konten JSON string kredensial untuk deployment cloud.
        GDRIVE_ROOT_FOLDER_ID (str): ID folder root di Google Drive untuk backup.
        LOG_LEVEL (str): Tingkat pencatatan log (INFO, DEBUG, ERROR).
        TIMEZONE (str): Zona waktu scheduler (default: Asia/Jakarta).
    """
    
    BOT_TOKEN: str = "dummy_token"
    
    AI_PROVIDER: str = "gemini"
    GEMINI_API_KEY: str = ""
    OPENAI_API_KEY: str = ""
    OLLAMA_BASE_URL: str = "http://localhost:11434"
    AI_MODEL_NAME: str = "gemini-1.5-flash"
    
    DATABASE_URL: str = "sqlite+aiosqlite:///./data/finance.db"
    
    GDRIVE_CREDENTIALS_PATH: str = "./service_account.json"
    GDRIVE_SERVICE_ACCOUNT_JSON: Optional[str] = None
    GDRIVE_ROOT_FOLDER_ID: str = ""
    
    LOG_LEVEL: str = "INFO"
    TIMEZONE: str = "Asia/Jakarta"

    # Konfigurasi Pydantic untuk membaca file .env dengan abaikan error jika variabel hilang
    model_config = SettingsConfigDict(
        env_file=".env",
        env_file_encoding="utf-8",
        extra="ignore"
    )

    @property
    def base_dir(self) -> Path:
        """Mendapatkan path ke direktori root proyek."""
        return Path(__file__).resolve().parent.parent.parent

    @property
    def data_dir(self) -> Path:
        """Mendapatkan path ke direktori data lokal."""
        dir_path = self.base_dir / "data"
        dir_path.mkdir(parents=True, exist_ok=True)
        return dir_path

    @property
    def uploads_dir(self) -> Path:
        """Mendapatkan path ke direktori unduhan nota sementara."""
        dir_path = self.data_dir / "uploads"
        dir_path.mkdir(parents=True, exist_ok=True)
        return dir_path

    @property
    def reports_dir(self) -> Path:
        """Mendapatkan path ke direktori export laporan."""
        dir_path = self.data_dir / "reports"
        dir_path.mkdir(parents=True, exist_ok=True)
        return dir_path

    @property
    def backups_dir(self) -> Path:
        """Mendapatkan path ke direktori cadangan database lokal."""
        dir_path = self.data_dir / "backups"
        dir_path.mkdir(parents=True, exist_ok=True)
        return dir_path


# Instansiasi objek settings global agar dapat diimpor oleh modul lain
settings = Settings()
