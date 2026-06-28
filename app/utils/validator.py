"""
Modul validator untuk memeriksa keabsahan data input pengguna.

Berisi fungsi untuk membersihkan teks nominal uang dan memvalidasi format angka.
"""

import re
from typing import Optional


def parse_amount(text: str) -> Optional[float]:
    """
    Mengekstrak angka nominal dari teks string (misal: "Rp 15.000", "25k", "2,5jt").
    
    Args:
        text (str): Teks yang mengandung informasi nominal.
        
    Returns:
        Optional[float]: Angka nominal bersih atau None jika tidak valid.
    """
    if not text:
        return None
        
    clean_text = text.lower().strip()
    if clean_text.startswith('-') or ' -' in clean_text:
        return None

    # Hapus awalan rp atau idr
    clean_text = re.sub(r'^(rp|idr)\s*', '', clean_text)
    
    # Deteksi singkatan 'k' (ribu), 'jt' atau 'm' (juta)
    multiplier = 1.0
    if clean_text.endswith('k'):
        multiplier = 1_000.0
        clean_text = clean_text[:-1]
    elif clean_text.endswith('jt') or clean_text.endswith('juta'):
        multiplier = 1_000_000.0
        clean_text = re.sub(r'(jt|juta)$', '', clean_text)
    elif clean_text.endswith('m') or clean_text.endswith('miliar'):
        multiplier = 1_000_000_000.0
        clean_text = re.sub(r'(m|miliar)$', '', clean_text)
        
    # Ganti koma dengan titik untuk desimal, hapus titik sebagai pemisah ribuan
    # Jika ada titik dan koma, asumsikan titik adalah ribuan
    if '.' in clean_text and ',' in clean_text:
        clean_text = clean_text.replace('.', '').replace(',', '.')
    elif '.' in clean_text:
        # Jika titik di belakang (misal 15.000), anggap ribuan
        parts = clean_text.split('.')
        if len(parts[-1]) == 3 and len(parts) > 1:
            clean_text = clean_text.replace('.', '')
    elif ',' in clean_text:
        # Koma bisa berupa desimal atau ribuan
        parts = clean_text.split(',')
        if len(parts[-1]) == 3 and len(parts) > 1:
            clean_text = clean_text.replace(',', '')
        else:
            clean_text = clean_text.replace(',', '.')
            
    # Hapus karakter non-digit kecuali titik desimal
    clean_text = re.sub(r'[^0-9.]', '', clean_text)
    
    try:
        val = float(clean_text) * multiplier
        return val if val > 0 else None
    except ValueError:
        return None


def is_valid_category(category: str) -> bool:
    """
    Memeriksa apakah nama kategori memiliki panjang yang wajar.
    
    Args:
        category (str): Nama kategori.
        
    Returns:
        bool: True jika valid.
    """
    return bool(category and 2 <= len(category.strip()) <= 50)
