"""Точка входа. Запускает бота в режиме polling + планировщик."""
import asyncio
import logging

from aiogram import Bot, Dispatcher
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from apscheduler.schedulers.asyncio import AsyncIOScheduler

import db
import handlers
from config import ALERT_CHECK_MINUTES, BOT_TOKEN
from scheduler import check_alerts

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s [%(levelname)s] %(name)s: %(message)s",
)
log = logging.getLogger("bot")


async def main() -> None:
    await db.init_db()

    bot = Bot(
        token=BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher()
    dp.include_router(handlers.router)

    scheduler = AsyncIOScheduler(timezone="Asia/Almaty")
    scheduler.add_job(
        check_alerts,
        "interval",
        minutes=ALERT_CHECK_MINUTES,
        kwargs={"bot": bot},
        id="check_alerts",
        next_run_time=None,
    )
    scheduler.start()
    log.info("Scheduler started, checking alerts every %s min", ALERT_CHECK_MINUTES)

    log.info("Bot polling started")
    try:
        await dp.start_polling(bot)
    finally:
        scheduler.shutdown(wait=False)
        await bot.session.close()


if __name__ == "__main__":
    asyncio.run(main())
