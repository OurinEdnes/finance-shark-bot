"""
Modul middleware Telegram Bot.

Menyediakan middleware asinkron untuk mendaftarkan pengguna baru secara otomatis
dan menyuntikkan sesi database (`db_session`) serta objek user (`db_user`)
ke dalam setiap penangan pesan (handler).
"""

from typing import Callable, Dict, Any, Awaitable
from aiogram import BaseMiddleware
from aiogram.types import TelegramObject, Message, CallbackQuery
from app.database.connection import AsyncSessionLocal
from app.database.crud import get_or_create_user


class DatabaseUserMiddleware(BaseMiddleware):
    """
    Middleware yang membuka koneksi database dan memastikan pengguna Telegram terdaftar
    sebelum pesan diproses oleh handler.
    """

    async def __call__(
        self,
        handler: Callable[[TelegramObject, Dict[str, Any]], Awaitable[Any]],
        event: TelegramObject,
        data: Dict[str, Any]
    ) -> Any:
        # Dapatkan info dari Message atau CallbackQuery
        tg_user = None
        if isinstance(event, (Message, CallbackQuery)) and event.from_user:
            tg_user = event.from_user
        elif hasattr(event, "from_user") and event.from_user:
            tg_user = event.from_user

        # Buka sesi database untuk event ini
        async with AsyncSessionLocal() as session:
            data["db_session"] = session
            
            if tg_user:
                # Daftarkan atau ambil user dari database
                db_user = await get_or_create_user(
                    session=session,
                    telegram_id=tg_user.id,
                    username=tg_user.username,
                    full_name=tg_user.full_name or tg_user.first_name
                )
                data["db_user"] = db_user
            else:
                data["db_user"] = None

            try:
                # Lanjutkan eksekusi ke handler berikutnya
                result = await handler(event, data)
                await session.commit()
                return result
            except Exception as e:
                await session.rollback()
                print(f"[Middleware] Error pada pemrosesan event: {e}")
                raise
