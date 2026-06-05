# Главное меню проекта API Explorer.
# Пункт 1 — сырой JSON, пункт 2 — красивая карточка (модуль country_info).

import json
from typing import Any

from country_info import show_country_info
from http_client import get as http_get, is_ok

# URL API для пункта меню «Случайная собака».
DOG_RANDOM_URL = "https://dog.ceo/api/breeds/image/random"


def parse_json_input(prompt: str) -> dict[str, Any]:
    """Читает JSON из консоли и возвращает словарь.

    Если пользователь нажал Enter, вернется пустой словарь.
    Если JSON некорректный, выводится подсказка и тоже возвращается {}.
    """
    raw = input(prompt).strip()
    if not raw:
        return {}

    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as error:
        print(f"Некорректный JSON: {error}")
        return {}

    if not isinstance(parsed, dict):
        print("JSON должен быть объектом, например: {\"key\": \"value\"}")
        return {}

    return parsed


def _print_response(response) -> None:
    """Печатает код ответа и тело (сырой текст от сервера)."""
    print(f"Код ответа: {response.status_code}")
    print("Тело ответа:")
    print(response.text)


def send_get_request(url: str | None = None) -> None:
    """Пункт 1: произвольный GET по URL — вывод сырого ответа без форматирования."""
    if url is None:
        url = input("Введите URL: ").strip()

    if not url:
        print("URL обязателен.")
        return

    headers = parse_json_input("Заголовки (JSON) или Enter: ")
    params = parse_json_input("Параметры запроса (JSON) или Enter: ")

    response = http_get(url, params=params or None, headers=headers or None)
    if response is None:
        print("Ошибка сети: не удалось выполнить запрос.")
        return

    _print_response(response)


def run_country_from_menu() -> None:
    """Пункт 2: спрашивает страну и передаёт её в модуль country_info.

    main.py не знает деталей карточки — только вызывает show_country_info().
    """
    country = input("Введите страну: ").strip()
    show_country_info(country)


def show_random_dog() -> None:
    """Пункт 3: случайное фото собаки с dog.ceo — выводим ссылку на картинку."""
    response = http_get(DOG_RANDOM_URL)
    if response is None:
        print("Ошибка сети: не удалось выполнить запрос.")
        return

    print(f"Код ответа: {response.status_code}")

    if not is_ok(response):
        print("Сервер вернул ошибку. Попробуйте позже.")
        return

    try:
        data = response.json()
    except json.JSONDecodeError:
        print("Не удалось разобрать JSON в ответе.")
        return

    # В ответе dog.ceo ссылка на картинку лежит в поле "message".
    if data.get("status") != "success":
        print("API вернул неожиданный статус.")
        return

    image_url = data.get("message")
    if not image_url:
        print("В ответе нет ссылки на изображение.")
        return

    print("Ссылка на изображение:")
    print(image_url)


def print_menu() -> None:
    """Русскоязычные подсказки главного меню."""
    print("\n=== Меню API Explorer ===")
    print("1 — GET по URL (сырой ответ)")
    print("2 — Страна (красивая карточка)")
    print("3 — Случайная собака")
    print("0 — Выход")


def main() -> None:
    """Главный цикл: показываем меню и обрабатываем выбор пользователя."""
    while True:
        print_menu()
        choice = input("Ваш выбор: ").strip()

        if choice == "1":
            send_get_request()
        elif choice == "2":
            run_country_from_menu()
        elif choice == "3":
            show_random_dog()
        elif choice == "0":
            print("До свидания!")
            break
        else:
            print("Неизвестный пункт. Введите 0, 1, 2 или 3.")


if __name__ == "__main__":
    main()
