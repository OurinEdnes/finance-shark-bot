"""
Modul penjadwalan backup database harian & laporan bulanan otomatis.

Berisi tugas yang dijalankan pada:
1. Setiap pukul 23:59 WIB: Pencadangan database ke Google Drive.
2. Setiap tanggal 1 awal bulan: Pemantauan dan pembangkitan laporan bulanan.
"""

from datetime import datetime, timedelta
from aiogram import Bot
from aiogram.types import FSInputFile
from app.database.connection import AsyncSessionLocal
from app.database.crud import get_all_users_with_active_reminder
from app.services.backup_service import backup_database_to_drive
from app.services.report_service import export_pdf_report
from app.utils.helper import get_current_time, cleanup_file


async def run_daily_backup() -> None:
    """Tugas pencadangan database otomatis pukul 23:59 WIB."""
    print("[Scheduler] Menjalankan pencadangan database harian ke Google Drive...")
    link = backup_database_to_drive()
    if link:
        print(f"[Scheduler] Backup harian sukses diunggah: {link}")
    else:
        print("[Scheduler] Backup harian selesai (disimpan lokal atau gagal upload).")


async def generate_monthly_reports(bot: Bot) -> None:
    """Tugas pembuatan laporan bulanan otomatis pada tanggal 1 awal bulan."""
    print("[Scheduler] Memulai pembuatan laporan bulanan otomatis untuk semua pengguna...")
    now = get_current_time()
    
    # Dapatkan hari pertama bulan sebelumnya dan hari terakhir bulan sebelumnya
    first_day_current = datetime(now.year, now.month, 1)
    last_day_prev = first_day_current - timedelta(days=1)
    first_day_prev = datetime(last_day_prev.year, last_day_prev.month, 1)
    
    async with AsyncSessionLocal() as session:
        users = await get_all_users_with_active_reminder(session)
        for user in users:
            try:
                pdf_path = await export_pdf_report(session, user.id, first_day_prev, last_day_prev)
                if pdf_path and Path(pdf_path).exists():
                    doc = FSInputFile(pdf_path)
                    caption = (
                        f"📊 **LAPORAN BULANAN OTOMATIS** 🦈\n\n"
                        f"Halo {user.full_name}, berikut adalah rekapitulasi lengkap aktivitas keuanganmu "
                        f"periode bulan lalu ({first_day_prev.strftime('%B %Y')}).\n"
                        "Terus pertahankan kebiasaan mencatatmu ya!"
                    )
                    await bot.send_document(chat_id=user.telegram_id, document=doc, caption=caption)
                    cleanup_file(pdf_path)
            except Exception as e:
                print(f"[Scheduler] Gagal mengirim laporan bulanan ke {user.telegram_id}: {e}")
