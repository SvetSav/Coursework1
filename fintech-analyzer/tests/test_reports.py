"""
Тесты для модуля reports.py
"""
import os
import sys

import pandas as pd
import pytest

from src.reports import spending_by_category, spending_by_weekday, spending_by_workday

sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'src'))


@pytest.fixture
def sample_transactions_df() -> pd.DataFrame:
    """Фикстура с тестовыми транзакциями за несколько месяцев."""
    data = {
        'Дата операции': [
            pd.Timestamp('2021-10-15 10:00:00'),
            pd.Timestamp('2021-11-20 12:00:00'),
            pd.Timestamp('2021-12-05 14:00:00'),
            pd.Timestamp('2021-12-10 16:00:00'),
            pd.Timestamp('2021-12-25 18:00:00'),
        ],
        'Сумма операции': [-100.0, -200.0, -150.0, -300.0, -250.0],
        'Категория': [
            'Супермаркеты',
            'Супермаркеты',
            'Супермаркеты',
            'Фастфуд',
            'Фастфуд'
        ],
        'Описание': ['Колхоз', 'Магнит', 'Колхоз', 'Mouse Tail', 'KFC']
    }
    return pd.DataFrame(data)


def test_spending_by_category(sample_transactions_df: pd.DataFrame) -> None:
    """Тест анализа трат по категории."""
    result = spending_by_category(sample_transactions_df, "Супермаркеты", "2021-12-31")

    assert not result.empty
    assert 'Месяц' in result.columns
    assert 'Сумма операции' in result.columns

    # Проверяем, что есть данные за 3 месяца
    assert len(result) == 3
    assert result['Сумма операции'].sum() == 450.0  # 100 + 200 + 150


def test_spending_by_weekday(sample_transactions_df: pd.DataFrame) -> None:
    """Тест анализа трат по дням недели."""
    result = spending_by_weekday(sample_transactions_df, "2021-12-31")

    assert not result.empty
    assert 'День недели' in result.columns
    assert 'Сумма операции' in result.columns
    assert len(result) == len(set(result['День недели']))


def test_spending_by_workday(sample_transactions_df: pd.DataFrame) -> None:
    """Тест анализа трат в рабочие/выходные дни."""
    result = spending_by_workday(sample_transactions_df, "2021-12-31")

    assert not result.empty
    assert 'Тип дня' in result.columns
    assert 'Сумма операции' in result.columns

    # Проверяем оба типа дней
    day_types = result['Тип дня'].tolist()
    assert 'Рабочий' in day_types
    assert 'Выходной' in day_types


def test_spending_by_category_no_data() -> None:
    """Тест анализа трат по категории без данных."""
    empty_df = pd.DataFrame(columns=['Дата операции', 'Сумма операции', 'Категория', 'Описание'])
    result = spending_by_category(empty_df, "Супермаркеты", "2021-12-31")

    assert result.empty


def test_spending_by_weekday_no_data() -> None:
    """Тест анализа трат по дням недели без данных."""
    empty_df = pd.DataFrame(columns=['Дата операции', 'Сумма операции', 'Категория', 'Описание'])
    result = spending_by_weekday(empty_df, "2021-12-31")

    assert result.empty


def test_spending_by_workday_no_data() -> None:
    """Тест анализа трат в рабочие/выходные дни без данных."""
    empty_df = pd.DataFrame(columns=['Дата операции', 'Сумма операции', 'Категория', 'Описание'])
    result = spending_by_workday(empty_df, "2021-12-31")

    assert result.empty


def test_spending_by_category_invalid_date() -> None:
    """Тест анализа трат по категории с неверной датой."""
    df = pd.DataFrame({
        'Дата операции': [pd.Timestamp('2021-12-01')],
        'Сумма операции': [-100.0],
        'Категория': ['Супермаркеты'],
        'Описание': ['Test']
    })

    result = spending_by_category(df, "Супермаркеты", "invalid-date")
    assert result.empty


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
