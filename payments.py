"""Логика оплаты через Telegram Stars (XTR)."""
from aiogram import Bot
from aiogram.types import LabeledPrice

from config import PREMIUM_DAYS, PREMIUM_PRICE_STARS

PREMIUM_PAYLOAD = "premium_subscription_v1"


async def send_premium_invoice(bot: Bot, chat_id: int) -> None:
    """Отправляет счёт за премиум-подписку в Telegram Stars."""
    await bot.send_invoice(
        chat_id=chat_id,
        title="Premium-подписка KZ Currency Alerts",
        description=(
            f"Премиум на {PREMIUM_DAYS} дней:\n"
            "• Неограниченные алерты курса\n"
            "• Все валюты НБ РК\n"
            "• Приоритетные уведомления"
        ),
        payload=PREMIUM_PAYLOAD,
        provider_token="",  # для Stars пустой
        currency="XTR",
        prices=[LabeledPrice(label=f"Premium {PREMIUM_DAYS} дней", amount=PREMIUM_PRICE_STARS)],
    )
