"""
Modul Inline Keyboards untuk tombol interaktif Telegram.

Menyediakan tombol untuk konfirmasi nota OCR, format ekspor laporan, dan pengaturan bot.
"""

from aiogram.types import InlineKeyboardMarkup, InlineKeyboardButton
from aiogram.utils.keyboard import InlineKeyboardBuilder


def get_ocr_confirm_keyboard(total_amount: float, category: str) -> InlineKeyboardMarkup:
    """Membuat tombol konfirmasi setelah pemindaian nota OCR selesai."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(
            text="✅ Ya, Simpan Transaksi",
            callback_data=f"ocr_confirm:{int(total_amount)}:{category[:15]}"
        ),
        InlineKeyboardButton(
            text="❌ Batal",
            callback_data="ocr_cancel"
        )
    )
    return builder.as_markup()


def get_export_keyboard() -> InlineKeyboardMarkup:
    """Membuat tombol pilihan format ekspor laporan keuangan."""
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text="📊 Excel (.xlsx)", callback_data="export_fmt:xlsx"),
        InlineKeyboardButton(text="📑 CSV (.csv)", callback_data="export_fmt:csv")
    )
    builder.row(
        InlineKeyboardButton(text="📄 Laporan PDF (.pdf)", callback_data="export_fmt:pdf")
    )
    return builder.as_markup()


def get_settings_keyboard(reminder_enabled: bool) -> InlineKeyboardMarkup:
    """Membuat tombol pengaturan status pengingat harian."""
    status_text = "🟢 Pengingat Aktif (21:00)" if reminder_enabled else "🔴 Pengingat Nonaktif"
    action = "toggle_rem:off" if reminder_enabled else "toggle_rem:on"
    
    builder = InlineKeyboardBuilder()
    builder.row(
        InlineKeyboardButton(text=status_text, callback_data=action)
    )
    builder.row(
        InlineKeyboardButton(text="☁️ Backup Manual ke GDrive", callback_data="do_backup")
    )
    return builder.as_markup()
