"""
Modul pemindai teks pada gambar nota (Optical Character Recognition) menggunakan EasyOCR.

Modul ini membaca gambar nota belanja fisik dan mengekstrak seluruh baris teksnya.
"""

from pathlib import Path
from typing import List
import easyocr

# Inisialisasi pembaca EasyOCR secara lazim (lazy load) agar hemat RAM saat start awal
_ocr_reader = None


def get_ocr_reader() -> easyocr.Reader:
    """Mendapatkan atau menginisialisasi instansiasi pembaca EasyOCR (Bahasa Indonesia & Inggris)."""
    global _ocr_reader
    if _ocr_reader is None:
        print("[OCR] Memuat model EasyOCR ke dalam memori...")
        # Mendukung bahasa Indonesia ('id') dan Inggris ('en')
        _ocr_reader = easyocr.Reader(['id', 'en'], gpu=False)
    return _ocr_reader


def scan_receipt_image(image_path: str | Path) -> str:
    """
    Memindai gambar nota fisik dan mengembalikan seluruh baris teks yang ditemukan.
    
    Args:
        image_path (str | Path): Path ke file gambar nota.
        
    Returns:
        str: Gabungan teks hasil ekstraksi OCR yang dipisahkan baris baru.
    """
    path_str = str(image_path)
    try:
        reader = get_ocr_reader()
        # readtext mengembalikan list of tuple (bounding_box, text, confidence)
        results = reader.readtext(path_str, detail=0)
        # Gabungkan semua baris teks
        extracted_text = "\n".join([line.strip() for line in results if line.strip()])
        return extracted_text
    except Exception as e:
        print(f"[OCR] Gagal memindai gambar {image_path}: {e}")
        return ""
