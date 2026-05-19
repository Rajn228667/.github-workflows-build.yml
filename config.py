"""Конфигурация бота. Все секреты — через переменные окружения."""
import os
from dotenv import load_dotenv

load_dotenv()

BOT_TOKEN: str = os.getenv("BOT_TOKEN", "")
PREMIUM_PRICE_STARS: int = int(os.getenv("PREMIUM_PRICE_STARS", "50"))
PREMIUM_DAYS: int = int(os.getenv("PREMIUM_DAYS", "30"))
DB_PATH: str = os.getenv("DB_PATH", "bot.db")
ALERT_CHECK_MINUTES: int = int(os.getenv("ALERT_CHECK_MINUTES", "15"))

# Лимиты для бесплатных пользователей
FREE_ALERT_LIMIT: int = 1

if not BOT_TOKEN:
    raise RuntimeError("BOT_TOKEN не задан. Скопируй .env.example в .env и заполни.")
