"""
Modul layanan pemrosesan foto nota belanja (Receipt OCR Service).

Mengorkestrasi langkah pemindaian OCR, ekstraksi AI, hingga pengunggahan nota ke Google Drive.
"""

import os
from pathlib import Path
from typing import Dict, Any
from app.ocr.easyocr_engine import scan_receipt_image
from app.ai.assistant import ai_engine
from app.google.drive import gdrive_manager
from app.utils.formatter import format_rupiah


async def process_receipt_image(file_path: str | Path) -> Dict[str, Any]:
    """
    Memproses file gambar nota yang baru saja diunduh oleh bot.
    
    Langkah:
    1. Ekstraksi teks OCR.
    2. Parsing LLM untuk mengambil nominal total dan daftar belanjaan.
    3. Unggah file gambar ke Google Drive folder 'Receipts'.
    
    Returns:
        Dict[str, Any]: Hasil parsing nota yang siap ditampilkan untuk konfirmasi user.
    """
    path_obj = Path(file_path)
    if not path_obj.exists():
        return {"error": "File foto nota tidak ditemukan di server lokal."}

    # 1. Pindai teks gambar menggunakan EasyOCR
    print(f"[Receipt Service] Memindai nota OCR pada {path_obj.name}...")
    ocr_text = scan_receipt_image(path_obj)
    
    # 2. Parsing dengan Gemini AI
    print("[Receipt Service] Mengekstrak data belanja menggunakan AI...")
    extracted_data = await ai_engine.parse_ocr_receipt(ocr_text)
    
    total_amount = float(extracted_data.get("total_amount", 0))
    category = extracted_data.get("category", "Belanja")
    items = extracted_data.get("items", [])
    summary_text = extracted_data.get("summary_text", "Belanja Nota OCR")

    # 3. Unggah gambar nota ke Google Drive
    print("[Receipt Service] Mengunggah nota ke Google Drive...")
    gdrive_link = gdrive_manager.upload_file(path_obj, "Receipts")
    
    # Format daftar belanja untuk ditampilkan di konfirmasi Telegram
    items_str_list = []
    for item in items[:5]:  # Tampilkan 5 barang teratas
        name = item.get("name", "Barang")
        price = item.get("price", 0)
        items_str_list.append(f"  • {name}: `{format_rupiah(price)}`")
    items_display = "\n".join(items_str_list) if items_str_list else "  • *(Detail barang tidak terdeteksi)*"

    reply_preview = (
        f"📸 **HASIL PEMINDAIAN NOTA (OCR)**\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🏷️ **Kategori Terdeteksi:** `{category}`\n"
        f"💰 **Total Belanja:** `{format_rupiah(total_amount)}`\n"
        f"📝 **Keterangan:** *{summary_text}*\n\n"
        f"🛒 **Daftar Barang:**\n{items_display}\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"☁️ **Link GDrive:** [Lihat Nota]({gdrive_link or '#'})"
    )

    return {
        "total_amount": total_amount,
        "category": category,
        "description": summary_text,
        "receipt_path": gdrive_link or str(path_obj),
        "reply_preview": reply_preview,
        "local_path": str(path_obj)
    }
