"""
Modul penjadwalan pengingat harian pencatatan transaksi (Daily Reminder Job).

Dijalankan setiap hari pukul 21:00 WIB untuk mengirimkan pesan pengingat
kepada seluruh pengguna yang mengaktifkan fitur pengingat.
"""

from aiogram import Bot
from app.database.connection import AsyncSessionLocal
from app.database.crud import get_all_users_with_active_reminder


async def send_daily_reminders(bot: Bot) -> None:
    """
    Mengirimkan pesan pengingat pencatatan transaksi ke pengguna aktif.
    
    Args:
        bot (Bot): Instansiasi bot aiogram.
    """
    print("[Scheduler] Menjalankan tugas pengingat harian (21:00 WIB)...")
    async with AsyncSessionLocal() as session:
        users = await get_all_users_with_active_reminder(session)
        
        count_success = 0
        for user in users:
            try:
                reminder_text = (
                    f"⏰ **Halo {user.full_name}, Waktunya Evaluasi Hari Ini!** 🦈\n\n"
                    "Apakah ada pengeluaran atau pemasukan yang belum kamu catat hari ini?\n"
                    "Cukup ketik langsung seperti:\n"
                    "• *\"Beli bensin 25000\"*\n"
                    "• *\"Makan malam 45rb\"*\n"
                    "Atau kirimkan foto nota belanjamu sekarang! 📸\n\n"
                    "*(Ketik /reminder untuk mematikan notifikasi ini)*"
                )
                await bot.send_message(chat_id=user.telegram_id, text=reminder_text)
                count_success += 1
            except Exception as e:
                print(f"[Scheduler] Gagal mengirim reminder ke {user.telegram_id}: {e}")
                
        print(f"[Scheduler] Pengingat harian berhasil dikirim ke {count_success} pengguna.")
