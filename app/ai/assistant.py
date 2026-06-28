"""
Modul AI Engine utama dengan arsitektur abstrak.

Menyediakan antarmuka BaseAIEngine yang diimplementasikan oleh GeminiAIEngine.
Mudah diganti ke OpenAI atau Ollama sesuai preferensi di file .env.
"""

import json
import re
from abc import ABC, abstractmethod
from typing import Optional, Dict, Any
import google.generativeai as genai
from app.config.settings import settings
from app.ai.prompts import NLP_TRANSACTION_PROMPT, OCR_RECEIPT_PROMPT, FINANCIAL_ADVISOR_PROMPT


class BaseAIEngine(ABC):
    """Kelas abstrak dasar untuk mesin AI agar mudah diganti penyedianya."""
    
    @abstractmethod
    async def parse_nlp_transaction(self, text: str) -> Optional[Dict[str, Any]]:
        """Menganalisis kalimat alami menjadi kamus data transaksi."""
        pass
        
    @abstractmethod
    async def parse_ocr_receipt(self, ocr_text: str) -> Dict[str, Any]:
        """Menganalisis teks OCR menjadi informasi nominal dan barang nota."""
        pass
        
    @abstractmethod
    async def chat_with_advisor(self, user_message: str, financial_context: str, chat_memory: str) -> str:
        """Menghasilkan respons balasan obrolan dari asisten keuangan."""
        pass


class GeminiAIEngine(BaseAIEngine):
    """Implementasi AI Engine menggunakan Google Gemini API."""
    
    def __init__(self):
        if settings.GEMINI_API_KEY:
            genai.configure(api_key=settings.GEMINI_API_KEY)
        self.model_name = settings.AI_MODEL_NAME or "gemini-1.5-flash"
        
    def _get_model(self):
        """Mendapatkan model generatif Gemini."""
        return genai.GenerativeModel(self.model_name)
        
    def _clean_json_output(self, text: str) -> str:
        """Membersihkan pembungkus markdown ```json dari output LLM."""
        clean = text.strip()
        if clean.startswith("```json"):
            clean = clean[7:]
        elif clean.startswith("```"):
            clean = clean[3:]
        if clean.endswith("```"):
            clean = clean[:-3]
        return clean.strip()

    async def parse_nlp_transaction(self, text: str) -> Optional[Dict[str, Any]]:
        """Mengekstrak transaksi dari kalimat alami menggunakan Gemini."""
        if not settings.GEMINI_API_KEY:
            return None
            
        prompt = NLP_TRANSACTION_PROMPT.format(user_input=text)
        try:
            model = self._get_model()
            # Pemanggilan sync generate_content di dalam wrapper atau langsung
            response = model.generate_content(prompt)
            raw_json = self._clean_json_output(response.text)
            data = json.loads(raw_json)
            if data.get("is_transaction"):
                return data
            return None
        except Exception as e:
            print(f"[AI Engine] Gagal parsing NLP transaksi: {e}")
            return None

    async def parse_ocr_receipt(self, ocr_text: str) -> Dict[str, Any]:
        """Mengekstrak total dan barang nota dari hasil OCR menggunakan Gemini."""
        default_res = {"total_amount": 0, "category": "Belanja", "items": [], "summary_text": "Nota Belanja"}
        if not settings.GEMINI_API_KEY or not ocr_text.strip():
            return default_res
            
        prompt = OCR_RECEIPT_PROMPT.format(ocr_text=ocr_text)
        try:
            model = self._get_model()
            response = model.generate_content(prompt)
            raw_json = self._clean_json_output(response.text)
            data = json.loads(raw_json)
            return data
        except Exception as e:
            print(f"[AI Engine] Gagal parsing OCR receipt: {e}")
            return default_res

    async def chat_with_advisor(self, user_message: str, financial_context: str, chat_memory: str) -> str:
        """Berbicara dengan asisten keuangan pribadi Hiu Keuangan."""
        if not settings.GEMINI_API_KEY:
            return "⚠️ Maaf, API Key Gemini belum dikonfigurasi di server. Silakan hubungi admin bot."
            
        prompt = FINANCIAL_ADVISOR_PROMPT.format(
            financial_context=financial_context,
            chat_memory=chat_memory,
            user_message=user_message
        )
        try:
            model = self._get_model()
            response = model.generate_content(prompt)
            return response.text.strip()
        except Exception as e:
            print(f"[AI Engine] Gagal menghasilkan respons obrolan: {e}")
            return "🦈 Waduh, siripku sedang kram (terjadi kesalahan koneksi ke AI server). Coba lagi nanti ya!"


def get_ai_engine() -> BaseAIEngine:
    """Factory method untuk mendapatkan instansiasi AI Engine aktif."""
    # Saat ini mendukung Gemini. Mudah diperluas untuk OpenAI / Ollama.
    return GeminiAIEngine()


# Instansiasi global
ai_engine = get_ai_engine()
