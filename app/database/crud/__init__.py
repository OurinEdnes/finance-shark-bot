"""
Modul operasi CRUD (Create, Read, Update, Delete) database asinkron.

Menyediakan fungsi untuk mengelola data pengguna, transaksi, anggaran, pengingat, dan memori AI.
"""

from typing import List, Optional, Dict, Any
from datetime import datetime
from sqlalchemy import select, func, desc, and_
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.models import User, Transaction, Budget, Reminder, AIMemory


# ==========================================
# 1. USER CRUD
# ==========================================
async def get_or_create_user(
    session: AsyncSession,
    telegram_id: int,
    username: Optional[str] = None,
    full_name: Optional[str] = None
) -> User:
    """Mencari user berdasarkan telegram_id, jika belum ada maka akan dibuat baru."""
    result = await session.execute(select(User).where(User.telegram_id == telegram_id))
    user = result.scalar_one_or_none()
    
    if not user:
        user = User(telegram_id=telegram_id, username=username, full_name=full_name)
        session.add(user)
        await session.commit()
        await session.refresh(user)
        
        # Buat pengingat default secara otomatis
        reminder = Reminder(user_id=user.id, reminder_time="21:00", enabled=True)
        session.add(reminder)
        await session.commit()
    else:
        # Perbarui nama atau username jika berubah
        if username and user.username != username:
            user.username = username
        if full_name and user.full_name != full_name:
            user.full_name = full_name
        await session.commit()
        
    return user


async def get_all_users_with_active_reminder(session: AsyncSession) -> List[User]:
    """Mendapatkan semua user yang mengaktifkan pengingat harian."""
    result = await session.execute(
        select(User).join(Reminder).where(Reminder.enabled == True)
    )
    return list(result.scalars().all())


# ==========================================
# 2. TRANSACTION CRUD
# ==========================================
async def create_transaction(
    session: AsyncSession,
    user_id: int,
    tx_type: str,
    category: str,
    amount: float,
    description: Optional[str] = None,
    receipt_path: Optional[str] = None
) -> Transaction:
    """Mencatat transaksi baru ke dalam database."""
    tx = Transaction(
        user_id=user_id,
        type=tx_type,
        category=category,
        amount=amount,
        description=description,
        receipt_path=receipt_path
    )
    session.add(tx)
    await session.commit()
    await session.refresh(tx)
    return tx


async def get_recent_transactions(session: AsyncSession, user_id: int, limit: int = 10) -> List[Transaction]:
    """Mendapatkan daftar transaksi terakhir milik user."""
    result = await session.execute(
        select(Transaction)
        .where(Transaction.user_id == user_id)
        .order_by(desc(Transaction.created_at))
        .limit(limit)
    )
    return list(result.scalars().all())


async def get_transactions_by_period(
    session: AsyncSession,
    user_id: int,
    start_date: datetime,
    end_date: datetime
) -> List[Transaction]:
    """Mendapatkan transaksi user dalam rentang tanggal tertentu."""
    result = await session.execute(
        select(Transaction)
        .where(
            and_(
                Transaction.user_id == user_id,
                Transaction.created_at >= start_date,
                Transaction.created_at <= end_date
            )
        )
        .order_by(Transaction.created_at)
    )
    return list(result.scalars().all())


async def get_summary_by_period(
    session: AsyncSession,
    user_id: int,
    start_date: datetime,
    end_date: datetime
) -> Dict[str, float]:
    """Menghitung total pemasukan dan pengeluaran dalam rentang waktu tertentu."""
    result = await session.execute(
        select(Transaction.type, func.sum(Transaction.amount))
        .where(
            and_(
                Transaction.user_id == user_id,
                Transaction.created_at >= start_date,
                Transaction.created_at <= end_date
            )
        )
        .group_by(Transaction.type)
    )
    totals = {"income": 0.0, "expense": 0.0}
    for tx_type, total_amt in result.all():
        if tx_type in totals and total_amt:
            totals[tx_type] = float(total_amt)
    return totals


async def get_expense_by_category(
    session: AsyncSession,
    user_id: int,
    start_date: datetime,
    end_date: datetime
) -> Dict[str, float]:
    """Menghitung total pengeluaran dikelompokkan berdasarkan kategori."""
    result = await session.execute(
        select(Transaction.category, func.sum(Transaction.amount))
        .where(
            and_(
                Transaction.user_id == user_id,
                Transaction.type == "expense",
                Transaction.created_at >= start_date,
                Transaction.created_at <= end_date
            )
        )
        .group_by(Transaction.category)
    )
    return {cat: float(amt) for cat, amt in result.all() if amt}


# ==========================================
# 3. BUDGET CRUD
# ==========================================
async def set_budget(session: AsyncSession, user_id: int, category: str, limit_amount: float) -> Budget:
    """Mengatur atau memperbarui batas anggaran untuk kategori tertentu."""
    result = await session.execute(
        select(Budget).where(and_(Budget.user_id == user_id, Budget.category == category))
    )
    budget = result.scalar_one_or_none()
    if not budget:
        budget = Budget(user_id=user_id, category=category, limit_amount=limit_amount)
        session.add(budget)
    else:
        budget.limit_amount = limit_amount
    await session.commit()
    await session.refresh(budget)
    return budget


async def get_user_budgets(session: AsyncSession, user_id: int) -> List[Budget]:
    """Mendapatkan semua anggaran yang diatur oleh user."""
    result = await session.execute(select(Budget).where(Budget.user_id == user_id))
    return list(result.scalars().all())


# ==========================================
# 4. REMINDER CRUD
# ==========================================
async def toggle_reminder(session: AsyncSession, user_id: int, enabled: bool) -> Reminder:
    """Mengaktifkan atau menonaktifkan pengingat harian user."""
    result = await session.execute(select(Reminder).where(Reminder.user_id == user_id))
    reminder = result.scalar_one_or_none()
    if not reminder:
        reminder = Reminder(user_id=user_id, reminder_time="21:00", enabled=enabled)
        session.add(reminder)
    else:
        reminder.enabled = enabled
    await session.commit()
    await session.refresh(reminder)
    return reminder


# ==========================================
# 5. AI MEMORY CRUD
# ==========================================
async def save_ai_memory(session: AsyncSession, user_id: int, key: str, value: str) -> AIMemory:
    """Menyimpan atau memperbarui ingatan AI untuk user."""
    result = await session.execute(
        select(AIMemory).where(and_(AIMemory.user_id == user_id, AIMemory.key == key))
    )
    mem = result.scalar_one_or_none()
    if not mem:
        mem = AIMemory(user_id=user_id, key=key, value=value)
        session.add(mem)
    else:
        mem.value = value
    await session.commit()
    await session.refresh(mem)
    return mem


async def get_ai_memories(session: AsyncSession, user_id: int) -> Dict[str, str]:
    """Mendapatkan seluruh ingatan AI tentang user dalam bentuk kamus (dict)."""
    result = await session.execute(select(AIMemory).where(AIMemory.user_id == user_id))
    return {mem.key: mem.value for mem in result.scalars().all()}
