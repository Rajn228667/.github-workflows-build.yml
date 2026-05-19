"""Получение курсов валют с сайта Национального Банка РК."""
import asyncio
import logging
import xml.etree.ElementTree as ET
from datetime import datetime
from typing import Dict, Optional

import aiohttp

log = logging.getLogger(__name__)

NBK_RATES_URL = "https://nationalbank.kz/rss/get_rates.cfm"
NBK_FALLBACK_URL = "https://nationalbank.kz/rss/rates_all.xml"

# Кэш курсов в памяти, чтобы не дёргать НБ РК на каждый запрос
_cache: Dict[str, float] = {}
_cache_ts: Optional[datetime] = None
_CACHE_TTL_SECONDS = 600  # 10 минут


async def _fetch_xml(session: aiohttp.ClientSession, url: str) -> Optional[str]:
    try:
        async with session.get(url, timeout=aiohttp.ClientTimeout(total=10)) as r:
            if r.status == 200:
                return await r.text()
            log.warning("НБ РК ответил %s на %s", r.status, url)
    except Exception as e:
        log.warning("Ошибка запроса к %s: %s", url, e)
    return None


def _parse_rates(xml_text: str) -> Dict[str, float]:
    """Парсит XML НБ РК. Возвращает словарь {код_валюты: курс_за_1_единицу_KZT}."""
    rates: Dict[str, float] = {}
    try:
        root = ET.fromstring(xml_text)
        for item in root.findall(".//item"):
            code_el = item.find("title")
            value_el = item.find("description")
            quant_el = item.find("quant")
            if code_el is None or value_el is None or not code_el.text or not value_el.text:
                continue
            code = code_el.text.strip().upper()
            try:
                value = float(value_el.text.strip().replace(",", "."))
            except ValueError:
                continue
            quant = 1
            if quant_el is not None and quant_el.text:
                try:
                    quant = int(quant_el.text.strip())
                except ValueError:
                    quant = 1
            if quant > 0:
                rates[code] = value / quant
    except ET.ParseError as e:
        log.error("Не удалось распарсить XML: %s", e)
    return rates


async def get_rates(force_refresh: bool = False) -> Dict[str, float]:
    """Возвращает курсы из кэша, при необходимости обновляет."""
    global _cache, _cache_ts
    now = datetime.utcnow()
    if (
        not force_refresh
        and _cache
        and _cache_ts
        and (now - _cache_ts).total_seconds() < _CACHE_TTL_SECONDS
    ):
        return _cache

    today = now.strftime("%d.%m.%Y")
    async with aiohttp.ClientSession() as session:
        for url in (f"{NBK_RATES_URL}?fdate={today}", NBK_FALLBACK_URL):
            xml = await _fetch_xml(session, url)
            if not xml:
                continue
            parsed = _parse_rates(xml)
            if parsed:
                _cache = parsed
                _cache_ts = now
                return _cache

    log.error("Не удалось получить курсы ни с одного источника")
    return _cache  # вернём старый кэш если есть


def format_main_rates(rates: Dict[str, float]) -> str:
    """Форматирует основные курсы для вывода в чат."""
    if not rates:
        return "Не удалось получить курсы. Попробуй позже."
    main = ["USD", "EUR", "RUB", "CNY", "GBP"]
    lines = ["<b>Курсы НБ РК сегодня:</b>"]
    for code in main:
        if code in rates:
            lines.append(f"  {code} → {rates[code]:.2f} ₸")
    return "\n".join(lines)


async def convert(amount: float, from_code: str, to_code: str) -> Optional[float]:
    """Конвертирует сумму. KZT поддерживается напрямую."""
    rates = await get_rates()
    if not rates:
        return None
    from_code = from_code.upper()
    to_code = to_code.upper()

    def to_kzt(amt: float, code: str) -> Optional[float]:
        if code == "KZT":
            return amt
        if code in rates:
            return amt * rates[code]
        return None

    def from_kzt(amt: float, code: str) -> Optional[float]:
        if code == "KZT":
            return amt
        if code in rates and rates[code] > 0:
            return amt / rates[code]
        return None

    in_kzt = to_kzt(amount, from_code)
    if in_kzt is None:
        return None
    return from_kzt(in_kzt, to_code)
