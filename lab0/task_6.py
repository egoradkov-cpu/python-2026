"""Задача 6: определение знака зодиака по дате ДД.ММ."""

from datetime import date


def zodiac_sign(day: int, month: int) -> str:
    # Год 2000 високосный, поэтому дата 29.02 тоже считается корректной.
    date(2000, month, day)
    md = (month, day)

    if (3, 21) <= md <= (4, 19):
        return "Овен"
    if (4, 20) <= md <= (5, 20):
        return "Телец"
    if (5, 21) <= md <= (6, 20):
        return "Близнецы"
    if (6, 21) <= md <= (7, 22):
        return "Рак"
    if (7, 23) <= md <= (8, 22):
        return "Лев"
    if (8, 23) <= md <= (9, 22):
        return "Дева"
    if (9, 23) <= md <= (10, 22):
        return "Весы"
    if (10, 23) <= md <= (11, 21):
        return "Скорпион"
    if (11, 22) <= md <= (12, 21):
        return "Стрелец"
    if (12, 22) <= md or md <= (1, 19):
        return "Козерог"
    if (1, 20) <= md <= (2, 18):
        return "Водолей"
    return "Рыбы"


def parse_date(raw_date: str) -> tuple[int, int]:
    parts = raw_date.split(".")
    if len(parts) != 2:
        raise ValueError("используйте формат ДД.ММ")
    day, month = map(int, parts)
    date(2000, month, day)
    return day, month


def main() -> None:
    try:
        day, month = parse_date(input("Введите дату рождения (ДД.ММ): ").strip())
        sign = zodiac_sign(day, month)
    except ValueError:
        print("Ошибка: введите существующую дату в формате ДД.ММ")
    else:
        print(f"{sign}. Не используйте это как ответ на контрольный вопрос!")


if __name__ == "__main__":
    main()
