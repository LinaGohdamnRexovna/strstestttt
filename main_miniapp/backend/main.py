"""
Telegram MINIAPP — backend (FastAPI).
Этап 1: БД, профиль, история покупок, расчёт цены звёзд, заказ и оплата (FreeKassa).
"""
import logging
import uuid
from contextlib import asynccontextmanager

from fastapi import FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from pydantic import BaseModel, Field

from config import get_admin_ids, get_cors_origins
from database import (
    add_stars_purchase,
    create_star_order,
    get_purchases,
    get_star_order_by_order_id,
    get_star_prices_from_db,
    get_user_profile,
    init_db,
    set_star_order_completed,
    set_star_order_external_id,
    set_star_order_paid,
    set_star_prices_in_db,
)
from payment import create_card_payment, create_sbp_payment, get_order_status, is_configured
from services.stars import send_stars

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(name)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    await init_db()
    yield
    # shutdown if needed


app = FastAPI(
    title="MINIAPP Stars Shop API",
    description="Backend для мини-приложения покупки Telegram Stars",
    version="0.1.0",
    lifespan=lifespan,
)

origins = get_cors_origins()
app.add_middleware(
    CORSMiddleware,
    allow_origins=origins,
    allow_credentials=origins != ["*"],
    allow_methods=["GET", "POST", "PUT", "OPTIONS"],
    allow_headers=["*"],
)


# --- Response/Request models ---


class ProfileResponse(BaseModel):
    user_id: int
    username: str | None
    full_name: str | None
    registration_date: str
    balance: float


class PurchaseItem(BaseModel):
    id: int
    user_id: int
    amount: int
    price: float
    total_price: float
    purchase_date: str
    game_username: str | None


class StarsPriceResponse(BaseModel):
    amount: int
    price_per_unit: float
    total_price: float


class CreateStarsOrderBody(BaseModel):
    user_id: int = Field(..., description="Telegram user id")
    username: str | None = Field(None, description="Username пользователя (для профиля)")
    full_name: str | None = Field(None, description="Full name (для профиля)")
    stars_amount: int = Field(..., ge=1, le=100000, description="Количество звёзд")
    recipient_username: str = Field(..., min_length=1, description="@username получателя (без @)")
    payment_method: str = Field(..., description="card или sbp")
    return_url: str = Field(..., description="URL возврата после оплаты")


class CreateStarsOrderResponse(BaseModel):
    order_id: str
    payment_url: str
    total_price: float


class OrderStatusResponse(BaseModel):
    order_id: str
    status: str  # pending | paid | completed | failed


# --- Helpers ---


def _price_for_amount(amount: int, tiers: list[dict]) -> float:
    """Цена за штуку по таблице диапазонов (последний подходящий tier)."""
    price = 0.0
    for t in sorted(tiers, key=lambda x: x["amount"], reverse=True):
        if amount >= t["amount"]:
            price = float(t["price"])
            break
    return price if price > 0 else float(tiers[0]["price"]) if tiers else 0.0


def _normalize_username(s: str) -> str:
    return s.lstrip("@").strip()


# --- Routes ---


@app.get("/health")
def health():
    return {"status": "ok"}


@app.get("/profile", response_model=ProfileResponse)
async def profile(
    user_id: int = Query(..., description="Telegram user id"),
    username: str | None = Query(None),
    full_name: str | None = Query(None),
):
    """Получить или создать профиль. Если передан username/full_name — обновить."""
    from database import ensure_user

    await ensure_user(user_id, username, full_name)
    profile_data = await get_user_profile(user_id)
    if not profile_data:
        raise HTTPException(status_code=404, detail="User not found")
    return ProfileResponse(**profile_data)


@app.get("/purchases", response_model=list[PurchaseItem])
async def purchases(
    user_id: int = Query(...),
    limit: int = Query(20, ge=1, le=100),
):
    """История покупок звёзд пользователя."""
    items = await get_purchases(user_id, limit=limit)
    return [PurchaseItem(**x) for x in items]


@app.get("/stars/price", response_model=StarsPriceResponse)
async def stars_price(amount: int = Query(..., ge=1, le=100000)):
    """Рассчитать цену за количество звёзд по текущим диапазонам."""
    tiers = await get_star_prices_from_db()
    price_per_unit = _price_for_amount(amount, tiers)
    total = round(price_per_unit * amount, 2)
    return StarsPriceResponse(amount=amount, price_per_unit=price_per_unit, total_price=total)


@app.get("/stars/prices")
async def stars_prices_list():
    """Список диапазонов цен (для админки и отображения)."""
    return {"prices": await get_star_prices_from_db()}


@app.post("/stars/order", response_model=CreateStarsOrderResponse)
async def create_stars_order(body: CreateStarsOrderBody):
    """Создать заказ на покупку звёзд. Без платежек — тестовый режим (payment_url пустой)."""
    if body.payment_method not in ("card", "sbp"):
        raise HTTPException(status_code=400, detail="payment_method must be 'card' or 'sbp'")

    from database import ensure_user

    await ensure_user(body.user_id, body.username, body.full_name)
    tiers = await get_star_prices_from_db()
    price_per_unit = _price_for_amount(body.stars_amount, tiers)
    total_price = round(price_per_unit * body.stars_amount, 2)
    recipient = _normalize_username(body.recipient_username)
    order_id = str(uuid.uuid4())
    email = f"{body.user_id}@telegram.org"
    description = f"Покупка {body.stars_amount} звёзд — {total_price} RUB"

    await create_star_order(
        order_id=order_id,
        user_id=body.user_id,
        stars_amount=body.stars_amount,
        price_per_unit=price_per_unit,
        total_price=total_price,
        recipient_username=recipient,
        payment_method=body.payment_method,
        external_order_id=None,
    )

    payment_url = ""
    if is_configured():
        if body.payment_method == "card":
            result = create_card_payment(
                amount=total_price,
                order_id=order_id,
                description=description,
                email=email,
                return_url=body.return_url,
            )
        else:
            result = create_sbp_payment(
                amount=total_price,
                order_id=order_id,
                description=description,
                email=email,
                return_url=body.return_url,
            )
        if result.get("success"):
            payment_url = result.get("payment_url") or ""
            fk_order_id = result.get("order_id")
            if fk_order_id:
                await set_star_order_external_id(order_id, str(fk_order_id))

    return CreateStarsOrderResponse(order_id=order_id, payment_url=payment_url, total_price=total_price)


@app.get("/stars/order/{order_id}/status", response_model=OrderStatusResponse)
async def get_stars_order_status(order_id: str):
    """Проверить статус заказа. При pending — опрашивает FreeKassa; при оплате — отправляет звёзды и помечает completed."""
    order = await get_star_order_by_order_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")

    status = order["status"]
    if status == "completed":
        return OrderStatusResponse(order_id=order_id, status="completed")
    if status == "failed":
        return OrderStatusResponse(order_id=order_id, status="failed")

    if status == "pending" and order.get("external_order_id"):
        check = get_order_status(order["external_order_id"])
        if check.get("paid"):
            await set_star_order_paid(order_id)
            status = "paid"

    if status == "paid":
        success, _ = await send_stars(order["recipient_username"], order["stars_amount"])
        if success:
            await add_stars_purchase(
                user_id=order["user_id"],
                amount=order["stars_amount"],
                price=order["price_per_unit"],
                total_price=order["total_price"],
                game_username=order["recipient_username"],
            )
            await set_star_order_completed(order_id)
            return OrderStatusResponse(order_id=order_id, status="completed")
        else:
            logger.error("send_stars failed for order_id=%s", order_id)

    return OrderStatusResponse(order_id=order_id, status=order["status"])


@app.get("/admin/ids")
def admin_ids():
    """Список Telegram ID админов (для проверки доступа в MINIAPP)."""
    return {"admin_ids": get_admin_ids()}


class AdminStarPricesBody(BaseModel):
    prices: list[dict[str, float]] = Field(..., description="[{ amount: 0, price: 1.5 }, ...]")


@app.put("/admin/stars/prices")
async def admin_update_star_prices(
    body: AdminStarPricesBody,
    user_id: int = Query(..., description="Telegram user id (проверка админа)"),
):
    """Обновить диапазоны цен за звёзды. Только для user_id из ADMIN_IDS."""
    if user_id not in get_admin_ids():
        raise HTTPException(status_code=403, detail="Forbidden")
    if not body.prices:
        raise HTTPException(status_code=400, detail="prices must be non-empty")
    await set_star_prices_in_db(body.prices)
    return {"prices": await get_star_prices_from_db()}


@app.post("/admin/orders/{order_id}/complete")
async def admin_complete_order(
    order_id: str,
    user_id: int = Query(..., description="Telegram user id (проверка админа)"),
):
    """Пометить заказ оплаченным и отправить звёзды (для теста без платежек). Только админ."""
    if user_id not in get_admin_ids():
        raise HTTPException(status_code=403, detail="Forbidden")
    order = await get_star_order_by_order_id(order_id)
    if not order:
        raise HTTPException(status_code=404, detail="Order not found")
    if order["status"] != "pending":
        return {"order_id": order_id, "status": order["status"]}
    await set_star_order_paid(order_id)
    success, _ = await send_stars(order["recipient_username"], order["stars_amount"])
    if success:
        await add_stars_purchase(
            user_id=order["user_id"],
            amount=order["stars_amount"],
            price=order["price_per_unit"],
            total_price=order["total_price"],
            game_username=order["recipient_username"],
        )
        await set_star_order_completed(order_id)
    return {"order_id": order_id, "status": "completed"}
