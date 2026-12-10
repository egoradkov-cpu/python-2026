"""Задача 2: проверка пароля по правилам из условия."""


def check_password(password: str) -> str:
    # Сначала проверяем длину: у короткого пароля приоритет именно этой ошибки.
    if len(password) < 16:
        return "Слишком короткий"
    if password.isalpha() or password.isdigit():
        return "Слабый пароль"
    return "Надежный пароль"


def main() -> None:
    password = input("Введите пароль: ")
    print(check_password(password))


if __name__ == "__main__":
    main()
