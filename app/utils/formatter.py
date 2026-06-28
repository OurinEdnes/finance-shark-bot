"""
Modul formatter untuk mempercantik tampilan teks dan angka.

Berisi fungsi pemformat mata uang Rupiah dan pembuat tabel pesan untuk Telegram.
"""

from datetime import datetime
from typing import List, Any


def format_rupiah(amount: float | int) -> str:
    """
    Mengubah angka nominal menjadi format string mata uang Rupiah baku.
    Contoh: 15000 -> "Rp 15.000"
    
    Args:
        amount (float | int): Nominal angka.
        
    Returns:
        str: String terformat Rupiah.
    """
    try:
        val = int(round(float(amount)))
        # Gunakan format pemisah ribuan dengan titik
        formatted = f"{val:,}".replace(",", ".")
        return f"Rp {formatted}"
    except (ValueError, TypeError):
        return "Rp 0"


def format_date(dt: datetime) -> str:
    """
    Mengubah objek datetime menjadi string tanggal yang mudah dibaca.
    Contoh: "28 Juni 2026, 14:30"
    
    Args:
        dt (datetime): Objek waktu.
        
    Returns:
        str: Waktu terformat.
    """
    if not dt:
        return "-"
    bulan = [
        "Januari", "Februari", "Maret", "April", "Mei", "Juni",
        "Juli", "Agustus", "September", "Oktober", "November", "Desember"
    ]
    try:
        month_name = bulan[dt.month - 1]
        return f"{dt.day} {month_name} {dt.year}, {dt.strftime('%H:%M')}"
    except Exception:
        return dt.strftime("%Y-%m-%d %H:%M")


def format_transaction_summary(income: float, expense: float) -> str:
    """
    Membuat kartu ringkasan keuangan dalam format Markdown Telegram.
    
    Args:
        income (float): Total pemasukan.
        expense (float): Total pengeluaran.
        
    Returns:
        str: Pesan ringkasan siap kirim.
    """
    balance = income - expense
    status_emoji = "📈" if balance >= 0 else "📉"
    
    return (
        f"📊 **RINGKASAN KEUANGAN** 📊\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"💵 **Pemasukan:** `{format_rupiah(income)}`\n"
        f"💸 **Pengeluaran:** `{format_rupiah(expense)}`\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"{status_emoji} **Saldo Akhir:** `{format_rupiah(balance)}`\n"
    )
