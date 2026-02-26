"""
Отправка звёзд на Telegram username (Fragment/TON).
Этап 1: заглушка с логированием. Полная интеграция — позже (скопировать логику из -reference_for_miniapp/stars_purchase.py).
"""
import logging
from typing import Tuple

logger = logging.getLogger(__name__)


async def send_stars(recipient_username: str, quantity: int) -> Tuple[bool, str | None]:
    """
    Отправить quantity звёзд на recipient_username (без @).
    Возвращает (success, tx_hash_or_error).
    """
    # Заглушка: в проде здесь вызов Fragment API / TON (см. -reference_for_miniapp/stars_purchase.py)
    logger.info("send_stars stub: recipient=%s quantity=%s (not sent)", recipient_username, quantity)
    return True, "stub_ok"
