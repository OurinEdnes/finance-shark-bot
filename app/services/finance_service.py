"""
Modul layanan logika bisnis keuangan (Finance Service).

Menghubungkan input dari pengguna atau AI dengan operasi CRUD database,
mengecek batas anggaran (budget warning), dan menyusun ringkasan saldo.
"""

from datetime import datetime
from typing import Tuple, Optional, Dict, Any, List
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.crud import (
    create_transaction, get_summary_by_period, get_user_budgets,
    get_expense_by_category, get_recent_transactions
)
from app.ai.assistant import ai_engine
from app.utils.formatter import format_rupiah, format_transaction_summary
from app.utils.helper import get_current_time


async def add_transaction_from_nlp(
    session: AsyncSession,
    user_id: int,
    text: str
) -> Tuple[bool, str, Optional[Dict[str, Any]]]:
    """
    Menganalisis kalimat alami pengguna dan memvalidasi apakah itu catatan transaksi.
    
    Args:
        session (AsyncSession): Sesi database.
        user_id (int): ID internal user.
        text (str): Pesan teks alami pengguna.
        
    Returns:
        Tuple[bool, str, Optional[Dict]]: (sukses, pesan_balasan, data_transaksi)
    """
    parsed = await ai_engine.parse_nlp_transaction(text)
    if not parsed or not parsed.get("is_transaction"):
        return False, "", None

    tx_type = parsed.get("type", "expense")
    category = parsed.get("category", "Lainnya")
    amount = float(parsed.get("amount", 0))
    desc = parsed.get("description", text)

    if amount <= 0:
        return False, "⚠️ Nominal transaksi yang terdeteksi tidak valid.", None

    # Simpan transaksi ke database
    tx = await create_transaction(
        session=session,
        user_id=user_id,
        tx_type=tx_type,
        category=category,
        amount=amount,
        description=desc
    )

    emoji = "💵" if tx_type == "income" else "💸"
    type_label = "Pemasukan" if tx_type == "income" else "Pengeluaran"
    reply = (
        f"{emoji} **{type_label} Berhasil Dicatat!**\n"
        f"━━━━━━━━━━━━━━━━━━━━━━\n"
        f"🏷️ **Kategori:** `{category}`\n"
        f"💰 **Nominal:** `{format_rupiah(amount)}`\n"
        f"📝 **Keterangan:** *{desc}*\n"
    )

    # Pengecekan peringatan batas anggaran jika pengeluaran
    if tx_type == "expense":
        warning = await check_budget_warning(session, user_id, category)
        if warning:
            reply += f"\n🚨 **PERINGATAN ANGGARAN:**\n{warning}"

    return True, reply, {"id": tx.id, "type": tx_type, "category": category, "amount": amount}


async def check_budget_warning(session: AsyncSession, user_id: int, category: str) -> Optional[str]:
    """
    Memeriksa apakah pengeluaran bulan ini untuk kategori tertentu melebihi atau mendekati anggaran.
    """
    budgets = await get_user_budgets(session, user_id)
    target_budget = next((b for b in budgets if b.category.lower() == category.lower()), None)
    if not target_budget:
        return None

    now = get_current_time()
    start_of_month = datetime(now.year, now.month, 1)
    expenses = await get_expense_by_category(session, user_id, start_of_month, now)
    current_expense = expenses.get(category, 0.0)

    percentage = (current_expense / target_budget.limit_amount) * 100
    if percentage >= 100:
        return f"Pengeluaran kategori **{category}** bulan ini ({format_rupiah(current_expense)}) telah MELEBIHI batas budget ({format_rupiah(target_budget.limit_amount)})! 🛑"
    elif percentage >= 80:
        return f"Pengeluaran kategori **{category}** bulan ini ({format_rupiah(current_expense)}) sudah mencapai {percentage:.1f}% dari batas budget ({format_rupiah(target_budget.limit_amount)}). ⚠️"
    return None


async def get_monthly_summary_text(session: AsyncSession, user_id: int) -> str:
    """Mendapatkan teks ringkasan keuangan bulan ini."""
    now = get_current_time()
    start_of_month = datetime(now.year, now.month, 1)
    totals = await get_summary_by_period(session, user_id, start_of_month, now)
    return format_transaction_summary(totals["income"], totals["expense"])


async def get_financial_context_for_ai(session: AsyncSession, user_id: int) -> str:
    """
    Menyusun ringkasan data transaksi user menjadi string konteks untuk prompt AI Assistant.
    """
    now = get_current_time()
    start_of_month = datetime(now.year, now.month, 1)
    totals = await get_summary_by_period(session, user_id, start_of_month, now)
    expenses_cat = await get_expense_by_category(session, user_id, start_of_month, now)
    recent_txs = await get_recent_transactions(session, user_id, limit=5)

    lines = [
        f"Total Pemasukan Bulan Ini: {format_rupiah(totals['income'])}",
        f"Total Pengeluaran Bulan Ini: {format_rupiah(totals['expense'])}",
        f"Saldo Bulan Ini: {format_rupiah(totals['income'] - totals['expense'])}",
        "\nPengeluaran per Kategori Bulan Ini:"
    ]
    for cat, amt in expenses_cat.items():
        lines.append(f"- {cat}: {format_rupiah(amt)}")

    lines.append("\n5 Transaksi Terakhir:")
    for tx in recent_txs:
        t_label = "Income" if tx.type == "income" else "Expense"
        lines.append(f"- [{t_label}] {tx.category}: {format_rupiah(tx.amount)} ({tx.description or '-'})")

    return "\n".join(lines)
