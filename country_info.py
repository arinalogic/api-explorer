# Модуль красивого вывода информации о стране.
# Главная точка входа — main.py, пункт меню «2 — Страна».
# Публичная функция для импорта: show_country_info(название).
# API: restcountries.com (страна) + OpenWeatherMap (погода в столице).
# Ключ погоды хранится в файле .env (см. .env.example).
#
# Запуск напрямую (python country_info.py) оставлен для удобства разработки.

import json
import os
import sys
from typing import Any

from colorama import Fore, Style, init
from http_client import get as http_get
from dotenv import load_dotenv

init(autoreset=True)

# Читаем секретный ключ из .env в папке проекта (файл не попадает в git).
load_dotenv()

if hasattr(sys.stdout, "reconfigure"):
    try:
        sys.stdout.reconfigure(encoding="utf-8")
    except (AttributeError, OSError, ValueError):
        pass

COUNTRIES_API_URL = "https://restcountries.com/v3.1/name/"
WEATHER_API_URL = "https://api.openweathermap.org/data/2.5/weather"


def safe_print(text: str) -> None:
    """Печатает строку; при ошибке кодировки заменяет непечатаемые символы."""
    try:
        print(text)
    except UnicodeEncodeError:
        encoding = sys.stdout.encoding or "utf-8"
        print(text.encode(encoding, errors="replace").decode(encoding))


def fetch_country_data(country_name: str) -> list[dict[str, Any]] | None:
    """Запрашивает у API список стран по названию."""
    url = f"{COUNTRIES_API_URL}{country_name}"

    response = http_get(url)
    if response is None:
        safe_print(f"{Fore.RED}Ошибка сети: не удалось выполнить запрос.")
        return None

    if response.status_code == 404:
        safe_print(f"{Fore.RED}Страна «{country_name}» не найдена. Проверьте написание.")
        return None

    if not response.ok:
        safe_print(f"{Fore.RED}Сервер вернул код {response.status_code}.")
        return None

    return parse_countries_list(response.text)


def parse_countries_list(raw_json: str) -> list[dict[str, Any]] | None:
    """Превращает сырой JSON (как из main.py) в список стран для форматирования."""
    try:
        data = json.loads(raw_json)
    except json.JSONDecodeError as error:
        safe_print(f"{Fore.RED}Не удалось разобрать JSON: {error}")
        return None

    if isinstance(data, list) and data:
        return data

    if isinstance(data, dict) and data.get("message"):
        safe_print(f"{Fore.RED}{data.get('message')}")
        return None

    safe_print(f"{Fore.RED}Неожиданный формат ответа: ожидался список стран.")
    return None


def _format_languages(languages: dict[str, str] | None) -> str:
    if not languages:
        return "—"
    return ", ".join(f"{code}: {name}" for code, name in languages.items())


def _format_currencies(currencies: dict[str, Any] | None) -> str:
    if not currencies:
        return "—"
    parts = []
    for code, info in currencies.items():
        if isinstance(info, dict):
            name = info.get("name", code)
            symbol = info.get("symbol", "")
            parts.append(f"{name} ({symbol})" if symbol else name)
        else:
            parts.append(code)
    return ", ".join(parts)


def _russian_name(country: dict[str, Any]) -> str | None:
    translations = country.get("translations") or {}
    russian = translations.get("rus") or {}
    return russian.get("common")


def fetch_weather_by_capital(city: str, country_code: str) -> dict[str, str] | None:
    """Запрашивает текущую погоду в столице через OpenWeatherMap.

    country_code (cca2) помогает API найти правильный город, например Belgrade,RS.
    Возвращает только нужные поля из блока main: main_temp, feels_like, humidity.
    """
    api_key = os.getenv("OPENWEATHER_API_KEY", "").strip()
    if not api_key:
        return None

    # Запрос к погодному API: город + код страны, градусы Цельсия.
    params = {
        "q": f"{city},{country_code}",
        "appid": api_key,
        "units": "metric",
        "lang": "ru",
    }

    response = http_get(WEATHER_API_URL, params=params)
    if response is None or not response.ok:
        return None

    # response.json() превращает текст ответа в словарь Python (как "коробка с полями").
    data = response.json()

    # В JSON погоды нужные нам значения лежат внутри объекта "main".
    main = data.get("main") or {}

    # main_temp  -> в JSON это main.temp (текущая температура).
    # feels_like -> в JSON это main.feels_like (ощущается как).
    # humidity   -> в JSON это main.humidity (влажность в процентах).
    main_temp = main.get("temp")
    feels_like = main.get("feels_like")
    humidity = main.get("humidity")

    if main_temp is None:
        return None

    return {
        "main_temp": f"{main_temp:.0f} °C",
        "feels_like": f"{feels_like:.0f} °C" if feels_like is not None else "—",
        "humidity": f"{humidity} %" if humidity is not None else "—",
    }


def _weather_status_message(country: dict[str, Any]) -> str | None:
    """Текст подсказки, если погоду показать не удалось (нет ключа, столицы или ответа API)."""
    if not os.getenv("OPENWEATHER_API_KEY", "").strip():
        return "Создайте файл .env с OPENWEATHER_API_KEY (см. .env.example)"

    capitals = country.get("capital") or []
    if not capitals:
        return "У страны нет данных о столице"

    return "Не удалось получить погоду для столицы"


def _collect_country_fields(country: dict[str, Any]) -> dict[str, Any]:
    """Собирает все поля карточки в один словарь для вывода в консоль."""
    name_block = country.get("name") or {}
    capitals = country.get("capital") or []
    borders = country.get("borders") or []
    latlng = country.get("latlng") or []
    flags_block = country.get("flags") or {}
    maps_block = country.get("maps") or {}
    population = country.get("population")
    area = country.get("area")

    return {
        "common_name": name_block.get("common", "—"),
        "official_name": name_block.get("official", "—"),
        "russian": _russian_name(country),
        "capital": ", ".join(capitals) if capitals else "—",
        "region": country.get("region", "—"),
        "subregion": country.get("subregion", "—"),
        "cca2": country.get("cca2", "—"),
        "cca3": country.get("cca3", "—"),
        "population": f"{population:,}".replace(",", " ") if population is not None else "—",
        "area": f"{area:,.0f}".replace(",", " ") if area is not None else "—",
        "languages": _format_languages(country.get("languages")),
        "currencies": _format_currencies(country.get("currencies")),
        "coordinates": f"{latlng[0]}, {latlng[1]}" if len(latlng) >= 2 else "—",
        "timezones": ", ".join(country.get("timezones") or []) or "—",
        "borders": ", ".join(borders) if borders else "нет сухопутных границ",
        "flag": country.get("flag", ""),
        "country_code": country.get("cca2", ""),
        "flag_png": flags_block.get("png") if isinstance(flags_block, dict) else None,
        "flag_svg": flags_block.get("svg") if isinstance(flags_block, dict) else None,
        "flag_description": flags_block.get("alt") if isinstance(flags_block, dict) else None,
        "google_maps": maps_block.get("googleMaps") if isinstance(maps_block, dict) else None,
        "open_street_maps": maps_block.get("openStreetMaps") if isinstance(maps_block, dict) else None,
    }


def _print_link_line(label: str, url: str | None) -> None:
    if url:
        safe_print(f"  {Fore.WHITE}{label}:{Style.RESET_ALL} {Fore.BLUE}{url}{Style.RESET_ALL}")
    else:
        safe_print(f"  {Fore.WHITE}{label}:{Style.RESET_ALL} —")


def print_country_card(country: dict[str, Any], index: int, total: int) -> None:
    """Цветная карточка страны в консоли."""
    info = _collect_country_fields(country)

    if total > 1:
        safe_print(f"\n{Style.BRIGHT}{Fore.CYAN}{'=' * 50}")
        safe_print(f"  Вариант {index} из {total}")
        safe_print(f"{'=' * 50}{Style.RESET_ALL}")
    else:
        safe_print(f"\n{Style.BRIGHT}{Fore.CYAN}{'=' * 50}")
        safe_print("  Информация о стране")
        safe_print(f"{'=' * 50}{Style.RESET_ALL}")

    title = f"{info['flag']}  {info['common_name']}" if info["flag"] else f"[{info['country_code']}]  {info['common_name']}"
    safe_print(f"{Fore.YELLOW}{title}{Style.RESET_ALL}")
    safe_print(f"{Fore.WHITE}Официальное название:{Style.RESET_ALL} {info['official_name']}")
    if info["russian"]:
        safe_print(f"{Fore.WHITE}По-русски:{Style.RESET_ALL} {Fore.GREEN}{info['russian']}")

    safe_print(f"\n{Fore.MAGENTA}{Style.BRIGHT}Основное{Style.RESET_ALL}")
    safe_print(f"  {Fore.WHITE}Столица:{Style.RESET_ALL} {Fore.GREEN}{info['capital']}")
    safe_print(f"  {Fore.WHITE}Регион:{Style.RESET_ALL} {info['region']}")
    safe_print(f"  {Fore.WHITE}Подрегион:{Style.RESET_ALL} {info['subregion']}")
    safe_print(f"  {Fore.WHITE}Код страны:{Style.RESET_ALL} {info['cca2']} / {info['cca3']}")

    # Второй запрос к API: погода в первой столице из списка capital.
    capitals = country.get("capital") or []
    country_code = country.get("cca2", "")
    weather = None
    if capitals and country_code and country_code != "—":
        weather = fetch_weather_by_capital(capitals[0], country_code)

    # Печатаем только три поля, которые мы заранее вытащили из JSON погоды.
    safe_print(f"\n{Fore.MAGENTA}{Style.BRIGHT}Погода в столице{Style.RESET_ALL}")
    if weather:
        safe_print(f"  {Fore.WHITE}main_temp:{Style.RESET_ALL} {Fore.GREEN}{weather['main_temp']}")
        safe_print(f"  {Fore.WHITE}feels_like:{Style.RESET_ALL} {weather['feels_like']}")
        safe_print(f"  {Fore.WHITE}humidity:{Style.RESET_ALL} {weather['humidity']}")
    else:
        hint = _weather_status_message(country)
        safe_print(f"  {Fore.YELLOW}{hint}{Style.RESET_ALL}")

    safe_print(f"\n{Fore.MAGENTA}{Style.BRIGHT}Население и территория{Style.RESET_ALL}")
    safe_print(f"  {Fore.WHITE}Население:{Style.RESET_ALL} {Fore.GREEN}{info['population']}")
    safe_print(f"  {Fore.WHITE}Площадь (км2):{Style.RESET_ALL} {Fore.GREEN}{info['area']}")

    safe_print(f"\n{Fore.MAGENTA}{Style.BRIGHT}Языки и деньги{Style.RESET_ALL}")
    safe_print(f"  {Fore.WHITE}Языки:{Style.RESET_ALL} {info['languages']}")
    safe_print(f"  {Fore.WHITE}Валюты:{Style.RESET_ALL} {info['currencies']}")

    safe_print(f"\n{Fore.MAGENTA}{Style.BRIGHT}География{Style.RESET_ALL}")
    safe_print(f"  {Fore.WHITE}Координаты:{Style.RESET_ALL} {info['coordinates']}")
    safe_print(f"  {Fore.WHITE}Часовые пояса:{Style.RESET_ALL} {info['timezones']}")
    safe_print(f"  {Fore.WHITE}Границы (коды):{Style.RESET_ALL} {info['borders']}")

    safe_print(f"\n{Fore.MAGENTA}{Style.BRIGHT}Карта и флаг{Style.RESET_ALL}")
    _print_link_line("Флаг (PNG)", info["flag_png"])
    _print_link_line("Флаг (SVG)", info["flag_svg"])
    if info["flag_description"]:
        safe_print(f"  {Fore.WHITE}Описание флага:{Style.RESET_ALL} {info['flag_description']}")
    _print_link_line("Google Карты", info["google_maps"])
    _print_link_line("OpenStreetMap", info["open_street_maps"])
    safe_print(f"{Fore.CYAN}{'-' * 50}{Style.RESET_ALL}")


def display_countries(countries: list[dict[str, Any]]) -> None:
    """Печатает карточку для каждой страны из списка API."""
    total = len(countries)
    for index, country in enumerate(countries, start=1):
        print_country_card(country, index, total)


def show_country_info(country_name: str) -> None:
    """Публичная функция модуля: показать красивую карточку по названию страны.

    Именно её импортирует main.py (пункт меню 2).
    Логика не дублируется: запрос к API и вывод — только здесь.
    """
    name = country_name.strip()
    if not name:
        safe_print(f"{Fore.RED}Название страны обязательно.")
        return

    # Шаг 1: запрос к REST Countries и разбор JSON в список словарей.
    countries = fetch_country_data(name)
    if countries is None:
        return

    # Шаг 2: цветной вывод карточки (включая погоду в столице).
    display_countries(countries)


def run_country_lookup() -> None:
    """Запуск модуля напрямую: спрашивает страну и вызывает show_country_info."""
    country_name = input("Введите страну: ").strip()
    show_country_info(country_name)


if __name__ == "__main__":
    run_country_lookup()
