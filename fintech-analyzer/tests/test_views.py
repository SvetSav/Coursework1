"""
Тесты для модуля views.py
"""
from typing import Any, Dict
from unittest.mock import Mock, patch

import pandas as pd
import pytest

from src.views import calculate_cards_info, events_page, get_top_transactions, main_page


@pytest.fixture
def sample_transactions_df() -> pd.DataFrame:
    """Фикстура с тестовыми данными транзакций.
    :return: DataFrame с тестовыми транзакциями
    """
    data = {
        'Дата операции': [
            pd.Timestamp('2021-12-31 16:44:00'),
            pd.Timestamp('2021-12-31 16:42:04'),
            pd.Timestamp('2021-12-30 19:06:39'),
        ],
        'Номер карты': ['*7197', '*7197', '*5091'],
        'Сумма операции': [-160.89, -64.0, -1.32],
        'Сумма платежа': [-160.89, -64.0, -1.32],
        'Категория': ['Супермаркеты', 'Супермаркеты', 'Каршеринг'],
        'Описание': ['Колхоз', 'Колхоз', 'Ситидрайв'],
        'Кэшбэк': [1.0, 1.0, 0.0]
    }
    return pd.DataFrame(data)


@pytest.fixture
def mock_settings() -> Dict[str, Any]:
    """Фикстура с моковыми настройками."""
    return {
        'user_currencies': ['USD', 'EUR'],
        'user_stocks': ['AAPL', 'AMZN']
    }


def test_calculate_cards_info(sample_transactions_df: pd.DataFrame) -> None:
    """Тест расчета информации по картам."""
    result = calculate_cards_info(sample_transactions_df)

    assert len(result) == 2  # Две карты

    # Находим карты
    card_7197 = next(card for card in result if card['last_digits'] == '7197')
    card_5091 = next(card for card in result if card['last_digits'] == '5091')

    # Проверяем карту 7197
    assert card_7197['total_spent'] == 224.89  # 160.89 + 64.0
    # Кэшбэк из фикстуры: 1.0 + 1.0 = 2.0 (не 2.25!)
    assert card_7197['cashback'] == pytest.approx(2.0, 0.01)

    # Проверяем карту 5091
    assert card_5091['total_spent'] == 1.32
    # Кэшбэк из фикстуры: 0.0
    assert card_5091['cashback'] == pytest.approx(0.0, 0.01)


def test_get_top_transactions(sample_transactions_df: pd.DataFrame) -> None:
    """Тест получения топ-транзакций."""
    result = get_top_transactions(sample_transactions_df, 2)

    assert len(result) == 2
    assert result[0]['amount'] == -160.89  # Самая большая сумма
    assert result[0]['category'] == 'Супермаркеты'


@patch('src.views.read_transactions_from_excel')
@patch('src.views.load_user_settings')
@patch('src.views.get_currency_rates')
@patch('src.views.get_stock_prices')
def test_main_page(
    mock_stock_prices: Mock,
    mock_currency_rates: Mock,
    mock_load_settings: Mock,
    mock_read_excel: Mock,
    sample_transactions_df: pd.DataFrame,
    mock_settings: Dict[str, Any]
) -> None:
    """Тест главной страницы."""
    # Настройка моков
    mock_read_excel.return_value = sample_transactions_df
    mock_load_settings.return_value = mock_settings
    mock_currency_rates.return_value = [
        {'currency': 'USD', 'rate': 75.0},
        {'currency': 'EUR', 'rate': 85.0}
    ]
    mock_stock_prices.return_value = [
        {'stock': 'AAPL', 'price': 150.0},
        {'stock': 'AMZN', 'price': 3000.0}
    ]

    # Вызов функции
    result = main_page("2021-12-31 15:00:00")

    # Проверки
    assert 'greeting' in result
    assert 'cards' in result
    assert 'top_transactions' in result
    assert 'currency_rates' in result
    assert 'stock_prices' in result
    assert result['greeting'] == 'Добрый день'


@patch('src.views.read_transactions_from_excel')
@patch('src.views.load_user_settings')
@patch('src.views.get_currency_rates')
@patch('src.views.get_stock_prices')
def test_events_page(
    mock_stock_prices: Mock,
    mock_currency_rates: Mock,
    mock_load_settings: Mock,
    mock_read_excel: Mock,
    sample_transactions_df: pd.DataFrame,
    mock_settings: Dict[str, Any]
) -> None:
    """Тест страницы событий."""
    # Настройка моков
    mock_read_excel.return_value = sample_transactions_df
    mock_load_settings.return_value = mock_settings
    mock_currency_rates.return_value = []
    mock_stock_prices.return_value = []

    # Вызов функции
    result = events_page("2021-12-31 17:00:00", "M")

    # Проверки
    assert 'expenses' in result
    assert 'income' in result
    assert 'currency_rates' in result
    assert 'stock_prices' in result

    assert result['expenses']['total_amount'] == 226
    # Нет поступлений в тестовых данных
    assert result['income']['total_amount'] == 0


def test_main_page_invalid_date() -> None:
    """Тест главной страницы с неверной датой."""
    result = main_page("invalid-date")
    assert 'error' in result


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
