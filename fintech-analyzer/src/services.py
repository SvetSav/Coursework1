"""
Модуль сервисов для анализа транзакций.
"""
import logging
import os
import re
import sys
from datetime import datetime
from typing import Any, Dict, List

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def profitable_cashback_categories(
        df: pd.DataFrame,
        year: int,
        month: int
) -> Dict[str, float]:
    """
    Анализ реального кешбэка по категориям.
    """
    try:
        # Фильтрация DataFrame
        filtered_df = df[
            (df['Дата операции'].dt.year == year) &
            (df['Дата операции'].dt.month == month) &
            (df['Сумма операции'] < 0)
        ]

        # Используем реальный кешбэк, если есть колонка
        if 'Кэшбэк' in filtered_df.columns:
            cashback_by_category = filtered_df.groupby('Категория')['Кэшбэк'].sum().to_dict()
        else:
            # Запасной вариант: 1% от суммы
            cashback_by_category = {}
            for category, group in filtered_df.groupby('Категория'):
                cashback_by_category[category] = round(abs(group['Сумма операции'].sum()) * 0.01, 2)

        return dict(sorted(cashback_by_category.items(), key=lambda x: x[1], reverse=True))

    except Exception as e:
        logger.error(f"Ошибка при анализе выгодных категорий: {e}")
        return {}


def investment_bank(
    month: str,
    transactions: List[Dict[str, Any]],
    limit: int
) -> float:
    """
    Расчет суммы для инвесткопилки через округление трат.

    Args:
        month: Месяц в формате 'YYYY-MM'
        transactions: Список словарей с транзакциями
        limit: Предел округления (10, 50, 100)

    Returns:
        Сумма для инвесткопилки
    """
    try:
        logger.info(f"Расчет инвесткопилки для {month} с лимитом {limit}")

        # Фильтрация транзакций по месяцу и расходам
        filtered_transactions = [
            t for t in transactions
            if t.get('Дата операции') and
            datetime.strptime(t['Дата операции'], '%d.%m.%Y %H:%M:%S').strftime('%Y-%m') == month and
            t.get('Сумма операции', 0) < 0
        ]

        # Расчет накоплений
        total_savings = 0
        for transaction in filtered_transactions:
            amount = abs(transaction.get('Сумма операции', 0))

            # Округление до ближайшего кратного limit
            rounded_amount = ((amount + limit - 1) // limit) * limit
            savings = rounded_amount - amount

            total_savings += savings

        logger.info(f"Итого для инвесткопилки: {total_savings:.2f}")
        return round(total_savings, 2)

    except Exception as e:
        logger.error(f"Ошибка при расчете инвесткопилки: {e}")
        return 0.0


def simple_search(
    query: str,
    transactions: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Простой поиск транзакций по запросу.

    Args:
        query: Строка для поиска
        transactions: Список словарей с транзакциями

    Returns:
        Список найденных транзакций
    """
    try:
        logger.info(f"Поиск транзакций по запросу: '{query}'")

        query_lower = query.lower()
        results = []

        for transaction in transactions:
            # Поиск в описании
            description = str(transaction.get('Описание', '')).lower()
            # Поиск в категории
            category = str(transaction.get('Категория', '')).lower()

            if query_lower in description or query_lower in category:
                results.append(transaction)

        logger.info(f"Найдено {len(results)} транзакций")
        return results

    except Exception as e:
        logger.error(f"Ошибка при поиске транзакций: {e}")
        return []


def search_phone_numbers(
    transactions: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Поиск транзакций с телефонными номерами в описании.

    Args:
        transactions: Список словарей с транзакциями

    Returns:
        Список транзакций с телефонными номерами
    """
    try:
        logger.info("Поиск транзакций с телефонными номерами")

        # Регулярное выражение для российских телефонных номеров
        phone_pattern = r'\+7\s?\d{3}\s?\d{3}[\s-]?\d{2}[\s-]?\d{2}'

        results = []
        for transaction in transactions:
            description = str(transaction.get('Описание', ''))
            if re.search(phone_pattern, description):
                results.append(transaction)

        logger.info(f"Найдено {len(results)} транзакций с телефонными номерами")
        return results

    except Exception as e:
        logger.error(f"Ошибка при поиске телефонных номеров: {e}")
        return []


def search_person_transfers(
    transactions: List[Dict[str, Any]]
) -> List[Dict[str, Any]]:
    """
    Поиск переводов физическим лицам.

    Args:
        transactions: Список словарей с транзакциями

    Returns:
        Список переводов физлицам
    """
    try:
        logger.info("Поиск переводов физическим лицам")

        # Регулярное выражение для имен с инициалами (Имя Ф.)
        name_pattern = r'^[А-Я][а-я]+\s[А-Я]\.$'

        results = []
        for transaction in transactions:
            category = str(transaction.get('Категория', ''))
            description = str(transaction.get('Описание', ''))

            # Проверка категории и паттерна имени
            if category == 'Переводы' and re.match(name_pattern, description.strip()):
                results.append(transaction)

        logger.info(f"Найдено {len(results)} переводов физлицам")
        return results

    except Exception as e:
        logger.error(f"Ошибка при поиске переводов физлицам: {e}")
        return []
