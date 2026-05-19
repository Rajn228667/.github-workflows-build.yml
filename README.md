# 💸 KZ Currency Alerts Bot

Telegram-бот, который шлёт уведомления когда курс валют (по данным **Нацбанка РК**) достигает нужного значения. Монетизация — через **Telegram Stars** (без ИП и банковских договоров).

## Что делает бот

- `/rate` — текущие курсы USD, EUR, RUB, CNY, GBP к тенге
- `/convert 100 USD KZT` — конвертер любых валют
- `/alert USD > 470` — поставить уведомление о курсе
- `/alerts` — список твоих алертов
- `/premium` — снять лимит на алерты (платёж в Telegram Stars)

## Как заработать на этом

1. **Telegram Stars** покупаются пользователями прямо в Telegram. С каждой подписки автор получает Stars на свой счёт.
2. Stars выводятся в **TON** через @BotFather → Bot Settings → Earnings.
3. TON меняется на USDT/тенге на бирже (Bybit, OKX, MEXC) или напрямую через P2P (Kaspi).
4. Прибыль = `(подписки × $0.65)` минус хостинг (~$0–5/мес на Railway/Fly.io).

**Точка безубыточности:** ~10 подписчиков в месяц. Реалистично если запостить бота в 2-3 KZ-чатах про финансы/трейдинг.

## Запуск локально

```bash
cp .env.example .env
# отредактируй .env — вставь BOT_TOKEN от @BotFather

python -m venv .venv
source .venv/bin/activate          # Windows: .venv\Scripts\activate
pip install -r requirements.txt

python bot.py
```

## Деплой на Railway (бесплатно)

1. Создай аккаунт на [railway.app](https://railway.app), привяжи GitHub.
2. **New Project → Deploy from GitHub** → выбери этот репо.
3. В **Variables** добавь `BOT_TOKEN` (значение из @BotFather).
4. Railway сам подхватит `requirements.txt` и `Procfile`. Готово.

Альтернатива: **Fly.io**, **Render**, **VPS за 5$/мес**, или твоя домашняя машина с `screen`/`systemd`.

## Получить токен бота

1. Открой [@BotFather](https://t.me/BotFather) в Telegram.
2. `/newbot` → задай имя → получи токен вида `123456789:AAH...`.
3. Положи его в `.env` как `BOT_TOKEN=...`.

## Получить выплаты Stars

1. У бота должно быть минимум **1000 Stars** на счету (~$13).
2. В @BotFather: бот → **Bot Settings → Payments → Stars Balance → Withdraw**.
3. Указываешь TON-кошелёк (например, Tonkeeper).
4. После задержки безопасности (~21 день для первого вывода) Stars приходят как TON.
5. Меняешь TON на нужную валюту.

## Архитектура

```
bot.py            — точка входа, polling + scheduler
handlers.py       — команды и колбэки
rates.py          — fetcher НБ РК + кэш
db.py             — SQLite (users, alerts, payments)
payments.py       — Telegram Stars инвойсы
scheduler.py      — фоновая проверка алертов
config.py         — env-конфиг
```

## Идеи для расширения (= больше денег)

- **Криптокурсы** (BTC/ETH/USDT) с CoinGecko API
- **Курсы коммерческих банков РК** (Halyk, Forte, Jusan) парсингом
- **Платная рассылка ежедневного дайджеста** (10 ⭐/мес)
- **Реферальная программа** (+7 дней Premium за приглашённого)
- **Канал-обвязка**: бот постит в публичный канал — там продаёшь рекламу

## Лицензия

MIT — делай что хочешь.
