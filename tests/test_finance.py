"""
Modul pengujian unit (Unit Tests) untuk Finance Shark Bot.

Menguji logika validasi nominal angka, pemformat mata uang Rupiah,
dan operasi dasar database asinkron menggunakan pytest dan pytest-asyncio.
"""

import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.utils.validator import parse_amount, is_valid_category
from app.utils.formatter import format_rupiah, format_transaction_summary
from app.database.connection import Base
from app.database.crud import get_or_create_user, create_transaction, get_summary_by_period


# ==========================================
# 1. PENGUJIAN UNIT VALIDATOR & FORMATTER
# ==========================================

def test_parse_amount_basic():
    """Menguji ekstraksi nominal angka dari teks standar."""
    assert parse_amount("15000") == 15000.0
    assert parse_amount("Rp 25.000") == 25000.0
    assert parse_amount("IDR 100,000") == 100000.0


def test_parse_amount_abbreviations():
    """Menguji ekstraksi nominal dengan singkatan gaul ('k' dan 'jt')."""
    assert parse_amount("50k") == 50000.0
    assert parse_amount("2.5jt") == 2500000.0
    assert parse_amount("2,5juta") == 2500000.0


def test_parse_amount_invalid():
    """Menguji input yang tidak valid."""
    assert parse_amount("bukan angka") is None
    assert parse_amount("") is None
    assert parse_amount("-500") is None


def test_format_rupiah():
    """Menguji pemformatan angka ke format string mata uang Rupiah."""
    assert format_rupiah(15000) == "Rp 15.000"
    assert format_rupiah(2500000.6) == "Rp 2.500.001"
    assert format_rupiah(0) == "Rp 0"


def test_is_valid_category():
    """Menguji validasi nama kategori."""
    assert is_valid_category("Food & Drink") is True
    assert is_valid_category("A") is False
    assert is_valid_category("") is False


def test_format_transaction_summary():
    """Menguji tampilan teks kartu ringkasan keuangan."""
    summary = format_transaction_summary(5000000, 2000000)
    assert "Rp 5.000.000" in summary
    assert "Rp 2.000.000" in summary
    assert "📈 **Saldo Akhir:** `Rp 3.000.000`" in summary


# ==========================================
# 2. PENGUJIAN INTEGRASI DATABASE ASYNC
# ==========================================

@pytest_asyncio.fixture
async def test_db_session():
    """Fixture pytest untuk membuat database in-memory SQLite temporary untuk testing."""
    engine = create_async_engine("sqlite+aiosqlite:///:memory:", future=True)
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    session_maker = async_sessionmaker(bind=engine, class_=AsyncSession, expire_on_commit=False)
    async with session_maker() as session:
        yield session
        
    await engine.dispose()


@pytest.mark.asyncio
async def test_user_creation_and_transaction(test_db_session: AsyncSession):
    """Menguji pembuatan user baru dan pencatatan transaksi di database testing."""
    # 1. Buat user baru
    user = await get_or_create_user(
        session=test_db_session,
        telegram_id=999888777,
        username="test_shark",
        full_name="Tester Hiu"
    )
    assert user.id is not None
    assert user.telegram_id == 999888777

    # 2. Tambah transaksi Income & Expense
    await create_transaction(test_db_session, user.id, "income", "Gaji", 5000000.0, "Gaji Test")
    await create_transaction(test_db_session, user.id, "expense", "Makan", 150000.0, "Makan Test")

    # 3. Hitung ringkasan
    from datetime import datetime
    start_date = datetime(2020, 1, 1)
    end_date = datetime(2030, 1, 1)
    totals = await get_summary_by_period(test_db_session, user.id, start_date, end_date)

    assert totals["income"] == 5000000.0
    assert totals["expense"] == 150000.0
