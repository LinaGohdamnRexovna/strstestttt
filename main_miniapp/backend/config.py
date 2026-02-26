"""
Конфигурация из переменных окружения.
Секреты и настройки — только из .env (не коммитить .env).
"""
import json
import os
from typing import Any

from dotenv import load_dotenv

# .env лежит в main_miniapp/, backend запускается из main_miniapp/backend
_load_path = os.path.join(os.path.dirname(__file__), "..", ".env")
load_dotenv(_load_path)
load_dotenv()  # и из текущей директории


def _get_env(key: str, default: str | None = None) -> str | None:
    v = os.getenv(key)
    return v if (v is not None and v.strip() != "") else default


def get_admin_ids() -> list[int]:
    """Список Telegram user_id админов (доступ к админ-панели)."""
    raw = _get_env("ADMIN_IDS", "")
    if not raw:
        return []
    out: list[int] = []
    for s in raw.split(","):
        s = s.strip()
        if s.isdigit():
            out.append(int(s))
    return out


def get_star_prices() -> list[dict[str, Any]]:
    """
    Диапазоны цен на звёзды: [{"amount": 0, "price": 1.5}, {"amount": 500, "price": 1.5}, ...].
    amount — от какого количества звёзд действует цена; price — цена за штуку в RUB.
    """
    raw = _get_env("STAR_PRICES")
    if raw:
        try:
            data = json.loads(raw)
            if isinstance(data, list) and len(data) > 0:
                return data
        except json.JSONDecodeError:
            pass
    return [
        {"amount": 0, "price": 1.5},
        {"amount": 500, "price": 1.5},
        {"amount": 1000, "price": 1.49},
        {"amount": 5000, "price": 1.47},
        {"amount": 10000, "price": 1.46},
    ]


# Платёжка FreeKassa
FREEKASSA_SHOP_ID = _get_env("FREEKASSA_SHOP_ID", "")
FREEKASSA_API_KEY = _get_env("FREEKASSA_API_KEY", "")
FREEKASSA_SECRET_WORD2 = _get_env("FREEKASSA_SECRET_WORD2", "")

# БД (файл рядом с backend или в корне main_miniapp)
DB_PATH = os.getenv("DB_PATH") or os.path.join(os.path.dirname(__file__), "main_miniapp.db")

# CORS: через запятую, например "https://myapp.pages.dev,https://t.me". Пусто = разрешить все (для деплоя).
def get_cors_origins() -> list[str]:
    raw = _get_env("CORS_ORIGINS", "")
    if not raw or not raw.strip():
        return ["*"]
    return [o.strip() for o in raw.split(",") if o.strip()]
