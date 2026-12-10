"""Проверки округления, StationStats, merge и всех версий решения."""

import subprocess
import sys
import tempfile
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from stats import StationStats, format_tenths, rounded_mean_tenths  # noqa: E402


class StatsTests(unittest.TestCase):
    def test_half_up(self) -> None:
        self.assertEqual(rounded_mean_tenths(25, 2), 13)   # 1.25 -> 1.3
        self.assertEqual(rounded_mean_tenths(-25, 2), -12)  # -1.25 -> -1.2
        self.assertEqual(format_tenths(-12), "-1.2")
        self.assertEqual(format_tenths(0), "0.0")

    def test_update_and_merge(self) -> None:
        first = StationStats(-12)
        first.update(13)
        second = StationStats(25)
        second.update(-25)
        first.merge(second)
        self.assertEqual(first.count, 4)
        self.assertEqual(first.min, -2.5)
        self.assertEqual(first.max, 2.5)
        self.assertEqual(first.mean, 0.25)

    def test_read_only_properties(self) -> None:
        stat = StationStats(10)
        with self.assertRaises(AttributeError):
            stat.mean = 20  # type: ignore[misc]


class VersionsTests(unittest.TestCase):
    def test_all_versions_match(self) -> None:
        content = "Minus;-1.2\nMinus;-1.3\nPlus;1.2\nPlus;1.3\nZürich;-0.0\n"
        expected = "Minus;-1.3;-1.2;-1.2\nPlus;1.2;1.3;1.3\nZürich;0.0;0.0;0.0\n"
        with tempfile.TemporaryDirectory() as directory:
            source = Path(directory) / "measurements.txt"
            source.write_text(content, encoding="utf-8")
            for version in ["v1-dict", "v2-class", "v3-slots", "v4-bytes", "v5-chunks"]:
                with self.subTest(version=version):
                    script = ROOT / "versions" / version / "main.py"
                    result = subprocess.run([sys.executable, str(script), str(source)],
                                            capture_output=True, text=True, check=True)
                    self.assertEqual(result.stdout, expected)

    def test_missing_file_is_clean_error(self) -> None:
        result = subprocess.run([sys.executable, str(ROOT / "main.py"), "/no/such/file"],
                                capture_output=True, text=True)
        self.assertNotEqual(result.returncode, 0)
        self.assertIn("Ошибка чтения файла", result.stderr)
        self.assertNotIn("Traceback", result.stderr)


if __name__ == "__main__":
    unittest.main()
