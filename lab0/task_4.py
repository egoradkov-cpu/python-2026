"""Задача 4: проверка маркера на палиндром."""


def is_palindrome(text: str) -> bool:
    # Срез [::-1] создаёт строку с символами в обратном порядке.
    return text == text[::-1]


def main() -> None:
    marker = input("Введите маркер: ")
    if is_palindrome(marker):
        print("Палиндром — подозрительный маркер")
    else:
        print("Обычная строка")


if __name__ == "__main__":
    main()
