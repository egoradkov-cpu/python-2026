"""Задача 8: подбор случайного кода по подсказкам «Больше»/«Меньше»."""

import random


def play_game() -> None:
    secret = random.randint(1, 100)
    while True:
        raw_guess = input("Введите число от 1 до 100: ").strip()
        try:
            guess = int(raw_guess)
        except ValueError:
            print("Нужно ввести целое число.")
            continue

        if guess < secret:
            print("Больше")
        elif guess > secret:
            print("Меньше")
        else:
            print("Код подобран!")
            break


if __name__ == "__main__":
    play_game()
