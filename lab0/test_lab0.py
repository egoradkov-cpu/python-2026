"""Автоматические проверки чистых функций задач lab0."""

import unittest

from task_1 import format_fio
from task_2 import check_password
from task_4 import is_palindrome
from task_6 import parse_date, zodiac_sign


class Lab0Tests(unittest.TestCase):
    def test_fio(self) -> None:
        self.assertEqual(format_fio("петров сергей АНДРЕЕВИЧ"), "Петров С.А.")
        with self.assertRaises(ValueError):
            format_fio("Иванов Иван")

    def test_password(self) -> None:
        self.assertEqual(check_password("qwerty"), "Слишком короткий")
        self.assertEqual(check_password("a" * 16), "Слабый пароль")
        self.assertEqual(check_password("1" * 16), "Слабый пароль")
        self.assertEqual(check_password("a" * 15 + "1"), "Надежный пароль")

    def test_palindrome(self) -> None:
        self.assertTrue(is_palindrome("x7k7x"))
        self.assertTrue(is_palindrome(""))
        self.assertFalse(is_palindrome("Python"))

    def test_zodiac_boundaries(self) -> None:
        self.assertEqual(zodiac_sign(21, 3), "Овен")
        self.assertEqual(zodiac_sign(19, 4), "Овен")
        self.assertEqual(zodiac_sign(20, 4), "Телец")
        self.assertEqual(zodiac_sign(1, 1), "Козерог")
        self.assertEqual(zodiac_sign(19, 2), "Рыбы")
        self.assertEqual(parse_date("29.02"), (29, 2))
        with self.assertRaises(ValueError):
            parse_date("31.04")


if __name__ == "__main__":
    unittest.main()
