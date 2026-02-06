"""
Модуль для генерации JSON-ответов для веб-страниц.
"""
import json
import logging
import os
import sys
from typing import Any, Dict, List

import pandas as pd

from src.utils import (
    filter_transactions_by_date,
    get_currency_rates,
    get_greeting,
    get_stock_prices,
    read_transactions_from_excel,
)

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)


def load_user_settings() -> Dict[str, Any]:
    """
    Загрузка пользовательских настроек из файла.

    Returns:
        Словарь с настройками
    """
    default_settings: Dict[str, Any] = {
        "user_currencies": ["USD", "EUR"],
        "user_stocks": ["AAPL", "AMZN", "GOOGL", "MSFT", "TSLA"]
    }

    try:
        with open('user_settings.json', 'r', encoding='utf-8') as f:
            settings = json.load(f)

        # Проверяем, что загруженные настройки имеют правильный тип
        if not isinstance(settings, dict):
            logger.warning("Файл user_settings.json содержит некорректные данные, используются настройки по умолчанию")
            return default_settings

        return settings
    except FileNotFoundError:
        logger.warning("Файл user_settings.json не найден, используются настройки по умолчанию")
        return default_settings
    except json.JSONDecodeError:
        logger.warning("Файл user_settings.json содержит некорректный JSON, используются настройки по умолчанию")
        return default_settings
    except Exception as e:
        logger.error(f"Ошибка при загрузке настроек: {e}")
        return default_settings


def calculate_cards_info(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Расчет информации по картам с использованием реального кешбэка из Excel.
    """
    try:
        expenses_df = df[df['Сумма операции'] < 0].copy()
        expenses_df['last_digits'] = expenses_df['Номер карты'].str.extract(r'\*(\d{4})')

        cards_info: List[Dict[str, Any]] = []
        for last_digits, group in expenses_df.groupby('last_digits'):
            total_spent = abs(group['Сумма операции'].sum())
            real_cashback = group['Кэшбэк'].sum() if 'Кэшбэк' in group.columns else 0

            cards_info.append({
                "last_digits": str(last_digits),
                "total_spent": round(float(total_spent), 2),
                "cashback": round(float(real_cashback), 2)
            })

        return cards_info
    except Exception as e:
        logger.error(f"Ошибка при расчете информации по картам: {e}")
        return []


def get_top_transactions(df: pd.DataFrame, top_n: int = 5) -> List[Dict[str, Any]]:
    """
    Получение топ-N транзакций по сумме платежа.

    Args:
        df: DataFrame с транзакциями
        top_n: Количество транзакций в топе

    Returns:
        Список словарей с топ-транзакциями
    """
    try:
        # Создаем копию для безопасной работы
        df_copy = df.copy()

        # Сортируем по абсолютному значению суммы
        df_copy['abs_amount'] = df_copy['Сумма платежа'].abs()
        top_df = df_copy.nlargest(top_n, 'abs_amount')

        top_transactions: List[Dict[str, Any]] = []
        for _, row in top_df.iterrows():
            top_transactions.append({
                "date": row['Дата операции'].strftime('%d.%m.%Y'),
                "amount": float(row['Сумма платежа']),
                "category": str(row['Категория']),
                "description": str(row['Описание'])
            })

        return top_transactions
    except Exception as e:
        logger.error(f"Ошибка при получении топ-транзакций: {e}")
        return []


def main_page(date_str: str) -> Dict[str, Any]:
    """
    Главная страница: возвращает JSON-ответ с данными.

    Args:
        date_str: Дата и время в формате 'YYYY-MM-DD HH:MM:SS'

    Returns:
        JSON-ответ для главной страницы
    """
    try:
        logger.info(f"Обработка запроса для главной страницы: {date_str}")

        # Загрузка транзакций
        df = read_transactions_from_excel('data/operations.xlsx')

        # Фильтрация транзакций
        filtered_df = filter_transactions_by_date(df, date_str, 'M')

        # Получение приветствия
        greeting = get_greeting(date_str)

        # Расчет информации по картам
        cards = calculate_cards_info(filtered_df)

        # Получение топ-транзакций
        top_transactions = get_top_transactions(filtered_df, 5)

        # Загрузка настроек и получение внешних данных
        settings = load_user_settings()
        currency_rates = get_currency_rates(settings.get('user_currencies', []))
        stock_prices = get_stock_prices(settings.get('user_stocks', []))

        # Формирование ответа
        response: Dict[str, Any] = {
            "greeting": greeting,
            "cards": cards,
            "top_transactions": top_transactions,
            "currency_rates": currency_rates,
            "stock_prices": stock_prices
        }

        logger.info("Главная страница: ответ успешно сформирован")
        return response

    except Exception as e:
        logger.error(f"Ошибка при формировании главной страницы: {e}")
        return {"error": str(e)}


def events_page(date_str: str, period: str = 'M') -> Dict[str, Any]:
    """
    Страница событий: возвращает JSON-ответ с анализом расходов и поступлений.

    Args:
        date_str: Дата и время в формате 'YYYY-MM-DD HH:MM:SS'
        period: Период ('W', 'M', 'Y', 'ALL')

    Returns:
        JSON-ответ для страницы событий
    """
    try:
        logger.info(f"Обработка запроса для страницы событий: {date_str}, период: {period}")

        # Загрузка транзакций
        df = read_transactions_from_excel('data/operations.xlsx')

        # Фильтрация транзакций
        filtered_df = filter_transactions_by_date(df, date_str, period)

        # Разделение на расходы и поступления
        expenses_df = filtered_df[filtered_df['Сумма операции'] < 0].copy()
        income_df = filtered_df[filtered_df['Сумма операции'] > 0].copy()

        # Расчет расходов
        expenses_total = abs(expenses_df['Сумма операции'].sum())

        # Основные категории расходов (топ-7)
        expenses_by_category = expenses_df.groupby('Категория')['Сумма операции'].apply(lambda x: abs(x.sum()))
        expenses_by_category = expenses_by_category.sort_values(ascending=False)

        main_expenses: List[Dict[str, Any]] = []
        other_sum = 0.0
        for i, (category, amount) in enumerate(expenses_by_category.items()):
            if i < 7:
                main_expenses.append({
                    "category": str(category),
                    "amount": int(round(float(amount), 0))
                })
            else:
                other_sum += amount

        if other_sum > 0:
            main_expenses.append({
                "category": "Остальное",
                "amount": int(round(other_sum, 0))
            })

        # Переводы и наличные
        transfers_cash_categories = ['Наличные', 'Переводы']
        transfers_cash: List[Dict[str, Any]] = []
        for category in transfers_cash_categories:
            if category in expenses_by_category.index:
                transfers_cash.append({
                    "category": category,
                    "amount": int(round(float(expenses_by_category[category]), 0))
                })

        # Расчет поступлений
        income_total = income_df['Сумма операции'].sum()

        # Основные категории поступлений
        income_by_category = income_df.groupby('Категория')['Сумма операции'].sum()
        income_by_category = income_by_category.sort_values(ascending=False)

        main_income: List[Dict[str, Any]] = []
        for category, amount in income_by_category.items():
            main_income.append({
                "category": str(category),
                "amount": int(round(float(amount), 0))
            })

        # Загрузка настроек и получение внешних данных
        settings = load_user_settings()
        currency_rates = get_currency_rates(settings.get('user_currencies', []))
        stock_prices = get_stock_prices(settings.get('user_stocks', []))

        # Формирование ответа
        response: Dict[str, Any] = {
            "expenses": {
                "total_amount": int(round(expenses_total, 0)),
                "main": main_expenses,
                "transfers_and_cash": transfers_cash
            },
            "income": {
                "total_amount": int(round(income_total, 0)),
                "main": main_income
            },
            "currency_rates": currency_rates,
            "stock_prices": stock_prices
        }

        logger.info("Страница событий: ответ успешно сформирован")
        return response

    except Exception as e:
        logger.error(f"Ошибка при формировании страницы событий: {e}")
        return {"error": str(e)}
