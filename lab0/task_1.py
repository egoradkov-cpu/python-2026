"""Задача 1: преобразование ФИО в формат «Фамилия И.О.»."""


def format_fio(raw_fio: str) -> str:
    parts = raw_fio.split()
    if len(parts) != 3:
        raise ValueError("нужно ввести фамилию, имя и отчество через пробел")
    surname, name, patronymic = parts
    return f"{surname.capitalize()} {name[0].upper()}.{patronymic[0].upper()}."


def main() -> None:
    try:
        print(format_fio(input("Введите ФИО сотрудника: ")))
    except ValueError as error:
        print(f"Ошибка: {error}")


if __name__ == "__main__":
    main()
