"""
Основной модуль для запуска приложения.
"""
import os
import sys
from typing import Any, Dict, List

import pandas as pd

# Добавляем текущую директорию в путь для импорта
current_dir = os.path.dirname(__file__)
if current_dir not in sys.path:
    sys.path.insert(0, current_dir)

try:
    # Импортируем локальные модули с абсолютными путями
    from src.reports import spending_by_category, spending_by_weekday, spending_by_workday
    from src.services import (
        investment_bank,
        profitable_cashback_categories,
        search_person_transfers,
        search_phone_numbers,
        simple_search,
    )
    from src.utils import read_transactions_from_excel
    from src.views import events_page, main_page
    print("✅ Все модули успешно импортированы")
except ImportError as e:
    # Если не получилось с абсолютными путями, пробуем относительные
    try:
        from .reports import spending_by_category, spending_by_weekday, spending_by_workday
        from .services import (
            investment_bank,
            profitable_cashback_categories,
            search_person_transfers,
            search_phone_numbers,
            simple_search,
        )
        from .utils import read_transactions_from_excel
        from .views import events_page, main_page
        print("✅ Все модули успешно импортированы (относительные пути)")
    except ImportError:
        print(f"❌ Ошибка импорта: {e}")
        print("Проверьте, что все файлы существуют в папке src/")
        sys.exit(1)


def convert_transactions_to_dict(df: pd.DataFrame) -> List[Dict[str, Any]]:
    """
    Конвертация DataFrame с транзакциями в список словарей.

    Args:
        df: DataFrame с транзакциями

    Returns:
        Список словарей с транзакциями
    """
    transactions = []
    for _, row in df.iterrows():
        transaction = {
            'Дата операции': row['Дата операции'].strftime('%d.%m.%Y %H:%M:%S'),
            'Сумма операции': float(row['Сумма операции']),
            'Категория': str(row['Категория']),
            'Описание': str(row['Описание'])
        }
        transactions.append(transaction)
    return transactions


def run_all_functionalities() -> None:
    """
    Запуск всех реализованных функциональностей.
    """
    print("=" * 60)
    print("FINTECH ANALYZER - Анализ банковских транзакций")
    print("=" * 60)

    try:
        # 1. Загрузка данных
        print("\n1. Загрузка данных из Excel...")
        df = read_transactions_from_excel('data/operations.xlsx')
        transactions_list = convert_transactions_to_dict(df)
        print(f"   Загружено {len(df)} транзакций")

        # 2. Веб-страницы
        print("\n2. Генерация веб-страниц...")

        # Главная страница
        print("   • Главная страница:")
        main_page_result = main_page("2021-12-31 15:00:00")
        print(f"     Приветствие: {main_page_result.get('greeting', 'N/A')}")
        print(f"     Карт: {len(main_page_result.get('cards', []))}")

        # Страница событий
        print("   • Страница событий:")
        events_page_result = events_page("2021-12-31 15:00:00", "M")
        print(f"     Общие расходы: {events_page_result.get('expenses', {}).get('total_amount', 0)} руб.")
        print(f"     Общие поступления: {events_page_result.get('income', {}).get('total_amount', 0)} руб.")

        # 3. Сервисы
        print("\n3. Работа сервисов...")

        # Выгодные категории кешбэка
        print("   • Выгодные категории повышенного кешбэка:")
        cashback_categories = profitable_cashback_categories(df, 2021, 12)  # Передаем DataFrame
        print(f"     Категорий проанализировано: {len(cashback_categories)}")
        if cashback_categories:
            top_category = list(cashback_categories.items())[0]
            print(f"     Топ категория: {top_category[0]} - {top_category[1]} руб. кешбэка")

        # Инвесткопилка
        print("   • Инвесткопилка:")
        investment_result = investment_bank("2021-12", transactions_list, 10)
        print(f"     Сумма для накопления: {investment_result} руб.")

        # Простой поиск
        print("   • Простой поиск:")
        search_results = simple_search("Ситидрайв", transactions_list)
        print(f"     Найдено транзакций: {len(search_results)}")

        # Поиск по телефонным номерам
        print("   • Поиск по телефонным номерам:")
        phone_results = search_phone_numbers(transactions_list)
        print(f"     Найдено транзакций: {len(phone_results)}")

        # Поиск переводов физлицам
        print("   • Поиск переводов физлицам:")
        person_transfers = search_person_transfers(transactions_list)
        print(f"     Найдено переводов: {len(person_transfers)}")

        # 4. Отчеты
        print("\n4. Генерация отчетов...")

        # Траты по категории
        print("   • Траты по категории 'Супермаркеты':")
        category_report = spending_by_category(df, "Супермаркеты", "2021-12-31")
        if not category_report.empty:
            print(f"     Месяцев проанализировано: {len(category_report)}")

        # Траты по дням недели
        print("   • Траты по дням недели:")
        weekday_report = spending_by_weekday(df, "2021-12-31")
        if not weekday_report.empty:
            print(f"     Средняя трата в понедельник: {weekday_report.iloc[0]['Сумма операции']} руб.")

        # Траты в рабочие/выходные дни
        print("   • Траты в рабочие/выходные дни:")
        workday_report = spending_by_workday(df, "2021-12-31")
        if not workday_report.empty:
            for _, row in workday_report.iterrows():
                print(f"     {row['Тип дня']}: {row['Сумма операции']} руб.")

        print("\n" + "=" * 60)
        print("Все функциональности успешно выполнены!")
        print("=" * 60)

    except Exception as e:
        print(f"\nОшибка при выполнении: {e}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    run_all_functionalities()
