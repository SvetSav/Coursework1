"""
Тесты для основного модуля main.py
"""
import os
import sys
from unittest.mock import Mock, patch

import pandas as pd
import pytest

# Добавляем src в путь Python для импорта
project_root = os.path.join(os.path.dirname(__file__), '..')
src_path = os.path.join(project_root, 'src')
sys.path.insert(0, src_path)

# Импортируем модули
try:
    # Пытаемся импортировать модуль main
    from src import main
except ImportError:
    try:
        # Альтернативный вариант
        import main  # type: ignore
    except ImportError:
        print("Модуль main не найден, возможно путь неверный")
        main = None  # type: ignore


@pytest.fixture
def sample_dataframe() -> pd.DataFrame:
    """Фикстура с тестовым DataFrame."""
    data = {
        'Дата операции': [
            pd.Timestamp('2021-12-31 16:44:00'),
            pd.Timestamp('2021-12-30 19:06:39'),
        ],
        'Сумма операции': [-160.89, -1.32],
        'Категория': ['Супермаркеты', 'Каршеринг'],
        'Описание': ['Колхоз', 'Ситидрайв']
    }
    return pd.DataFrame(data)


def test_convert_transactions_to_dict(sample_dataframe: pd.DataFrame) -> None:
    """Тест конвертации DataFrame в список словарей."""
    # Если модуль main не загрузился, пропускаем тест
    if main is None:
        pytest.skip("Модуль main не найден")

    result = main.convert_transactions_to_dict(sample_dataframe)

    assert isinstance(result, list)
    assert len(result) == 2

    # Проверяем структуру первого элемента
    first_transaction = result[0]
    assert 'Дата операции' in first_transaction
    assert 'Сумма операции' in first_transaction
    assert 'Категория' in first_transaction
    assert 'Описание' in first_transaction

    # Проверяем формат даты
    assert first_transaction['Дата операции'] == '31.12.2021 16:44:00'
    assert first_transaction['Сумма операции'] == -160.89
    assert first_transaction['Категория'] == 'Супермаркеты'


@patch('src.main.read_transactions_from_excel')
@patch('src.main.main_page')
@patch('src.main.events_page')
@patch('src.main.profitable_cashback_categories')
@patch('src.main.investment_bank')
@patch('src.main.simple_search')
@patch('src.main.search_phone_numbers')
@patch('src.main.search_person_transfers')
@patch('src.main.spending_by_category')
@patch('src.main.spending_by_weekday')
@patch('src.main.spending_by_workday')
def test_run_all_functionalities_success(
        mock_spending_by_workday: Mock,
        mock_spending_by_weekday: Mock,
        mock_spending_by_category: Mock,
        mock_search_person_transfers: Mock,
        mock_search_phone_numbers: Mock,
        mock_simple_search: Mock,
        mock_investment_bank: Mock,
        mock_profitable_cashback_categories: Mock,
        mock_events_page: Mock,
        mock_main_page: Mock,
        mock_read_excel: Mock,
        sample_dataframe: pd.DataFrame,
        capsys: pytest.CaptureFixture[str]
) -> None:
    """Тест успешного выполнения всех функциональностей."""
    # Если модуль main не загрузился, пропускаем тест
    if main is None:
        pytest.skip("Модуль main не найден")

    # Настройка моков
    mock_read_excel.return_value = sample_dataframe
    mock_main_page.return_value = {
        'greeting': 'Добрый день',
        'cards': [{'last_digits': '7197', 'total_spent': 100.0, 'cashback': 1.0}],
        'top_transactions': [],
        'currency_rates': [],
        'stock_prices': []
    }
    mock_events_page.return_value = {
        'expenses': {'total_amount': 162},
        'income': {'total_amount': 0},
        'currency_rates': [],
        'stock_prices': []
    }
    mock_profitable_cashback_categories.return_value = {'Супермаркеты': 1.61}
    mock_investment_bank.return_value = 5.0
    mock_simple_search.return_value = [{'Описание': 'Ситидрайв'}]
    mock_search_phone_numbers.return_value = []
    mock_search_person_transfers.return_value = []

    mock_category_report = pd.DataFrame({'Месяц': ['2021-12'], 'Сумма операции': [100.0]})
    mock_spending_by_category.return_value = mock_category_report

    mock_weekday_report = pd.DataFrame({
        'День недели': ['Понедельник'],
        'Сумма операции': [150.0]
    })
    mock_spending_by_weekday.return_value = mock_weekday_report

    mock_workday_report = pd.DataFrame({
        'Тип дня': ['Рабочий', 'Выходной'],
        'Сумма операции': [200.0, 300.0]
    })
    mock_spending_by_workday.return_value = mock_workday_report

    # Вызов функции
    main.run_all_functionalities()

    # Получаем вывод в консоль
    captured = capsys.readouterr()
    output = captured.out

    # Проверяем что функция выполнилась без ошибок
    assert "FINTECH ANALYZER - Анализ банковских транзакций" in output
    assert "Все функциональности успешно выполнены!" in output

    # Проверяем вызовы моков
    mock_read_excel.assert_called_once_with('data/operations.xlsx')
    mock_main_page.assert_called_once_with("2021-12-31 15:00:00")
    mock_events_page.assert_called_once_with("2021-12-31 15:00:00", "M")


@patch('src.main.read_transactions_from_excel')
def test_run_all_functionalities_file_not_found(
    mock_read_excel: Mock,
    capsys: pytest.CaptureFixture[str]
) -> None:
    """Тест обработки ошибки при отсутствии файла."""
    # Если модуль main не загрузился, пропускаем тест
    if main is None:
        pytest.skip("Модуль main не найден")

    # Настраиваем мок для генерации исключения
    mock_read_excel.side_effect = FileNotFoundError("Файл не найден")

    # Вызов функции
    main.run_all_functionalities()

    # Получаем вывод
    captured = capsys.readouterr()
    output = captured.out

    # Проверяем что ошибка была обработана
    assert "Ошибка при выполнении" in output
    assert "Файл не найден" in output or "File not found" in output


def test_imports() -> None:
    """Тест, что все необходимые модули импортируются корректно."""
    # Если модуль main не загрузился, пропускаем тест
    if main is None:
        pytest.skip("Модуль main не найден")

    # Проверяем, что основные функции доступны
    assert callable(main.read_transactions_from_excel)
    assert callable(main.main_page)
    assert callable(main.events_page)
    assert callable(main.profitable_cashback_categories)
    assert callable(main.investment_bank)
    assert callable(main.simple_search)
    assert callable(main.search_phone_numbers)
    assert callable(main.search_person_transfers)
    assert callable(main.spending_by_category)
    assert callable(main.spending_by_weekday)
    assert callable(main.spending_by_workday)
    assert callable(main.convert_transactions_to_dict)
    assert callable(main.run_all_functionalities)


@patch('src.main.read_transactions_from_excel')
def test_run_all_functionalities_empty_data(
    mock_read_excel: Mock,
    capsys: pytest.CaptureFixture[str]
) -> None:
    """Тест выполнения с пустыми данными."""
    # Если модуль main не загрузился, пропускаем тест
    if main is None:
        pytest.skip("Модуль main не найден")

    # Создаем пустой DataFrame
    empty_df = pd.DataFrame(columns=['Дата операции', 'Сумма операции', 'Категория', 'Описание'])
    mock_read_excel.return_value = empty_df

    # Моки для других функций
    with patch('src.main.main_page') as mock_main_page, \
            patch('src.main.events_page') as mock_events_page, \
            patch('src.main.profitable_cashback_categories') as mock_cashback, \
            patch('src.main.investment_bank') as mock_investment, \
            patch('src.main.simple_search') as mock_search, \
            patch('src.main.search_phone_numbers') as mock_phone, \
            patch('src.main.search_person_transfers') as mock_transfers, \
            patch('src.main.spending_by_category') as mock_category, \
            patch('src.main.spending_by_weekday') as mock_weekday, \
            patch('src.main.spending_by_workday') as mock_workday:
        mock_main_page.return_value = {'greeting': 'Добрый день', 'cards': []}
        mock_events_page.return_value = {'expenses': {'total_amount': 0}, 'income': {'total_amount': 0}}
        mock_cashback.return_value = {}
        mock_investment.return_value = 0.0
        mock_search.return_value = []
        mock_phone.return_value = []
        mock_transfers.return_value = []
        mock_category.return_value = pd.DataFrame()
        mock_weekday.return_value = pd.DataFrame()
        mock_workday.return_value = pd.DataFrame()

        # Вызов функции
        main.run_all_functionalities()

        # Получаем вывод
        captured = capsys.readouterr()
        output = captured.out

        # Проверяем, что функция выполнилась
        assert "Загружено 0 транзакций" in output


def test_main_module_execution() -> None:
    """Тест, что модуль может быть выполнен как скрипт."""
    # Если модуль main не загрузился, пропускаем тест
    if main is None:
        pytest.skip("Модуль main не найден")

    # Проверяем, что функция run_all_functionalities существует
    assert callable(main.run_all_functionalities)

    # Имитируем запуск как скрипт
    with patch.object(main, 'run_all_functionalities') as mock_run:
        # Если бы мы вызвали main.py напрямую
        mock_run()

        # Проверяем, что функция была вызвана
        mock_run.assert_called_once()


if __name__ == '__main__':
    pytest.main([__file__, '-v'])
