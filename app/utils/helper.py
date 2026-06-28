"""
Modul helper untuk fungsi-fungsi pembantu umum.

Berisi utilitas pengelolaan waktu zona Indonesia (WIB) dan pembersihan file sementara.
"""

import os
from datetime import datetime
import zoneinfo
from pathlib import Path
from app.config.settings import settings


def get_current_time() -> datetime:
    """
    Mendapatkan waktu saat ini sesuai dengan zona waktu yang dikonfigurasi (WIB).
    
    Returns:
        datetime: Waktu saat ini dengan informasi zona waktu.
    """
    try:
        tz = zoneinfo.ZoneInfo(settings.TIMEZONE)
    except Exception:
        # Fallback jika zona waktu tidak ditemukan
        tz = zoneinfo.ZoneInfo("UTC")
    return datetime.now(tz)


def cleanup_file(file_path: str | Path) -> bool:
    """
    Menghapus file dari sistem lokal (biasanya setelah diupload atau selesai diproses).
    
    Args:
        file_path (str | Path): Path menuju file yang akan dihapus.
        
    Returns:
        bool: True jika berhasil dihapus atau file tidak ada, False jika gagal.
    """
    try:
        path = Path(file_path)
        if path.exists() and path.is_file():
            path.unlink()
        return True
    except Exception as e:
        print(f"[Helper] Gagal menghapus file {file_path}: {e}")
        return False
