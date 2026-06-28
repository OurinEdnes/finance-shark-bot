"""
Modul registrasi daftar perintah (menu komando) Telegram Bot.

Memasang daftar perintah ke API Telegram agar muncul pada tombol menu di aplikasi pengguna.
"""

from aiogram import Bot
from aiogram.types import BotCommand


async def setup_bot_commands(bot: Bot) -> None:
    """
    Mendaftarkan daftar perintah bot menu di Telegram.
    
    Args:
        bot (Bot): Instansiasi objek bot aiogram.
    """
    commands = [
        BotCommand(command="start", description="🚀 Mulai menggunakan Finance Shark Bot"),
        BotCommand(command="help", description="📖 Panduan dan contoh penggunaan"),
        BotCommand(command="summary", description="📊 Ringkasan saldo bulanan saat ini"),
        BotCommand(command="history", description="📜 Lihat 10 transaksi terakhir"),
        BotCommand(command="income", description="💵 Catat pemasukan (/income nominal info)"),
        BotCommand(command="expense", description="💸 Catat pengeluaran (/expense nominal info)"),
        BotCommand(command="report", description="📈 Bangkitkan laporan visual & grafik kue"),
        BotCommand(command="export", description="📥 Unduh riwayat (Excel, CSV, PDF)"),
        BotCommand(command="budget", description="🎯 Atur batas anggaran pengeluaran"),
        BotCommand(command="reminder", description="⏰ Atur pengingat harian otomatis"),
        BotCommand(command="settings", description="⚙️ Pengaturan bot dan backup"),
        BotCommand(command="backup", description="☁️ Backup database sekarang ke GDrive"),
        BotCommand(command="chat", description="💬 Obrolan bebas dengan AI Assistant")
    ]
    
    try:
        await bot.set_my_commands(commands)
        print("[Bot Commands] Berhasil mendaftarkan menu perintah bot di Telegram.")
    except Exception as e:
        print(f"[Bot Commands] Gagal mendaftarkan perintah bot: {e}")
