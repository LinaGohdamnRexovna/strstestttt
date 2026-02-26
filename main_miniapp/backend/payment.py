"""
FreeKassa: создание заказа и проверка статуса (без aiogram).
"""
import hashlib
import hmac
import logging
import time
from typing import Any

import requests

from config import FREEKASSA_API_KEY, FREEKASSA_SECRET_WORD2, FREEKASSA_SHOP_ID

logger = logging.getLogger(__name__)
API_URL = "https://api.fk.life/v1"


def is_configured() -> bool:
    return bool(FREEKASSA_SHOP_ID and FREEKASSA_API_KEY and FREEKASSA_SECRET_WORD2)


def create_card_payment(
    amount: float,
    order_id: str,
    description: str,
    email: str,
    return_url: str,
    ip: str = "127.0.0.1",
) -> dict[str, Any]:
    """Создать платёж картой РФ (i=36). Возвращает { success, payment_url, order_id } или { success: False, error }."""
    payload = {
        "shopId": str(FREEKASSA_SHOP_ID),
        "orderId": order_id,
        "amount": f"{float(amount):.2f}",
        "currency": "RUB",
        "i": 36,
        "description": description[:500] if description else "",
        "nonce": str(int(time.time())),
        "email": email,
        "ip": ip,
        "returnUrl": return_url,
    }
    return _create_order(payload)


def create_sbp_payment(
    amount: float,
    order_id: str,
    description: str,
    email: str,
    return_url: str,
    ip: str = "127.0.0.1",
) -> dict[str, Any]:
    """Создать платёж СБП (i=44)."""
    payload = {
        "shopId": str(FREEKASSA_SHOP_ID),
        "orderId": order_id,
        "amount": f"{float(amount):.2f}",
        "currency": "RUB",
        "i": 44,
        "description": description[:500] if description else "",
        "nonce": str(int(time.time())),
        "email": email,
        "ip": ip,
        "returnUrl": return_url,
    }
    return _create_order(payload)


def _create_order(payload: dict[str, Any]) -> dict[str, Any]:
    signing = {k: v for k, v in payload.items() if v is not None and k != "signature"}
    sign_str = "|".join(str(v) for v in dict(sorted(signing.items())).values())
    payload["signature"] = hmac.new(
        FREEKASSA_API_KEY.encode(),
        sign_str.encode(),
        hashlib.sha256,
    ).hexdigest()
    try:
        r = requests.post(
            f"{API_URL}/orders/create",
            json=payload,
            headers={"Content-Type": "application/json", "X-Nonce": payload["nonce"]},
            timeout=15,
        )
        if r.status_code not in (200, 201):
            return {"success": False, "error": f"HTTP {r.status_code}: {r.text[:200]}"}
        data = r.json()
        if data.get("type") != "success":
            return {"success": False, "error": data.get("error", str(data))}
        payment_url = data.get("location") or (data.get("data") or {}).get("url")
        fk_order_id = data.get("orderId")
        return {
            "success": True,
            "payment_url": payment_url or "",
            "order_id": str(fk_order_id) if fk_order_id is not None else payload.get("orderId"),
        }
    except Exception as e:
        logger.exception("FreeKassa create_order: %s", e)
        return {"success": False, "error": str(e)}


def get_order_status(external_order_id: str) -> dict[str, Any]:
    """Проверить статус заказа в FreeKassa. status=1 — оплачен."""
    payload = {
        "shopId": FREEKASSA_SHOP_ID,
        "nonce": time.time_ns(),
        "orderId": int(external_order_id),
    }
    sign_str = "|".join(str(v) for v in dict(sorted(payload.items())).values())
    payload["signature"] = hmac.new(
        FREEKASSA_API_KEY.encode(),
        sign_str.encode(),
        hashlib.sha256,
    ).hexdigest()
    try:
        r = requests.post(f"{API_URL}/orders", json=payload, headers={"Content-Type": "application/json"}, timeout=10)
        if r.status_code != 200:
            return {"success": False, "paid": False, "error": r.text[:200]}
        body = r.json()
        orders = body.get("orders") or []
        if not orders:
            return {"success": True, "paid": False}
        last = orders[-1]
        paid = last.get("status") == 1
        return {"success": True, "paid": paid, "raw": last}
    except Exception as e:
        logger.exception("FreeKassa get_order_status: %s", e)
        return {"success": False, "paid": False, "error": str(e)}
