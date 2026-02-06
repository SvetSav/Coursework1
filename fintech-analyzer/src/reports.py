"""
Модуль отчетов с декоратором для записи в файл.
"""
import json
import logging
import os
import sys
from datetime import datetime, timedelta
from functools import wraps
from typing import Any, Callable, Optional, TypeVar, cast

import pandas as pd

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Тип для обобщения
F = TypeVar('F', bound=Callable[..., Any])


def report_decorator(filename: Optional[str] = None) -> Callable[[F], F]:
    """
    Декоратор для записи результатов отчета в файл.

    Args:
        filename: Имя файла для сохранения (если None - генерируется автоматически)

    Returns:
        Декорированная функция
    """
    def decorator(func: F) -> F:
        @wraps(func)
        def wrapper(*args: Any, **kwargs: Any) -> Any:
            result = func(*args, **kwargs)

            # Генерация имени файла, если не указано
            if filename is None:
                timestamp = datetime.now().strftime('%Y%m%d_%H%M%S')
                report_filename = f"report_{func.__name__}_{timestamp}.json"
            else:
                report_filename = filename

            try:
                # Сохранение результата в файл
                if isinstance(result, pd.DataFrame):
                    # Конвертация DataFrame в словарь
                    report_data = result.to_dict(orient='records')
                else:
                    report_data = result

                with open(report_filename, 'w', encoding='utf-8') as f:
                    json.dump(report_data, f, ensure_ascii=False, indent=2)

                logger.info(f"Отчет сохранен в файл: {report_filename}")

            except Exception as e:
                logger.error(f"Ошибка при сохранении отчета: {e}")

            return result

        return cast(F, wrapper)  # Приведение типа для сохранения сигнатуры функции
    return decorator


@report_decorator()
def spending_by_category(
    transactions: pd.DataFrame,
    category: str,
    date: Optional[str] = None
) -> pd.DataFrame:
    """
    Анализ трат по категории за последние 3 месяца.

    Args:
        transactions: DataFrame с транзакциями
        category: Название категории
        date: Дата отсчета (если None - текущая дата)

    Returns:
        DataFrame с тратами по категории
    """
    try:
        logger.info(f"Анализ трат по категории '{category}'")

        # Определение даты отсчета
        if date is None:
            target_date = datetime.now()
        else:
            target_date = datetime.strptime(date, '%Y-%m-%d')

        # Расчет даты начала периода (3 месяца назад)
        start_date = target_date - timedelta(days=90)

        # Фильтрация транзакций
        filtered_df = transactions[
            (transactions['Дата операции'] >= start_date) &
            (transactions['Дата операции'] <= target_date) &
            (transactions['Категория'] == category) &
            (transactions['Сумма операции'] < 0)
        ].copy()

        # Преобразование сумм в абсолютные значения
        filtered_df['Сумма операции'] = filtered_df['Сумма операции'].abs()

        # Группировка по месяцам
        filtered_df['Месяц'] = filtered_df['Дата операции'].dt.strftime('%Y-%m')
        monthly_spending = filtered_df.groupby('Месяц')['Сумма операции'].sum().reset_index()

        logger.info(f"Найдено {len(filtered_df)} транзакций в категории '{category}'")
        return monthly_spending

    except Exception as e:
        logger.error(f"Ошибка при анализе трат по категории: {e}")
        return pd.DataFrame()


@report_decorator()
def spending_by_weekday(
    transactions: pd.DataFrame,
    date: Optional[str] = None
) -> pd.DataFrame:
    """
    Анализ средних трат по дням недели за последние 3 месяца.

    Args:
        transactions: DataFrame с транзакциями
        date: Дата отсчета (если None - текущая дата)

    Returns:
        DataFrame со средними тратами по дням недели
    """
    try:
        logger.info("Анализ трат по дням недели")

        # Определение даты отсчета
        if date is None:
            target_date = datetime.now()
        else:
            target_date = datetime.strptime(date, '%Y-%m-%d')

        # Расчет даты начала периода (3 месяца назад)
        start_date = target_date - timedelta(days=90)

        # Фильтрация транзакций (только расходы)
        filtered_df = transactions[
            (transactions['Дата операции'] >= start_date) &
            (transactions['Дата операции'] <= target_date) &
            (transactions['Сумма операции'] < 0)
        ].copy()

        # Преобразование сумм в абсолютные значения
        filtered_df['Сумма операции'] = filtered_df['Сумма операции'].abs()

        # Добавление дня недели
        days_of_week = ['Понедельник', 'Вторник', 'Среда', 'Четверг', 'Пятница', 'Суббота', 'Воскресенье']
        filtered_df['День недели'] = filtered_df['Дата операции'].dt.dayofweek
        filtered_df['День недели'] = filtered_df['День недели'].apply(lambda x: days_of_week[x])

        # Группировка по дням недели
        weekday_spending = filtered_df.groupby('День недели')['Сумма операции'].mean().reset_index()
        weekday_spending['Сумма операции'] = weekday_spending['Сумма операции'].round(2)

        # Сортировка по порядку дней недели
        weekday_order = {day: i for i, day in enumerate(days_of_week)}
        weekday_spending['order'] = weekday_spending['День недели'].map(weekday_order)
        weekday_spending = weekday_spending.sort_values('order').drop('order', axis=1)

        logger.info("Анализ трат по дням недели завершен")
        return weekday_spending

    except Exception as e:
        logger.error(f"Ошибка при анализе трат по дням недели: {e}")
        return pd.DataFrame()


@report_decorator()
def spending_by_workday(
    transactions: pd.DataFrame,
    date: Optional[str] = None
) -> pd.DataFrame:
    """
    Анализ средних трат в рабочие и выходные дни за последние 3 месяца.

    Args:
        transactions: DataFrame с транзакциями
        date: Дата отсчета (если None - текущая дата)

    Returns:
        DataFrame со средними тратами по типам дней
    """
    try:
        logger.info("Анализ трат в рабочие/выходные дни")

        # Определение даты отсчета
        if date is None:
            target_date = datetime.now()
        else:
            target_date = datetime.strptime(date, '%Y-%m-%d')

        # Расчет даты начала периода (3 месяца назад)
        start_date = target_date - timedelta(days=90)

        # Фильтрация транзакций (только расходы)
        filtered_df = transactions[
            (transactions['Дата операции'] >= start_date) &
            (transactions['Дата операции'] <= target_date) &
            (transactions['Сумма операции'] < 0)
        ].copy()

        # Преобразование сумм в абсолютные значения
        filtered_df['Сумма операции'] = filtered_df['Сумма операции'].abs()

        # Определение рабочих и выходных дней (5-6 - выходные)
        filtered_df['Тип дня'] = filtered_df['Дата операции'].dt.dayofweek.apply(
            lambda x: 'Выходной' if x >= 5 else 'Рабочий'
        )

        # Группировка по типу дня
        workday_spending = filtered_df.groupby('Тип дня')['Сумма операции'].mean().reset_index()
        workday_spending['Сумма операции'] = workday_spending['Сумма операции'].round(2)

        logger.info("Анализ трат по типам дней завершен")
        return workday_spending

    except Exception as e:
        logger.error(f"Ошибка при анализе трат по типам дней: {e}")
        return pd.DataFrame()
