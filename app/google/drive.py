"""
Modul integrasi Google Drive API.

Bertanggung jawab untuk mengautentikasi Service Account, membuat struktur
folder FinanceBot (Receipts, Reports, Backups, Database), dan mengunggah file.
"""

import os
import json
from pathlib import Path
from typing import Optional, Dict
from google.oauth2 import service_account
from googleapiclient.discovery import build
from googleapiclient.http import MediaFileUpload
from app.config.settings import settings

SCOPES = ['https://www.googleapis.com/auth/drive.file']

# Cache ID folder agar tidak perlu mencari ulang ke API setiap kali upload
_folder_cache: Dict[str, str] = {}


class GoogleDriveManager:
    """Manajer pengunggah file ke Google Drive."""
    
    def __init__(self):
        self.service = None
        self._authenticate()

    def _authenticate(self):
        """Melakukan autentikasi menggunakan file atau environment variable JSON service account."""
        try:
            creds = None
            cred_path = Path(settings.GDRIVE_CREDENTIALS_PATH)
            
            # 1. Coba dari environment variable GDRIVE_SERVICE_ACCOUNT_JSON (Utama untuk Cloud/Railway)
            if settings.GDRIVE_SERVICE_ACCOUNT_JSON and settings.GDRIVE_SERVICE_ACCOUNT_JSON.strip():
                info_dict = json.loads(settings.GDRIVE_SERVICE_ACCOUNT_JSON)
                creds = service_account.Credentials.from_service_account_info(info_dict, scopes=SCOPES)
                print("[GDrive] Berhasil memuat kredensial dari environment variable GDRIVE_SERVICE_ACCOUNT_JSON.")
            # 2. Coba dari file fisik service_account.json (Utama untuk lokal)
            elif cred_path.exists():
                creds = service_account.Credentials.from_service_account_file(str(cred_path), scopes=SCOPES)
                print(f"[GDrive] Berhasil memuat kredensial dari file {cred_path}.")
            else:
                print(f"[GDrive] Kredensial tidak ditemukan (file {cred_path} atau env GDRIVE_SERVICE_ACCOUNT_JSON kosong). Mode offline diaktifkan.")
                return

            self.service = build('drive', 'v3', credentials=creds, cache_discovery=False)
            print("[GDrive] Berhasil terhubung ke Google Drive API.")
        except Exception as e:
            print(f"[GDrive] Gagal autentikasi Google Drive: {e}")

    def _get_or_create_subfolder(self, folder_name: str, parent_id: Optional[str] = None) -> Optional[str]:
        """Mendapatkan atau membuat folder baru di Google Drive."""
        if not self.service:
            return None
            
        cache_key = f"{parent_id}_{folder_name}"
        if cache_key in _folder_cache:
            return _folder_cache[cache_key]

        query = f"name='{folder_name}' and mimeType='application/vnd.google-apps.folder' and trashed=false"
        if parent_id:
            query += f" and '{parent_id}' in parents"

        try:
            results = self.service.files().list(q=query, fields="files(id, name)").execute()
            files = results.get('files', [])
            
            if files:
                folder_id = files[0]['id']
            else:
                # Buat folder baru jika belum ada
                file_metadata = {
                    'name': folder_name,
                    'mimeType': 'application/vnd.google-apps.folder'
                }
                if parent_id:
                    file_metadata['parents'] = [parent_id]
                folder = self.service.files().create(body=file_metadata, fields='id').execute()
                folder_id = folder.get('id')
                
            _folder_cache[cache_key] = folder_id
            return folder_id
        except Exception as e:
            print(f"[GDrive] Gagal membuat subfolder {folder_name}: {e}")
            return None

    def get_target_folder_id(self, category_folder: str) -> Optional[str]:
        """
        Mendapatkan ID folder kategori (Receipts, Reports, Backups, Database)
        di dalam folder root FinanceBot.
        """
        root_id = settings.GDRIVE_ROOT_FOLDER_ID
        if not root_id:
            # Cari atau buat folder root 'FinanceBot'
            root_id = self._get_or_create_subfolder("FinanceBot")
            
        if not root_id:
            return None
            
        return self._get_or_create_subfolder(category_folder, parent_id=root_id)

    def upload_file(self, file_path: str | Path, subfolder_name: str) -> Optional[str]:
        """
        Mengunggah file dari lokal ke subfolder Google Drive (misal: "Receipts").
        
        Args:
            file_path (str | Path): Path file lokal yang akan diunggah.
            subfolder_name (str): Nama subfolder di GDrive ("Receipts", "Reports", "Backups").
            
        Returns:
            Optional[str]: Tautan webViewLink untuk melihat/mengunduh file atau None jika gagal.
        """
        if not self.service:
            print("[GDrive] Layanan GDrive tidak aktif. File hanya disimpan lokal.")
            return None

        path_obj = Path(file_path)
        if not path_obj.exists():
            print(f"[GDrive] File lokal {file_path} tidak ditemukan.")
            return None

        folder_id = self.get_target_folder_id(subfolder_name)
        file_metadata = {'name': path_obj.name}
        if folder_id:
            file_metadata['parents'] = [folder_id]

        try:
            media = MediaFileUpload(str(path_obj), resumable=True)
            uploaded_file = self.service.files().create(
                body=file_metadata,
                media_body=media,
                fields='id, webViewLink'
            ).execute()
            
            link = uploaded_file.get('webViewLink')
            print(f"[GDrive] File {path_obj.name} berhasil diunggah ke {subfolder_name}.")
            return link
        except Exception as e:
            print(f"[GDrive] Gagal mengunggah file {path_obj.name}: {e}")
            return None


# Instansiasi global
gdrive_manager = GoogleDriveManager()
