"""
Modul utama penangan pesan (Router & Handlers) Telegram Bot.

Menangani seluruh interaksi pengguna meliputi:
- Perintah komando (/start, /summary, /report, dll).
- Pesan gambar foto untuk pemindaian nota belanja (OCR).
- Kalimat alami (NLP) untuk pencatatan transaksi otomatis.
- Obrolan santai atau konsultasi dengan AI Hiu Keuangan.
"""

import os
from datetime import datetime
from aiogram import Router, F, Bot
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, FSInputFile
from sqlalchemy.ext.asyncio import AsyncSession

from app.database.models import User
from app.database.crud import (
    create_transaction, get_recent_transactions, set_budget,
    toggle_reminder, get_summary_by_period
)
from app.services.finance_service import (
    add_transaction_from_nlp, get_monthly_summary_text, get_financial_context_for_ai
)
from app.services.report_service import export_excel_csv, export_pdf_report, generate_chart
from app.services.receipt_service import process_receipt_image
from app.services.backup_service import backup_database_to_drive
from app.ai.assistant import ai_engine
from app.ai.memory import add_chat_history, get_formatted_chat_history
from app.bot.keyboards import get_ocr_confirm_keyboard, get_export_keyboard, get_settings_keyboard
from app.utils.validator import parse_amount
from app.utils.formatter import format_rupiah, format_date
from app.utils.helper import get_current_time, cleanup_file
from app.config.settings import settings

router = Router()


# ==========================================
# 1. COMMAND HANDLERS
# ==========================================

@router.message(CommandStart())
async def cmd_start(message: Message, db_user: User):
    """Menyambut pengguna saat pertama kali menjalankan bot (/start)."""
    welcome_text = (
        f"🦈 **Halo, {db_user.full_name}! Aku Finance Shark Bot.** 💰\n\n"
        "Aku siap menjadi asisten keuangan pribadimu sekaligus teman ngobrol 24 jam!\n\n"
        "✨ **Cara Kerja Cepat:**\n"
        "1. **Ketik langsung pesan alami** seperti: *\"Beli kopi 18000\"* atau *\"Gajian proyek 5000000\"*.\n"
        "2. **Kirim foto nota belanja** untuk dipindai otomatis oleh OCR AI.\n"
        "3. **Tanyakan kondisi keuanganmu**, misal: *\"Apakah aku boros bulan ini?\"*\n\n"
        "Ketik `/help` untuk melihat daftar perintah lengkap. Yuk, kelola uangmu agar makin tajam! 🚀"
    )
    await message.answer(welcome_text)


@router.message(Command("help"))
async def cmd_help(message: Message):
    """Menampilkan panduan penggunaan bot (/help)."""
    help_text = (
        "📖 **PANDUAN PENGGUNAAN FINANCE SHARK BOT**\n"
        "━━━━━━━━━━━━━━━━━━━━━━\n\n"
        "💬 **Pencatatan Bahasa Alami (Tanpa Command):**\n"
        "• *\"Beli nasi goreng 25000\"*\n"
        "• *\"Bayar tagihan listrik 350rb\"*\n"
        "• *\"Dapat bonus gajian 2,5jt\"*\n\n"
        "📸 **Pemindaian Nota (OCR):**\n"
        "Cukup kirimkan foto nota belanja fisik, bot akan mendeteksi nominal dan barangnya.\n\n"
        "🛠️ **Perintah Langsung:**\n"
        "• `/summary` - Cek ringkasan saldo bulan ini\n"
        "• `/history` - Cek 10 transaksi terakhir\n"
        "• `/report` - Buat laporan visual & grafik kue\n"
        "• `/export` - Download file Excel/CSV/PDF\n"
        "• `/budget <kategori> <nominal>` - Atur batas anggaran\n"
        "• `/backup` - Simpan cadangan database ke Google Drive\n"
        "• `/settings` - Atur status pengingat harian"
    )
    await message.answer(help_text)


@router.message(Command("summary"))
async def cmd_summary(message: Message, db_session: AsyncSession, db_user: User):
    """Menampilkan ringkasan saldo bulanan (/summary)."""
    summary_text = await get_monthly_summary_text(db_session, db_user.id)
    await message.answer(summary_text)


@router.message(Command("history"))
async def cmd_history(message: Message, db_session: AsyncSession, db_user: User):
    """Menampilkan 10 transaksi terakhir (/history)."""
    txs = await get_recent_transactions(db_session, db_user.id, limit=10)
    if not txs:
        await message.answer("📜 Kamu belum memiliki riwayat transaksi apa pun.")
        return

    lines = ["📜 **10 TRANSAKSI TERAKHIR**\n━━━━━━━━━━━━━━━━━━━━━━"]
    for t in txs:
        emoji = "💵" if t.type == "income" else "💸"
        sign = "+" if t.type == "income" else "-"
        date_str = t.created_at.strftime("%d/%m")
        lines.append(f"{emoji} `{date_str}` **{t.category}**: `{sign}{format_rupiah(t.amount)}`\n   *{t.description or '-'}*")
    
    await message.answer("\n\n".join(lines))


@router.message(Command("income"))
async def cmd_income(message: Message, db_session: AsyncSession, db_user: User):
    """Mencatat pemasukan manual (/income 5000000 gaji proyek)."""
    args = message.text.split(maxsplit=2)
    if len(args) < 2:
        await message.answer("⚠️ Format salah! Gunakan: `/income <nominal> <keterangan>`\nContoh: `/income 5000000 Gaji bulanan`")
        return
        
    amount = parse_amount(args[1])
    if not amount:
        await message.answer("⚠️ Angka nominal tidak valid. Contoh valid: `500000`, `500k`, `5jt`.")
        return
        
    desc = args[2] if len(args) > 2 else "Pemasukan Langsung"
    await create_transaction(db_session, db_user.id, "income", "Pemasukan", amount, desc)
    await message.answer(f"💵 **Pemasukan Berhasil Dicatat!**\n💰 `{format_rupiah(amount)}`\n📝 *{desc}*")


@router.message(Command("expense"))
async def cmd_expense(message: Message, db_session: AsyncSession, db_user: User):
    """Mencatat pengeluaran manual (/expense 50000 beli makan)."""
    args = message.text.split(maxsplit=2)
    if len(args) < 2:
        await message.answer("⚠️ Format salah! Gunakan: `/expense <nominal> <keterangan>`\nContoh: `/expense 45000 Beli makan siang`")
        return
        
    amount = parse_amount(args[1])
    if not amount:
        await message.answer("⚠️ Angka nominal tidak valid.")
        return
        
    desc = args[2] if len(args) > 2 else "Pengeluaran Langsung"
    await create_transaction(db_session, db_user.id, "expense", "Pengeluaran", amount, desc)
    await message.answer(f"💸 **Pengeluaran Berhasil Dicatat!**\n💰 `{format_rupiah(amount)}`\n📝 *{desc}*")


@router.message(Command("report"))
async def cmd_report(message: Message, db_session: AsyncSession, db_user: User):
    """Membangkitkan grafik diagram kue pengeluaran bulanan (/report)."""
    await message.answer("📈 Sedang menyusun laporan dan grafik keuangan visualmu...")
    now = get_current_time()
    start_of_month = datetime(now.year, now.month, 1)
    
    chart_path = await generate_chart(db_session, db_user.id, start_of_month, now)
    summary_text = await get_monthly_summary_text(db_session, db_user.id)
    
    if chart_path and os.path.exists(chart_path):
        photo = FSInputFile(chart_path)
        await message.answer_photo(photo=photo, caption=summary_text)
        cleanup_file(chart_path)
    else:
        await message.answer(f"{summary_text}\n\n*(Belum ada data pengeluaran bulan ini untuk membuat grafik visual)*")


@router.message(Command("export"))
async def cmd_export(message: Message):
    """Menampilkan tombol pilihan format ekspor (/export)."""
    await message.answer(
        "📥 **EXPORT RIWAYAT TRANSAKSI**\n"
        "Pilih format file laporan yang ingin kamu unduh:",
        reply_markup=get_export_keyboard()
    )


@router.message(Command("budget"))
async def cmd_budget(message: Message, db_session: AsyncSession, db_user: User):
    """Mengatur batas anggaran (/budget Food & Drink 1500000)."""
    args = message.text.split(maxsplit=2)
    if len(args) < 3:
        await message.answer("⚠️ Format salah! Gunakan: `/budget <kategori> <nominal>`\nContoh: `/budget Belanja 1000000`")
        return
        
    category = args[1]
    amount = parse_amount(args[2])
    if not amount:
        await message.answer("⚠️ Nominal anggaran tidak valid.")
        return
        
    await set_budget(db_session, db_user.id, category, amount)
    await message.answer(f"🎯 **Anggaran Berhasil Disetel!**\n🏷️ Kategori: `{category}`\n💰 Batas Maksimal: `{format_rupiah(amount)}`/bulan")


@router.message(Command("reminder"))
async def cmd_reminder(message: Message, db_session: AsyncSession, db_user: User):
    """Mengatur pengingat pencatatan transaksi (/reminder)."""
    await message.answer(
        "⏰ **PENGATURAN PENGINGAT HARIAN**\n"
        "Klik tombol di bawah untuk mengaktifkan atau menonaktifkan pengingat otomatis pukul 21:00 WIB:",
        reply_markup=get_settings_keyboard(True)
    )


@router.message(Command("settings"))
async def cmd_settings(message: Message):
    """Menampilkan menu pengaturan bot (/settings)."""
    await message.answer(
        "⚙️ **MENU PENGATURAN BOT**\n"
        "Atur preferensi atau jalankan backup manual:",
        reply_markup=get_settings_keyboard(True)
    )


@router.message(Command("backup"))
async def cmd_backup(message: Message):
    """Melakukan cadangan database ke Google Drive (/backup)."""
    await message.answer("☁️ Sedang mengompresi database dan mengunggahnya ke Google Drive...")
    link = backup_database_to_drive()
    if link:
        await message.answer(f"✅ **Backup Berhasil!**\nFile arsip database telah aman tersimpan di Google Drive.\n🔗 [Lihat File Cadangan]({link})")
    else:
        await message.answer("⚠️ Gagal mengunggah backup ke Google Drive. Pastikan `service_account.json` dan ID Folder di `.env` sudah benar.")


@router.message(Command("chat"))
async def cmd_chat(message: Message):
    """Mengaktifkan atau menjelaskan mode obrolan bebas (/chat)."""
    await message.answer("💬 **Mode Obrolan Aktif!**\nKirimkan saja pertanyaan keuanganmu atau apa pun yang ingin kamu obrolkan. Aku selalu siap mendengar! 🦈")


# ==========================================
# 2. CALLBACK QUERY HANDLERS (TOMBOL INLINE)
# ==========================================

@router.callback_query(F.data.startswith("ocr_confirm:"))
async def query_ocr_confirm(callback: CallbackQuery, db_session: AsyncSession, db_user: User):
    """Menyimpan transaksi dari konfirmasi hasil pemindaian nota OCR."""
    _, amount_str, category = callback.data.split(":", 2)
    amount = float(amount_str)
    
    await create_transaction(
        session=db_session,
        user_id=db_user.id,
        tx_type="expense",
        category=category,
        amount=amount,
        description="Belanja Nota OCR"
    )
    await callback.message.edit_text(
        f"✅ **Transaksi Nota Berhasil Disimpan!**\n"
        f"🏷️ Kategori: `{category}`\n"
        f"💸 Nominal: `{format_rupiah(amount)}`"
    )
    await callback.answer()


@router.callback_query(F.data == "ocr_cancel")
async def query_ocr_cancel(callback: CallbackQuery):
    """Membatalkan penyimpanan transaksi nota OCR."""
    await callback.message.edit_text("❌ Pencatatan nota belanja dibatalkan.")
    await callback.answer()


@router.callback_query(F.data.startswith("export_fmt:"))
async def query_export_format(callback: CallbackQuery, db_session: AsyncSession, db_user: User):
    """Mengirimkan file export laporan sesuai format pilihan pengguna."""
    fmt = callback.data.split(":", 1)[1]
    await callback.message.edit_text(f"⏳ Sedang membuat file laporan format **.{fmt.upper()}**...")
    
    now = get_current_time()
    start_of_month = datetime(now.year, now.month, 1)
    
    file_path = None
    if fmt in ["xlsx", "csv"]:
        file_path = await export_excel_csv(db_session, db_user.id, start_of_month, now, fmt=fmt)
    elif fmt == "pdf":
        file_path = await export_pdf_report(db_session, db_user.id, start_of_month, now)
        
    if file_path and os.path.exists(file_path):
        doc_file = FSInputFile(file_path)
        await callback.message.answer_document(document=doc_file, caption=f"📥 Berikut laporan keuanganmu bulan ini (.{fmt.upper()})")
        cleanup_file(file_path)
    else:
        await callback.message.answer("⚠️ Belum ada transaksi bulan ini untuk diekspor.")
    await callback.answer()


@router.callback_query(F.data.startswith("toggle_rem:"))
async def query_toggle_reminder(callback: CallbackQuery, db_session: AsyncSession, db_user: User):
    """Mengubah status aktif pengingat harian."""
    action = callback.data.split(":", 1)[1]
    enabled = (action == "on")
    await toggle_reminder(db_session, db_user.id, enabled=enabled)
    
    status_msg = "diaktifkan 🟢" if enabled else "dinonaktifkan 🔴"
    await callback.message.edit_text(
        f"⏰ Pengingat harian pukul 21:00 WIB berhasil {status_msg}.",
        reply_markup=get_settings_keyboard(enabled)
    )
    await callback.answer()


@router.callback_query(F.data == "do_backup")
async def query_do_backup(callback: CallbackQuery):
    """Tombol eksekusi backup manual dari menu settings."""
    await callback.message.edit_text("⏳ Sedang mengunggah cadangan database ke Google Drive...")
    link = backup_database_to_drive()
    if link:
        await callback.message.edit_text(f"✅ **Backup Berhasil!**\n🔗 [Lihat File di Google Drive]({link})")
    else:
        await callback.message.edit_text("⚠️ Gagal mengunggah backup ke Google Drive. Periksa konfigurasi API Anda.")
    await callback.answer()


# ==========================================
# 3. PHOTO HANDLER (OCR SCANNING)
# ==========================================

@router.message(F.photo)
async def handle_photo_receipt(message: Message, bot: Bot):
    """Menangani foto yang dikirim pengguna untuk dipindai sebagai nota belanja."""
    await message.answer("📸 Menerima foto nota! Sedang memindai teks dengan OCR dan AI...")
    
    # Ambil resolusi foto terbesar
    photo = message.photo[-1]
    file_info = await bot.get_file(photo.file_id)
    
    filename = f"receipt_{message.from_user.id}_{datetime.now().strftime('%Y%m%d%H%M%S')}.jpg"
    local_path = settings.uploads_dir / filename
    
    # Unduh file foto dari server Telegram
    await bot.download_file(file_info.file_path, destination=local_path)
    
    # Proses OCR & AI
    result = await process_receipt_image(local_path)
    
    if "error" in result:
        await message.answer(f"⚠️ {result['error']}")
        return
        
    total_amt = result.get("total_amount", 0)
    category = result.get("category", "Belanja")
    preview = result.get("reply_preview", "")
    
    if total_amt > 0:
        await message.answer(preview, reply_markup=get_ocr_confirm_keyboard(total_amt, category))
    else:
        await message.answer(f"{preview}\n\n⚠️ *Nominal total belanja tidak dapat dipastikan otomatis. Silakan catat manual dengan /expense.*")


# ==========================================
# 4. NATURAL LANGUAGE & CHATBOT HANDLER
# ==========================================

@router.message(F.text & ~F.text.startswith("/"))
async def handle_natural_language_and_chat(message: Message, db_session: AsyncSession, db_user: User):
    """
    Menangani pesan teks biasa.
    
    Alur logika:
    1. Coba deteksi apakah pesan merupakan instruksi pencatatan transaksi alami (NLP).
    2. Jika berhasil dicatat sebagai transaksi, balas konfirmasi.
    3. Jika bukan transaksi, teruskan ke AI Assistant sebagai percakapan chatbot.
    """
    user_text = message.text.strip()
    
    # 1. Coba analisis sebagai transaksi NLP
    is_success, reply_msg, _ = await add_transaction_from_nlp(db_session, db_user.id, user_text)
    if is_success:
        await message.answer(reply_msg)
        return
        
    # 2. Jika bukan transaksi, perlakukan sebagai obrolan AI
    # Dapatkan konteks keuangan user & riwayat obrolan
    fin_context = await get_financial_context_for_ai(db_session, db_user.id)
    chat_history = await get_formatted_chat_history(db_session, db_user.id)
    
    # Kirimkan penunjuk mengetik (typing action)
    await message.bot.send_chat_action(chat_id=message.chat.id, action="typing")
    
    # Minta balasan dari AI
    ai_reply = await ai_engine.chat_with_advisor(user_text, fin_context, chat_history)
    
    # Simpan riwayat obrolan terbaru
    await add_chat_history(db_session, db_user.id, role="user", content=user_text)
    await add_chat_history(db_session, db_user.id, role="assistant", content=ai_reply)
    
    await message.answer(ai_reply)
