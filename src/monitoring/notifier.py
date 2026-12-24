import os
from pathlib import Path
import httpx
from dotenv import load_dotenv

ENV_PATH = Path("config/telegram.env")
if ENV_PATH.exists():
    load_dotenv(ENV_PATH)

class Notifier:
    def __init__(self, token: str | None = None, chat_id: str | None = None):
        self.token = token or os.getenv("TELEGRAM_BOT_TOKEN")
        self.chat_id = chat_id or os.getenv("TELEGRAM_CHAT_ID")
        self.enabled = bool(self.token and self.chat_id)
        if not self.enabled:
            return
        self._url = f"https://api.telegram.org/bot{self.token}/sendMessage"

    def send(self, text: str) -> bool:
        if not self.enabled:
            return False
        try:
            r = httpx.post(self._url, json={
                "chat_id": self.chat_id,
                "text": text,
                "parse_mode": "HTML",
            }, timeout=10.0)
            return r.status_code == 200
        except Exception:
            return False
