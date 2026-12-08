from __future__ import annotations

from typing import Optional

import requests

from config.settings import get_settings


class TelegramError(RuntimeError):
    pass


def _get_bot_credentials() -> tuple[Optional[str], Optional[str]]:
    settings = get_settings("src/config.yaml")
    token = settings.env.TELEGRAM_BOT_TOKEN
    chat_id = settings.env.TELEGRAM_CHAT_ID
    return token, chat_id


def send_telegram_message(text: str, *, timeout: float = 5.0) -> None:
    token, chat_id = _get_bot_credentials()
    if not token or not chat_id:
        raise TelegramError("telegram token/chat_id not configured")
    url = f"https://api.telegram.org/bot{token}/sendMessage"
    payload = {
        "chat_id": chat_id,
        "text": text,
        "parse_mode": "HTML",
        "disable_web_page_preview": True,
    }
    try:
        resp = requests.post(url, json=payload, timeout=timeout)
    except Exception as e:
        raise TelegramError(f"failed to send telegram message: {e}") from e
    if not resp.ok:
        raise TelegramError(f"telegram HTTP {resp.status_code}: {resp.text[:200]}")
    data = resp.json()
    if not data.get("ok", False):
        raise TelegramError(f"telegram API error: {data}")


