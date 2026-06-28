"""
Skrip penyemaian data awal (Database Seeder) untuk testing.

Skrip ini membuat tabel dan memasukkan data sampel berupa pengguna,
beberapa transaksi pemasukan dan pengeluaran, serta batas anggaran.
"""

import asyncio
from datetime import datetime, timedelta
from app.database.connection import init_db, AsyncSessionLocal
from app.database.crud import get_or_create_user, create_transaction, set_budget
from app.utils.helper import get_current_time


async def seed_data():
    """Menjalankan proses penyemaian data ke database."""
    print("[Seed] Memulai inisialisasi dan penyemaian data database...")
    await init_db()
    
    async with AsyncSessionLocal() as session:
        # 1. Buat User dummy
        user = await get_or_create_user(
            session=session,
            telegram_id=123456789,
            username="juragan_hiu",
            full_name="Juragan Hiu Keuangan"
        )
        print(f"[Seed] Berhasil membuat user: {user.full_name} (ID: {user.id})")
        
        # 2. Buat Transaksi dummy bulan ini
        now = get_current_time()
        
        # Transaksi Pemasukan
        await create_transaction(
            session=session,
            user_id=user.id,
            tx_type="income",
            category="Gaji",
            amount=8500000.0,
            description="Gaji bulanan IT Consultant"
        )
        await create_transaction(
            session=session,
            user_id=user.id,
            tx_type="income",
            category="Freelance",
            amount=1500000.0,
            description="Proyek pembuatan website UMKM"
        )
        
        # Transaksi Pengeluaran
        await create_transaction(
            session=session,
            user_id=user.id,
            tx_type="expense",
            category="Food & Drink",
            amount=45000.0,
            description="Makan siang kopi & roti"
        )
        await create_transaction(
            session=session,
            user_id=user.id,
            tx_type="expense",
            category="Belanja",
            amount=350000.0,
            description="Belanja kemeja kerja"
        )
        await create_transaction(
            session=session,
            user_id=user.id,
            tx_type="expense",
            category="Transportasi",
            amount=120000.0,
            description="Isi bensin motor mingguan"
        )
        print("[Seed] Berhasil menambahkan 5 contoh transaksi (2 Income, 3 Expense).")
        
        # 3. Buat Anggaran dummy
        await set_budget(session, user_id=user.id, category="Food & Drink", limit_amount=1500000.0)
        await set_budget(session, user_id=user.id, category="Belanja", limit_amount=1000000.0)
        print("[Seed] Berhasil menetapkan batas anggaran bulanan.")
        
    print("[Seed] Penyemaian data selesai dengan sukses!")


if __name__ == "__main__":
    asyncio.run(seed_data())
