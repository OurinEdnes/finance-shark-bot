"""
Modul koneksi database menggunakan SQLAlchemy 2.0 Asynchronous.

Modul ini menginisialisasi engine database async dan pembuat sesi (sessionmaker).
Dirancang agar dapat bekerja dengan SQLite (development) maupun PostgreSQL (production).
"""

from contextlib import asynccontextmanager
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy.orm import declarative_base
from app.config.settings import settings

# Buat base kelas untuk semua model ORM
Base = declarative_base()

# Konfigurasi engine database
# Pada SQLite, kita perlu mengaktifkan check_same_thread=False
connect_args = {}
if "sqlite" in settings.DATABASE_URL:
    connect_args["check_same_thread"] = False

# Pastikan direktori penyimpanan lokal sudah dibuat
_ = settings.data_dir

engine = create_async_engine(
    settings.DATABASE_URL,
    echo=(settings.LOG_LEVEL == "DEBUG"),
    connect_args=connect_args,
    future=True
)

# Pembuat sesi database asinkron
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
    autoflush=False
)


async def init_db() -> None:
    """
    Membuat seluruh tabel database jika belum ada.
    Dipanggil saat aplikasi bot pertama kali dijalankan.
    """
    async with engine.begin() as conn:
        # Import model di sini agar terdaftar di metadata Base sebelum create_all dipanggil
        import app.database.models  # noqa: F401
        await conn.run_sync(Base.metadata.create_all)


@asynccontextmanager
async def get_db_session() -> AsyncSession:
    """
    Async context manager untuk mendapatkan sesi database yang aman.
    Otomatis melakukan rollback jika terjadi exception dan menutup sesi setelah selesai.
    
    Yields:
        AsyncSession: Sesi database aktif.
    """
    session = AsyncSessionLocal()
    try:
        yield session
        await session.commit()
    except Exception:
        await session.rollback()
        raise
    finally:
        await session.close()
