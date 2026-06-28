"""
Titik masuk utama (Main Entry Point) aplikasi Finance Shark Bot.

Bertanggung jawab untuk:
1. Menginisialisasi logging sistem Python.
2. Menyiapkan koneksi database dan membuat tabel (jika belum ada).
3. Menginisialisasi Bot Telegram dan Dispatcher (aiogram 3.x).
4. Mendaftarkan Middleware, Router Handler, dan menu perintah (Commands).
5. Memulai penjadwal latar belakang (APScheduler) untuk pengingat dan backup.
6. Menjalankan long-polling bot Telegram 24/7.
"""

import asyncio
import logging
import sys
from aiogram import Bot, Dispatcher
from apscheduler.schedulers.asyncio import AsyncIOScheduler

from app.config.settings import settings
from app.database.connection import init_db
from app.bot.middlewares import DatabaseUserMiddleware
from app.bot.commands import setup_bot_commands
from app.bot.handlers import router as main_router
from app.scheduler.reminder import send_daily_reminders
from app.scheduler.backup import run_daily_backup, generate_monthly_reports


# Konfigurasi sistem logging bawaan Python
logging.basicConfig(
    level=getattr(logging, settings.LOG_LEVEL.upper(), logging.INFO),
    format="%(asctime)s [%(levelname)s] %(name)s - %(message)s",
    handlers=[logging.StreamHandler(sys.stdout)]
)
logger = logging.getLogger("FinanceSharkBot")


async def main():
    """Fungsi asinkron utama penggerak aplikasi bot."""
    logger.info("[Init] Memulai inisialisasi Finance Shark Bot...")
    
    # 1. Pastikan direktori lokal tersedia
    _ = settings.data_dir
    _ = settings.uploads_dir
    _ = settings.reports_dir
    _ = settings.backups_dir

    # 2. Inisialisasi Database
    logger.info("[DB] Memeriksa dan menginisialisasi skema database...")
    try:
        await init_db()
        logger.info("[DB] Skema database berhasil disiapkan.")
    except Exception as e:
        logger.critical(f"[Error] Gagal menginisialisasi database: {e}")
        return

    # 3. Validasi Token Bot
    if settings.BOT_TOKEN == "dummy_token" or not settings.BOT_TOKEN:
        logger.warning("[Warning] BOT_TOKEN belum diatur di file .env! Bot tidak dapat terhubung ke Telegram.")
        logger.warning("Silakan salin .env.example menjadi .env dan masukkan token dari @BotFather.")
        # Kita tetap izinkan inisialisasi selesai agar pengujian unit lokal bisa berjalan
        if len(sys.argv) > 1 and sys.argv[1] == "--test-init":
            logger.info("[Success] Mode uji inisialisasi selesai.")
            return

    # 4. Inisialisasi Bot & Dispatcher
    bot = Bot(token=settings.BOT_TOKEN)
    dp = Dispatcher()

    # Pasang Middleware pendaftaran user & injeksi DB sesi
    dp.message.middleware(DatabaseUserMiddleware())
    dp.callback_query.middleware(DatabaseUserMiddleware())

    # Pasang Router utama
    dp.include_router(main_router)

    # Pasang Menu Perintah di Telegram
    await setup_bot_commands(bot)

    # 5. Konfigurasi dan Jalankan Scheduler (APScheduler)
    logger.info(f"[Scheduler] Memulai scheduler latar belakang dengan zona waktu: {settings.TIMEZONE}")
    scheduler = AsyncIOScheduler(timezone=settings.TIMEZONE)

    # Job 1: Pengingat harian setiap pukul 21:00 WIB
    scheduler.add_job(send_daily_reminders, trigger="cron", hour=21, minute=0, args=[bot], id="daily_reminder")
    
    # Job 2: Backup database harian setiap pukul 23:59 WIB
    scheduler.add_job(run_daily_backup, trigger="cron", hour=23, minute=59, id="daily_backup")
    
    # Job 3: Laporan bulanan setiap tanggal 1 pukul 09:00 WIB
    scheduler.add_job(generate_monthly_reports, trigger="cron", day=1, hour=9, minute=0, args=[bot], id="monthly_report")

    scheduler.start()
    logger.info("[Scheduler] Scheduler berhasil diaktifkan (Job: 21:00 Reminder, 23:59 Backup, Tanggal 1 Report).")

    # 6. Mulai Polling Telegram Bot
    logger.info("[Bot] Finance Shark Bot resmi beroperasi 24 jam! Menunggu pesan masuk...")
    try:
        await dp.start_polling(bot)
    except Exception as e:
        logger.error(f"[Error] Terjadi kesalahan pada proses polling bot: {e}")
    finally:
        logger.info("[Shutdown] Mematikan scheduler dan menutup koneksi bot...")
        scheduler.shutdown()
        await bot.session.close()


if __name__ == "__main__":
    try:
        asyncio.run(main())
    except (KeyboardInterrupt, SystemExit):
        logger.info("[Shutdown] Finance Shark Bot dihentikan secara manual oleh pengguna.")
