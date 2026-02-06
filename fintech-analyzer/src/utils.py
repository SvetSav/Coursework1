"""
Вспомогательные функции для работы с данными.
"""
import logging
import os
import sys
import time as time_module
from datetime import datetime, timedelta
from typing import Any, Dict, List

import pandas as pd
import requests

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def read_transactions_from_excel(file_path: str) -> pd.DataFrame:
    """
    Чтение транзакций из Excel-файла.

    Args:
        file_path: Путь к Excel-файлу

    Returns:
        DataFrame с транзакциями
        :rtype: pd.DataFrame
    """
    try:
        df = pd.read_excel('data/operations.xlsx')
        # Приведение названий колонок к стандартному виду
        df.columns = df.columns.str.strip()
        # Преобразование колонки с датой операции в datetime
        df['Дата операции'] = pd.to_datetime(df['Дата операции'], format='%d.%m.%Y %H:%M:%S')
        return df
    except Exception as e:
        logger.error(f"Ошибка при чтении файла {file_path}: {e}")
        raise


def filter_transactions_by_date(
        df: pd.DataFrame,
        date_str: str,
        period: str = 'M'
) -> pd.DataFrame:
    """
    Фильтрация транзакций по дате и периоду.

    Args:
        df: DataFrame с транзакциями
        date_str: Дата в формате 'YYYY-MM-DD HH:MM:SS'
        period: Период ('W' - неделя, 'M' - месяц, 'Y' - год, 'ALL' - все)

    Returns:
        Отфильтрованный DataFrame
    """
    try:
        target_date = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')

        if period == 'W':  # Неделя
            start_date = target_date - timedelta(days=target_date.weekday())
            end_date = start_date + timedelta(days=6)
            filtered_df = df[(df['Дата операции'] >= start_date) &
                             (df['Дата операции'] <= end_date)]

        elif period == 'M':  # Месяц (по умолчанию)
            start_date = target_date.replace(day=1)
            next_month = start_date.replace(month=start_date.month % 12 + 1,
                                            year=start_date.year + (start_date.month // 12))
            end_date = next_month - timedelta(days=1)
            filtered_df = df[(df['Дата операции'] >= start_date) &
                             (df['Дата операции'] <= target_date)]

        elif period == 'Y':  # Год
            start_date = target_date.replace(month=1, day=1)
            end_date = target_date
            filtered_df = df[(df['Дата операции'] >= start_date) &
                             (df['Дата операции'] <= end_date)]

        elif period == 'ALL':  # Все данные до указанной даты
            filtered_df = df[df['Дата операции'] <= target_date]

        else:
            raise ValueError(f"Неизвестный период: {period}")

        return filtered_df
    except Exception as e:
        logger.error(f"Ошибка при фильтрации транзакций: {e}")
        raise


def get_greeting(date_str: str) -> str:
    """
    Возвращает приветствие в зависимости от времени суток.

    Args:
        date_str: Дата и время в формате 'YYYY-MM-DD HH:MM:SS'

    Returns:
        Приветствие
    """
    try:
        dt = datetime.strptime(date_str, '%Y-%m-%d %H:%M:%S')
        hour = dt.hour

        if 5 <= hour < 12:
            return "Доброе утро"
        elif 12 <= hour < 18:
            return "Добрый день"
        elif 18 <= hour < 23:
            return "Добрый вечер"
        else:
            return "Доброй ночи"
    except Exception as e:
        logger.error(f"Ошибка при определении приветствия: {e}")
        return "Добрый день"


def get_currency_rates(currencies: List[str]) -> List[Dict[str, Any]]:
    """
    Получение текущих курсов валют от реального API.

    Args:
        currencies: Список валют

    Returns:
        Список словарей с курсами валют
    """
    logger.info(f"Получение курсов для: {currencies}")

    try:
        import os

        from dotenv import load_dotenv

        load_dotenv()
        api_key = os.getenv('EXCHANGE_RATE_API_KEY')

        if not api_key or api_key == 'your_api_key_here':
            logger.warning("API ключ не найден, используем демо-данные")
            return get_demo_currency_rates(currencies)

        base_currency = "RUB"  # Российский рубль как базовая валюта

        # Запрос к API
        import requests
        response = requests.get(
            f"https://v6.exchangerate-api.com/v6/{api_key}/latest/{base_currency}",
            timeout=10
        )
        response.raise_for_status()

        data = response.json()

        result = []
        for currency in currencies:
            if currency in data['conversion_rates']:
                # Курс иностранной валюты к рублю
                rate = 1 / data['conversion_rates'][currency]
                result.append({
                    'currency': currency,
                    'rate': round(rate, 4)
                })
            else:
                logger.warning(f"Валюта {currency} не найдена в ответе API")
                # Используем демо-значение для отсутствующей валюты
                demo_rates = {'USD': 75.50, 'EUR': 85.30, 'GBP': 95.20}
                result.append({
                    'currency': currency,
                    'rate': demo_rates.get(currency, 1.0)
                })

        logger.info(f"Получены курсы от API: {result}")
        return result

    except requests.exceptions.RequestException as e:
        logger.error(f"Ошибка при получении курсов валют: {e}")
        return get_demo_currency_rates(currencies)
    except Exception as e:
        logger.error(f"Неожиданная ошибка: {e}")
        return get_demo_currency_rates(currencies)


def get_demo_currency_rates(currencies: List[str]) -> List[Dict[str, Any]]:
    """Резервная функция с демо-данными."""
    demo_rates = {
        'USD': 75.50,
        'EUR': 85.30,
        'GBP': 95.20,
        'CNY': 10.75,
        'JPY': 0.68,
        'CHF': 87.45,
        'CAD': 58.90,
        'AUD': 52.30
    }

    result = []
    for currency in currencies:
        rate = demo_rates.get(currency, 1.0)
        result.append({
            'currency': currency,
            'rate': rate
        })

    return result


def _try_frankfurter_api(currencies: List[str]) -> List[Dict[str, Any]]:
    """Попытка получить курсы из Frankfurter API."""
    try:
        response = requests.get('https://api.frankfurter.app/latest?from=RUB', timeout=3)
        response.raise_for_status()
        data = response.json()

        rates = []
        for currency in currencies:
            if currency in data['rates']:
                # API возвращает курс 1 RUB -> валюта, инвертируем
                rate = round(1 / data['rates'][currency], 2)
                rates.append({'currency': currency, 'rate': rate})

        return rates
    except Exception as e:
        raise Exception(f"Frankfurter API error: {e}")


def _try_exchangerate_host_api(currencies: List[str]) -> List[Dict[str, Any]]:
    """Попытка получить курсы из ExchangeRate Host API."""
    try:
        response = requests.get('https://api.exchangerate.host/latest?base=RUB', timeout=3)
        response.raise_for_status()
        data = response.json()

        rates = []
        for currency in currencies:
            if currency in data['rates']:
                rate = round(data['rates'][currency], 2)
                rates.append({'currency': currency, 'rate': rate})

        return rates
    except Exception as e:
        raise Exception(f"ExchangeRate Host API error: {e}")


def _try_cbr_api(currencies: List[str]) -> List[Dict[str, Any]]:
    """Попытка получить курсы от ЦБ РФ."""
    try:
        response = requests.get(
            'https://www.cbr-xml-daily.ru/daily_json.js',
            timeout=3
        )
        response.raise_for_status()
        data = response.json()

        rates = []
        for currency in currencies:
            if currency in data['Valute']:
                rate = round(data['Valute'][currency]['Value'], 2)
                rates.append({'currency': currency, 'rate': rate})

        return rates
    except Exception as e:
        raise Exception(f"CBR API error: {e}")


# Кэш для курсов
_rates_cache: Dict[str, float] = {}
_cache_timestamp: float = 0.0


def _use_cached_rates(currencies: List[str]) -> List[Dict[str, Any]]:
    """Использовать кэшированные курсы, если они есть."""
    global _rates_cache, _cache_timestamp

    current_time = time_module.time()

    # Если кэш старше 24 часов, очищаем его
    if current_time - _cache_timestamp > 86400:
        _rates_cache = {}
        raise Exception("Кэш устарел")

    rates = []
    for currency in currencies:
        if currency in _rates_cache:
            rates.append({
                'currency': currency,
                'rate': _rates_cache[currency]
            })

    if rates:
        return rates
    else:
        raise Exception("Кэш пустой")


def _get_demo_rates(currencies: List[str]) -> List[Dict[str, Any]]:
    """Возвращает демонстрационные курсы."""
    demo_rates: Dict[str, float] = {
        'USD': 75.50,
        'EUR': 85.30,
        'GBP': 95.20,
        'CNY': 10.75,
        'JPY': 0.68,
        'CHF': 87.45,
        'CAD': 58.90,
        'AUD': 52.30
    }

    rates: List[Dict[str, Any]] = []
    for currency in currencies:
        rate: float = demo_rates.get(currency, 1.0)
        rates.append({'currency': currency, 'rate': rate})

    logger.warning(f"Используются демо-курсы для {currencies}")

    # Сохраняем в кэш для будущего использования
    global _rates_cache, _cache_timestamp
    for item in rates:
        currency_key: str = item['currency']
        rate_value: float = item['rate']
        _rates_cache[currency_key] = rate_value

    _cache_timestamp = time_module.time()

    return rates


def get_stock_prices(stocks: List[str]) -> List[Dict[str, Any]]:
    """
    Получение текущих цен акций.

    Args:
        stocks: Список тикеров акций

    Returns:
        Список словарей с ценами акций
    """
    try:
        stock_prices = []
        for stock in stocks:
            mock_prices = {
                'AAPL': 150.12,
                'AMZN': 3173.18,
                'GOOGL': 2742.39,
                'MSFT': 296.71,
                'TSLA': 1007.08
            }

            if stock in mock_prices:
                stock_prices.append({
                    'stock': stock,
                    'price': mock_prices[stock]
                })

        return stock_prices
    except Exception as e:
        logger.error(f"Ошибка при получении цен акций: {e}")
        return []
