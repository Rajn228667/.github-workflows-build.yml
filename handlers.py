"""Хендлеры бота."""
import logging

from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.types import (
    Message,
    PreCheckoutQuery,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)

import db
import rates
from config import FREE_ALERT_LIMIT, PREMIUM_DAYS, PREMIUM_PRICE_STARS
from payments import PREMIUM_PAYLOAD, send_premium_invoice

log = logging.getLogger(__name__)
router = Router()


def main_menu_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="📈 Курсы НБ РК", callback_data="rates")],
            [InlineKeyboardButton(text="🔔 Мои алерты", callback_data="alerts")],
            [InlineKeyboardButton(text="⭐ Premium", callback_data="premium")],
        ]
    )


@router.message(CommandStart())
async def cmd_start(message: Message) -> None:
    if not message.from_user:
        return
    await db.upsert_user(message.from_user.id, message.from_user.username)
    text = (
        "👋 <b>Привет! Это KZ Currency Alerts.</b>\n\n"
        "Я слежу за курсами валют от Нацбанка РК и присылаю уведомления, "
        "когда курс достигает нужного значения.\n\n"
        "<b>Команды:</b>\n"
        "/rate — текущие курсы\n"
        "/convert 100 USD KZT — конвертер\n"
        "/alert USD &gt; 470 — поставить алерт\n"
        "/alerts — мои алерты\n"
        "/premium — снять лимиты\n"
    )
    await message.answer(text, reply_markup=main_menu_kb())


@router.message(Command("rate"))
async def cmd_rate(message: Message) -> None:
    data = await rates.get_rates()
    await message.answer(rates.format_main_rates(data))


@router.message(Command("convert"))
async def cmd_convert(message: Message) -> None:
    parts = (message.text or "").split()
    if len(parts) != 4:
        await message.answer("Формат: <code>/convert 100 USD KZT</code>")
        return
    try:
        amount = float(parts[1].replace(",", "."))
    except ValueError:
        await message.answer("Сумма должна быть числом.")
        return
    result = await rates.convert(amount, parts[2], parts[3])
    if result is None:
        await message.answer("Не знаю такую валюту. Используй коды: USD, EUR, RUB, KZT, CNY и т.д.")
        return
    await message.answer(
        f"<b>{amount:g} {parts[2].upper()} = {result:.2f} {parts[3].upper()}</b>"
    )


@router.message(Command("alert"))
async def cmd_alert(message: Message) -> None:
    if not message.from_user:
        return
    parts = (message.text or "").split()
    # Ожидаем: /alert USD > 470  либо  /alert USD < 460
    if len(parts) != 4 or parts[2] not in (">", "<"):
        await message.answer(
            "Формат: <code>/alert USD &gt; 470</code> или <code>/alert RUB &lt; 5.5</code>"
        )
        return
    currency = parts[1].upper()
    direction = "above" if parts[2] == ">" else "below"
    try:
        target = float(parts[3].replace(",", "."))
    except ValueError:
        await message.answer("Целевой курс должен быть числом.")
        return

    # Проверим что валюта существует
    data = await rates.get_rates()
    if currency != "KZT" and currency not in data:
        await message.answer(f"Валюта {currency} не найдена в курсах НБ РК.")
        return

    user_id = message.from_user.id
    is_prem = await db.is_premium(user_id)
    if not is_prem:
        active = await db.count_active_alerts(user_id)
        if active >= FREE_ALERT_LIMIT:
            await message.answer(
                f"⚠️ В бесплатной версии можно держать только <b>{FREE_ALERT_LIMIT}</b> активный алерт.\n"
                f"Оформи /premium чтобы снять лимит."
            )
            return

    alert_id = await db.add_alert(user_id, currency, direction, target)
    arrow = "выше" if direction == "above" else "ниже"
    await message.answer(
        f"✅ Алерт #{alert_id} создан.\nУведомлю когда {currency} станет {arrow} {target:.2f} ₸."
    )


@router.message(Command("alerts"))
async def cmd_alerts(message: Message) -> None:
    if not message.from_user:
        return
    items = await db.list_alerts(message.from_user.id)
    if not items:
        await message.answer("У тебя пока нет алертов. Создай: <code>/alert USD &gt; 470</code>")
        return
    lines = ["<b>Твои алерты:</b>"]
    for aid, cur, direction, target, triggered in items:
        status = "✅ сработал" if triggered else "⏳ ждёт"
        sign = ">" if direction == "above" else "<"
        lines.append(f"  #{aid}  {cur} {sign} {target:.2f} ₸  — {status}")
    lines.append("\nУдалить: <code>/delalert ID</code>")
    await message.answer("\n".join(lines))


@router.message(Command("delalert"))
async def cmd_delalert(message: Message) -> None:
    if not message.from_user:
        return
    parts = (message.text or "").split()
    if len(parts) != 2 or not parts[1].isdigit():
        await message.answer("Формат: <code>/delalert 5</code>")
        return
    ok = await db.delete_alert(message.from_user.id, int(parts[1]))
    await message.answer("Удалён." if ok else "Не нашёл такой алерт.")


@router.message(Command("premium"))
async def cmd_premium(message: Message, bot: Bot) -> None:
    if not message.from_user:
        return
    is_prem = await db.is_premium(message.from_user.id)
    if is_prem:
        await message.answer("✨ У тебя уже активен Premium. Спасибо за поддержку!")
        return
    await message.answer(
        f"⭐ <b>Premium-подписка</b>\n\n"
        f"• Неограниченные алерты\n"
        f"• Все валюты НБ РК\n"
        f"• {PREMIUM_DAYS} дней\n\n"
        f"Стоимость: <b>{PREMIUM_PRICE_STARS} ⭐</b>\n"
        f"Оплата через Telegram Stars (без карт, без документов)."
    )
    await send_premium_invoice(bot, message.chat.id)


# --- Платежи ---

@router.pre_checkout_query()
async def on_pre_checkout(pre_checkout: PreCheckoutQuery) -> None:
    # Подтверждаем все pre-checkout — реальное списание делает Telegram
    await pre_checkout.answer(ok=True)


@router.message(F.successful_payment)
async def on_successful_payment(message: Message) -> None:
    if not message.from_user or not message.successful_payment:
        return
    payment = message.successful_payment
    user_id = message.from_user.id

    if payment.invoice_payload == PREMIUM_PAYLOAD:
        until = await db.grant_premium(user_id, PREMIUM_DAYS)
        await db.record_payment(user_id, payment.total_amount, payment.invoice_payload)
        await message.answer(
            f"🎉 Premium активирован до <b>{until.strftime('%d.%m.%Y')}</b>!\n"
            f"Спасибо за поддержку. Теперь можно ставить любое количество алертов."
        )
        log.info("Premium granted to %s, %s stars", user_id, payment.total_amount)
    else:
        log.warning("Unknown payload: %s", payment.invoice_payload)


# --- Inline кнопки ---

@router.callback_query(F.data == "rates")
async def cb_rates(call) -> None:  # type: ignore[no-untyped-def]
    data = await rates.get_rates()
    await call.message.answer(rates.format_main_rates(data))
    await call.answer()


@router.callback_query(F.data == "alerts")
async def cb_alerts(call) -> None:  # type: ignore[no-untyped-def]
    items = await db.list_alerts(call.from_user.id)
    if not items:
        await call.message.answer(
            "У тебя пока нет алертов. Создай: <code>/alert USD &gt; 470</code>"
        )
    else:
        lines = ["<b>Твои алерты:</b>"]
        for aid, cur, direction, target, triggered in items:
            status = "✅" if triggered else "⏳"
            sign = ">" if direction == "above" else "<"
            lines.append(f"  #{aid}  {cur} {sign} {target:.2f} ₸  {status}")
        await call.message.answer("\n".join(lines))
    await call.answer()


@router.callback_query(F.data == "premium")
async def cb_premium(call, bot: Bot) -> None:  # type: ignore[no-untyped-def]
    if await db.is_premium(call.from_user.id):
        await call.message.answer("✨ Premium уже активен.")
    else:
        await send_premium_invoice(bot, call.message.chat.id)
    await call.answer()
