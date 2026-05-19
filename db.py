"""SQLite-слой: пользователи, алерты, подписки."""
import logging
from datetime import datetime, timedelta
from typing import List, Optional, Tuple

import aiosqlite

from config import DB_PATH

log = logging.getLogger(__name__)


SCHEMA = """
CREATE TABLE IF NOT EXISTS users (
    user_id      INTEGER PRIMARY KEY,
    username     TEXT,
    premium_until TEXT,
    created_at   TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS alerts (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL,
    currency    TEXT NOT NULL,
    direction   TEXT NOT NULL,           -- 'above' | 'below'
    target_rate REAL NOT NULL,
    triggered   INTEGER NOT NULL DEFAULT 0,
    created_at  TEXT NOT NULL,
    FOREIGN KEY (user_id) REFERENCES users(user_id)
);

CREATE TABLE IF NOT EXISTS payments (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL,
    stars_amount INTEGER NOT NULL,
    payload      TEXT,
    paid_at      TEXT NOT NULL
);
"""


async def init_db() -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.executescript(SCHEMA)
        await db.commit()
    log.info("DB ready at %s", DB_PATH)


async def upsert_user(user_id: int, username: Optional[str]) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO users (user_id, username, created_at)
            VALUES (?, ?, ?)
            ON CONFLICT(user_id) DO UPDATE SET username = excluded.username
            """,
            (user_id, username, datetime.utcnow().isoformat()),
        )
        await db.commit()


async def is_premium(user_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT premium_until FROM users WHERE user_id = ?", (user_id,)
        )
        row = await cur.fetchone()
    if not row or not row[0]:
        return False
    try:
        return datetime.fromisoformat(row[0]) > datetime.utcnow()
    except ValueError:
        return False


async def grant_premium(user_id: int, days: int) -> datetime:
    new_until = datetime.utcnow() + timedelta(days=days)
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            "UPDATE users SET premium_until = ? WHERE user_id = ?",
            (new_until.isoformat(), user_id),
        )
        await db.commit()
    return new_until


async def add_alert(
    user_id: int, currency: str, direction: str, target_rate: float
) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            """
            INSERT INTO alerts (user_id, currency, direction, target_rate, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (
                user_id,
                currency.upper(),
                direction,
                target_rate,
                datetime.utcnow().isoformat(),
            ),
        )
        await db.commit()
        return cur.lastrowid or 0


async def count_active_alerts(user_id: int) -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT COUNT(*) FROM alerts WHERE user_id = ? AND triggered = 0",
            (user_id,),
        )
        row = await cur.fetchone()
    return int(row[0]) if row else 0


async def list_alerts(user_id: int) -> List[Tuple[int, str, str, float, int]]:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT id, currency, direction, target_rate, triggered FROM alerts "
            "WHERE user_id = ? ORDER BY id DESC",
            (user_id,),
        )
        return await cur.fetchall()  # type: ignore[return-value]


async def delete_alert(user_id: int, alert_id: int) -> bool:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "DELETE FROM alerts WHERE id = ? AND user_id = ?", (alert_id, user_id)
        )
        await db.commit()
        return cur.rowcount > 0


async def get_pending_alerts() -> List[Tuple[int, int, str, str, float]]:
    """Все ещё не сработавшие алерты для всех пользователей."""
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute(
            "SELECT id, user_id, currency, direction, target_rate "
            "FROM alerts WHERE triggered = 0"
        )
        return await cur.fetchall()  # type: ignore[return-value]


async def mark_alert_triggered(alert_id: int) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("UPDATE alerts SET triggered = 1 WHERE id = ?", (alert_id,))
        await db.commit()


async def record_payment(user_id: int, stars_amount: int, payload: str) -> None:
    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute(
            """
            INSERT INTO payments (user_id, stars_amount, payload, paid_at)
            VALUES (?, ?, ?, ?)
            """,
            (user_id, stars_amount, payload, datetime.utcnow().isoformat()),
        )
        await db.commit()


async def total_revenue_stars() -> int:
    async with aiosqlite.connect(DB_PATH) as db:
        cur = await db.execute("SELECT COALESCE(SUM(stars_amount), 0) FROM payments")
        row = await cur.fetchone()
    return int(row[0]) if row else 0
