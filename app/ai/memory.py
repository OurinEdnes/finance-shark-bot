"""
Modul manajemen memori percakapan AI berbasis database.

Mengelola riwayat obrolan pengguna agar AI Assistant memiliki konteks
kesinambungan percakapan dari waktu ke waktu.
"""

import json
from typing import List, Dict
from sqlalchemy.ext.asyncio import AsyncSession
from app.database.crud import save_ai_memory, get_ai_memories


MEMORY_KEY_CHAT_HISTORY = "chat_history"
MAX_HISTORY_MESSAGES = 10  # Simpan maksimal 10 pertukaran pesan terakhir


async def add_chat_history(session: AsyncSession, user_id: int, role: str, content: str) -> None:
    """
    Menambahkan pesan baru ke dalam riwayat obrolan user di database.
    
    Args:
        session (AsyncSession): Sesi database aktif.
        user_id (int): ID internal database pengguna.
        role (str): "user" atau "assistant".
        content (str): Isi teks pesan.
    """
    memories = await get_ai_memories(session, user_id)
    history_json = memories.get(MEMORY_KEY_CHAT_HISTORY, "[]")
    
    try:
        history: List[Dict[str, str]] = json.loads(history_json)
    except Exception:
        history = []
        
    history.append({"role": role, "content": content})
    
    # Batasi ukuran riwayat agar tidak meledakkan token LLM
    if len(history) > MAX_HISTORY_MESSAGES:
        history = history[-MAX_HISTORY_MESSAGES:]
        
    await save_ai_memory(session, user_id, MEMORY_KEY_CHAT_HISTORY, json.dumps(history))


async def get_formatted_chat_history(session: AsyncSession, user_id: int) -> str:
    """
    Mendapatkan string riwayat obrolan yang diformat untuk dimasukkan ke dalam prompt LLM.
    
    Args:
        session (AsyncSession): Sesi database aktif.
        user_id (int): ID internal database pengguna.
        
    Returns:
        str: Riwayat obrolan siap baca.
    """
    memories = await get_ai_memories(session, user_id)
    history_json = memories.get(MEMORY_KEY_CHAT_HISTORY, "[]")
    
    try:
        history: List[Dict[str, str]] = json.loads(history_json)
    except Exception:
        return "Belum ada obrolan sebelumnya."
        
    if not history:
        return "Belum ada obrolan sebelumnya."
        
    formatted_lines = []
    for msg in history:
        pengirim = "Pengguna" if msg.get("role") == "user" else "Finance Shark"
        formatted_lines.append(f"{pengirim}: {msg.get('content')}")
        
    return "\n".join(formatted_lines)
