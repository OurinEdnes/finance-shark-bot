"""
Definisi skema model ORM database menggunakan SQLAlchemy.

Terdapat 5 tabel utama:
1. User: Menyimpan data pengguna bot Telegram.
2. Transaction: Menyimpan riwayat pemasukan dan pengeluaran.
3. Budget: Menyimpan batas anggaran per kategori.
4. Reminder: Menyimpan preferensi pengingat harian.
5. AIMemory: Menyimpan ingatan konteks obrolan untuk AI Assistant.
"""

from datetime import datetime
from sqlalchemy import (
    Column, Integer, BigInteger, String, Float, Boolean, Text, DateTime, ForeignKey
)
from sqlalchemy.orm import relationship
from app.database.connection import Base
from app.utils.helper import get_current_time


class User(Base):
    """Model untuk tabel pengguna bot Telegram."""
    __tablename__ = "users"

    id = Column(Integer, primary_key=True, index=True)
    telegram_id = Column(BigInteger, unique=True, index=True, nullable=False)
    username = Column(String(255), nullable=True)
    full_name = Column(String(255), nullable=True)
    created_at = Column(DateTime, default=get_current_time)

    # Relasi ke tabel lain
    transactions = relationship("Transaction", back_populates="user", cascade="all, delete-orphan")
    budgets = relationship("Budget", back_populates="user", cascade="all, delete-orphan")
    reminders = relationship("Reminder", back_populates="user", cascade="all, delete-orphan")
    memories = relationship("AIMemory", back_populates="user", cascade="all, delete-orphan")


class Transaction(Base):
    """Model untuk tabel riwayat transaksi keuangan."""
    __tablename__ = "transactions"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    type = Column(String(20), nullable=False)  # "income" atau "expense"
    category = Column(String(100), nullable=False)
    amount = Column(Float, nullable=False)
    description = Column(String(500), nullable=True)
    receipt_path = Column(String(500), nullable=True)  # URL atau path nota di GDrive/lokal
    created_at = Column(DateTime, default=get_current_time, index=True)

    user = relationship("User", back_populates="transactions")


class Budget(Base):
    """Model untuk batas anggaran pengeluaran per kategori."""
    __tablename__ = "budgets"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    category = Column(String(100), nullable=False)
    limit_amount = Column(Float, nullable=False)

    user = relationship("User", back_populates="budgets")


class Reminder(Base):
    """Model untuk preferensi jadwal pengingat pencatatan transaksi."""
    __tablename__ = "reminders"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    reminder_time = Column(String(10), default="21:00")
    enabled = Column(Boolean, default=True)

    user = relationship("User", back_populates="reminders")


class AIMemory(Base):
    """Model untuk penyimpanan memori jangka panjang AI Assistant."""
    __tablename__ = "ai_memories"

    id = Column(Integer, primary_key=True, index=True)
    user_id = Column(Integer, ForeignKey("users.id", ondelete="CASCADE"), nullable=False, index=True)
    key = Column(String(100), nullable=False, index=True)
    value = Column(Text, nullable=False)

    user = relationship("User", back_populates="memories")
