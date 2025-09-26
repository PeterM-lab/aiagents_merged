from __future__ import annotations
import os
import logging
import requests
from dotenv import load_dotenv
from telegram import Update
from telegram.ext import Application, MessageHandler, filters, ContextTypes

load_dotenv()
logging.basicConfig(level=logging.INFO, format="%(asctime)s %(levelname)s %(name)s: %(message)s")

TELEGA_TOKEN = os.getenv("TELEGA_TOKEN", "")
API_URL = os.getenv("API_URL", "http://127.0.0.1:8000")

async def handle_message(update: Update, context: ContextTypes.DEFAULT_TYPE) -> None:
    if not update.message or not update.message.text:
        return
    user_id = str(update.effective_user.id) if update.effective_user else "unknown"
    payload = {"channel": "telegram", "user_id": user_id, "text": update.message.text}
    try:
        r = requests.post(f"{API_URL}/v1/chat", json=payload, timeout=15)
        r.raise_for_status()
        data = r.json()
        parts = data.get("parts") or []
        text = parts[0] if parts else "Пустой ответ"
    except Exception as e:
        text = f"Ошибка: {e}"
    await update.message.reply_text(text)

def main() -> None:
    if not TELEGA_TOKEN:
        print("Укажите TELEGA_TOKEN в .env")
        return
    app = Application.builder().token(TELEGA_TOKEN).build()
    app.add_handler(MessageHandler(filters.TEXT & ~filters.COMMAND, handle_message))
    print("Бот запущен. Остановить: Ctrl+C")
    app.run_polling(allowed_updates=Update.ALL_TYPES)

if __name__ == "__main__":
    main()
