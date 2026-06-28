"""
Modul layanan pencadangan database (Backup Service).

Mengelola pengarsipan (zip) file database lokal dan mengunggahnya
secara aman ke subfolder 'Backups' di Google Drive.
"""

import zipfile
from datetime import datetime
from pathlib import Path
from typing import Optional
from app.config.settings import settings
from app.google.drive import gdrive_manager
from app.utils.helper import cleanup_file


def backup_database_to_drive() -> Optional[str]:
    """
    Melakukan pencadangan file database lokal ke Google Drive.
    
    Returns:
        Optional[str]: Tautan webViewLink dari Google Drive atau None jika gagal.
    """
    # Ekstrak path file database lokal dari URL koneksi SQLAlchemy
    db_url = settings.DATABASE_URL
    if "sqlite" not in db_url:
        print("[Backup] Backup otomatis via file saat ini hanya mendukung SQLite lokal.")
        return None

    # Contoh db_url: sqlite+aiosqlite:///./data/finance.db
    db_file_path = db_url.split("///")[-1]
    path_obj = Path(db_file_path)

    if not path_obj.exists():
        print(f"[Backup] File database {path_obj} tidak ditemukan.")
        return None

    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
    zip_filename = f"backup_finance_{timestamp}.zip"
    zip_path = settings.backups_dir / zip_filename

    try:
        # Kompres file database ke ZIP
        with zipfile.ZipFile(zip_path, 'w', zipfile.ZIP_DEFLATED) as zf:
            zf.write(path_obj, arcname=path_obj.name)
        print(f"[Backup] Berhasil membuat arsip cadangan lokal: {zip_path}")

        # Unggah ke Google Drive subfolder 'Backups'
        gdrive_link = gdrive_manager.upload_file(zip_path, "Backups")
        
        # Bersihkan file zip sementara setelah berhasil diunggah
        if gdrive_link:
            cleanup_file(zip_path)
            
        return gdrive_link
    except Exception as e:
        print(f"[Backup] Gagal melakukan proses backup: {e}")
        return None
