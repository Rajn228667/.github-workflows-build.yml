"""Фоновая задача: проверяет курсы и шлёт уведомления."""
import logging

from aiogram import Bot

import db
import rates

log = logging.getLogger(__name__)


async def check_alerts(bot: Bot) -> None:
    pending = await db.get_pending_alerts()
    if not pending:
        return

    current = await rates.get_rates(force_refresh=True)
    if not current:
        log.warning("Курсы недоступны, пропускаю проверку алертов")
        return

    for alert_id, user_id, currency, direction, target in pending:
        rate = current.get(currency)
        if rate is None:
            continue
        triggered = (direction == "above" and rate >= target) or (
            direction == "below" and rate <= target
        )
        if not triggered:
            continue
        sign = "≥" if direction == "above" else "≤"
        try:
            await bot.send_message(
                user_id,
                f"🔔 <b>Алерт #{alert_id} сработал!</b>\n"
                f"{currency} = <b>{rate:.2f} ₸</b> ({sign} {target:.2f})",
            )
            await db.mark_alert_triggered(alert_id)
        except Exception as e:  # noqa: BLE001
            log.warning("Не смог отправить алерт %s: %s", alert_id, e)
