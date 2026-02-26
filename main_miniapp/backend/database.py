"""
БД SQLite: пользователи, баланс, покупки звёзд, заказы на оплату.
"""
import logging
from typing import Any

import aiosqlite

from config import DB_PATH, get_star_prices as _default_star_prices

logger = logging.getLogger(__name__)


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS star_prices (
                amount INTEGER NOT NULL,
                price REAL NOT NULL,
                PRIMARY KEY (amount)
            )
        """)
        async with db.execute("SELECT COUNT(*) FROM star_prices") as cur:
            (cnt,) = (await cur.fetchone()) or (0,)
        if cnt == 0:
            for t in _default_star_prices():
                await db.execute("INSERT INTO star_prices (amount, price) VALUES (?, ?)", (t["amount"], t["price"]))
        await db.execute("""
            CREATE TABLE IF NOT EXISTS users (
                user_id INTEGER PRIMARY KEY,
                username TEXT,
                full_name TEXT,
                registration_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS balance (
                user_id INTEGER PRIMARY KEY,
                amount REAL DEFAULT 0,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS stars_purchases (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                amount INTEGER NOT NULL,
                price REAL NOT NULL,
                total_price REAL NOT NULL,
                purchase_date TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                game_username TEXT,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS star_orders (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                order_id TEXT UNIQUE NOT NULL,
                user_id INTEGER NOT NULL,
                stars_amount INTEGER NOT NULL,
                price_per_unit REAL NOT NULL,
                total_price REAL NOT NULL,
                recipient_username TEXT NOT NULL,
                payment_method TEXT NOT NULL,
                external_order_id TEXT,
                status TEXT DEFAULT 'pending',
                created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
                completed_at TIMESTAMP,
                FOREIGN KEY (user_id) REFERENCES users(user_id)
            )
        """)
        await db.commit()
    logger.info("Database initialized: %s", DB_PATH)


async def ensure_user(user_id: int, username: str | None, full_name: str | None) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO users (user_id, username, full_name) VALUES (?, ?, ?)",
            (user_id, username or "", full_name or ""),
        )
        if username is not None or full_name is not None:
            await db.execute(
                "UPDATE users SET username = COALESCE(?, username), full_name = COALESCE(?, full_name) WHERE user_id = ?",
                (username or "", full_name or "", user_id),
            )
        await db.execute(
            "INSERT OR IGNORE INTO balance (user_id, amount) VALUES (?, 0)",
            (user_id,),
        )
        await db.commit()


async def get_user_profile(user_id: int) -> dict[str, Any] | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            "SELECT user_id, username, full_name, registration_date FROM users WHERE user_id = ?",
            (user_id,),
        ) as cur:
            row = await cur.fetchone()
        if not row:
            return None
        async with db.execute("SELECT amount FROM balance WHERE user_id = ?", (user_id,)) as cur:
            bal = await cur.fetchone()
        amount = float(bal["amount"]) if bal else 0.0
        return {
            "user_id": row["user_id"],
            "username": row["username"] or None,
            "full_name": row["full_name"] or None,
            "registration_date": row["registration_date"],
            "balance": amount,
        }


async def get_purchases(user_id: int, limit: int = 20) -> list[dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute(
            """
            SELECT id, user_id, amount, price, total_price, purchase_date, game_username
            FROM stars_purchases WHERE user_id = ?
            ORDER BY purchase_date DESC LIMIT ?
            """,
            (user_id, limit),
        ) as cur:
            rows = await cur.fetchall()
    return [
        {
            "id": r["id"],
            "user_id": r["user_id"],
            "amount": r["amount"],
            "price": r["price"],
            "total_price": r["total_price"],
            "purchase_date": r["purchase_date"],
            "game_username": r["game_username"],
        }
        for r in rows
    ]


async def create_star_order(
    order_id: str,
    user_id: int,
    stars_amount: int,
    price_per_unit: float,
    total_price: float,
    recipient_username: str,
    payment_method: str,
    external_order_id: str | None,
) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO star_orders
            (order_id, user_id, stars_amount, price_per_unit, total_price, recipient_username, payment_method, external_order_id, status)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, 'pending')
            """,
            (order_id, user_id, stars_amount, price_per_unit, total_price, recipient_username, payment_method, external_order_id),
        )
        await db.commit()


async def get_star_order_by_order_id(order_id: str) -> dict[str, Any] | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM star_orders WHERE order_id = ?", (order_id,)) as cur:
            row = await cur.fetchone()
    if not row:
        return None
    return {k: row[k] for k in row.keys()}


async def get_star_order_by_external_id(external_order_id: str) -> dict[str, Any] | None:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT * FROM star_orders WHERE external_order_id = ?", (external_order_id,)) as cur:
            row = await cur.fetchone()
    if not row:
        return None
    return {k: row[k] for k in row.keys()}


async def set_star_order_external_id(order_id: str, external_order_id: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE star_orders SET external_order_id = ? WHERE order_id = ?",
            (external_order_id, order_id),
        )
        await db.commit()


async def set_star_order_paid(order_id: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE star_orders SET status = 'paid' WHERE order_id = ? AND status = 'pending'",
            (order_id,),
        )
        await db.commit()


async def set_star_order_completed(order_id: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE star_orders SET status = 'completed', completed_at = CURRENT_TIMESTAMP WHERE order_id = ?",
            (order_id,),
        )
        await db.commit()


async def add_stars_purchase(
    user_id: int,
    amount: int,
    price: float,
    total_price: float,
    game_username: str | None,
) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "INSERT INTO stars_purchases (user_id, amount, price, total_price, game_username) VALUES (?, ?, ?, ?, ?)",
            (user_id, amount, price, total_price, game_username),
        )
        await db.commit()
    logger.info("Stars purchase saved: user_id=%s amount=%s total_price=%s", user_id, amount, total_price)


async def get_star_prices_from_db() -> list[dict[str, Any]]:
    async with aiosqlite.connect(DB_PATH) as db:
        db.row_factory = aiosqlite.Row
        async with db.execute("SELECT amount, price FROM star_prices ORDER BY amount") as cur:
            rows = await cur.fetchall()
    return [{"amount": row["amount"], "price": row["price"]} for row in rows]


async def set_star_prices_in_db(prices: list[dict[str, Any]]) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("DELETE FROM star_prices")
        for t in prices:
            await db.execute("INSERT INTO star_prices (amount, price) VALUES (?, ?)", (int(t["amount"]), float(t["price"])))
        await db.commit()
    logger.info("Star prices updated: %s tiers", len(prices))
