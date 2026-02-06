"""
Тесты для модуля services.py
"""
from typing import Any, Dict, List

import pandas as pd
import pytest

from src.services import (
    investment_bank,
    profitable_cashback_categories,
    search_person_transfers,
    search_phone_numbers,
    simple_search,
)


@pytest.fixture
def sample_transactions() -> List[Dict[str, Any]]:
    """Фикстура с тестовыми транзакциями."""
    return [
        {
            'Дата операции': '31.12.2021 16:44:00',
            'Сумма операции': -160.89,
            'Категория': 'Супермаркеты',
            'Описание': 'Колхоз'
        },
        {
            'Дата операции': '31.12.2021 16:42:04',
            'Сумма операции': -64.0,
            'Категория': 'Супермаркеты',
            'Описание': 'Колхоз'
        },
        {
            'Дата операции': '15.12.2021 10:00:00',
            'Сумма операции': -100.0,
            'Категория': 'Фастфуд',
            'Описание': 'Mouse Tail'
        },
        {
            'Дата операции': '30.12.2021 19:06:39',
            'Сумма операции': -1.32,
            'Категория': 'Каршеринг',
            'Описание': 'Ситидрайв'
        },
        {
            'Дата операции': '29.12.2021 16:22:08',
            'Сумма операции': 5046.0,
            'Категория': 'Пополнения',
            'Описание': 'Пополнение через Газпромбанк'
        },
        {
            'Дата операции': '18.11.2021 21:15:27',
            'Сумма операции': -200.0,
            'Категория': 'Мобильная связь',
            'Описание': 'Тинькофф Мобайл +7 995 555-55-55'
        },
        {
            'Дата операции': '29.09.2021 18:48:24',
            'Сумма операции': -100.0,
            'Категория': 'Переводы',
            'Описание': 'Валерий А.'
        }
    ]


def test_profitable_cashback_categories() -> None:
    """Тест анализа выгодных категорий кешбэка."""
    data = {
        'Дата операции': [
            '31.12.2021 16:44:00',
            '31.12.2021 16:42:04',
            '15.12.2021 10:00:00',
            '30.12.2021 19:06:39'
        ],
        'Сумма операции': [-160.89, -64.0, -100.0, -1.32],
        'Категория': ['Супермаркеты', 'Супермаркеты', 'Фастфуд', 'Каршеринг'],
        'Описание': ['Колхоз', 'Колхоз', 'Mouse Tail', 'Ситидрайв']
    }
    df = pd.DataFrame(data)
    df['Дата операции'] = pd.to_datetime(df['Дата операции'], format='%d.%m.%Y %H:%M:%S')

    result = profitable_cashback_categories(df, 2021, 12)

    assert len(result) == 3  # Супермаркеты, Фастфуд, Каршеринг
    assert 'Супермаркеты' in result
    # Супермаркеты: (160.89 + 64.0) * 0.01 = 2.2489 ≈ 2.25
    assert result['Супермаркеты'] == pytest.approx(2.25, 0.01)
    # Фастфуд: 100.0 * 0.01 = 1.0
    assert result['Фастфуд'] == pytest.approx(1.0, 0.01)


def test_investment_bank(sample_transactions: List[Dict[str, Any]]) -> None:
    """Тест расчета инвесткопилки."""
    result = investment_bank("2021-12", sample_transactions, 10)

    # Проверяем что функция возвращает число
    assert isinstance(result, float)
    assert result >= 0


def test_simple_search(sample_transactions: List[Dict[str, Any]]) -> None:
    """Тест простого поиска."""
    # Поиск по описанию
    result = simple_search("Колхоз", sample_transactions)
    assert len(result) == 2

    # Поиск по категории
    result = simple_search("Супермаркеты", sample_transactions)
    assert len(result) == 2

    # Поиск без результатов
    result = simple_search("Несуществующий запрос", sample_transactions)
    assert len(result) == 0


def test_search_phone_numbers(sample_transactions: List[Dict[str, Any]]) -> None:
    """Тест поиска телефонных номеров."""
    result = search_phone_numbers(sample_transactions)

    assert len(result) == 1
    assert '+7 995 555-55-55' in result[0]['Описание']


def test_search_person_transfers(sample_transactions: List[Dict[str, Any]]) -> None:
    """Тест поиска переводов физлицам."""
    result = search_person_transfers(sample_transactions)

    assert len(result) == 1
    assert result[0]['Описание'] == 'Валерий А.'
    assert result[0]['Категория'] == 'Переводы'


def test_profitable_cashback_categories_no_data() -> None:
    """Тест анализа выгодных категорий без данных."""
    result = profitable_cashback_categories(pd.DataFrame(), 2021, 12)
    assert result == {}


def test_investment_bank_no_transactions() -> None:
    """Тест инвесткопилки без транзакций."""
    result = investment_bank("2021-12", [], 10)
    assert result == 0.0


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
