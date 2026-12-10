"""Версия 1: текстовое чтение, float и статистика в словарях/списках."""

import sys
from pathlib import Path


def format_tenths(value: int) -> str:
    sign = "-" if value < 0 else ""
    absolute = abs(value)
    return f"{sign}{absolute // 10}.{absolute % 10}"


def rounded_mean_tenths(total: int, count: int) -> int:
    return (2 * total + count) // (2 * count)


def collect_stats(path: Path) -> dict[str, list[int]]:
    """В списке хранятся [min, max, сумма, количество] в десятых градуса."""
    stations: dict[str, list[int]] = {}
    with path.open(encoding="utf-8") as file:
        for line in file:
            name, raw_temperature = line.rstrip("\n").split(";")
            value = round(float(raw_temperature) * 10)
            if name not in stations:
                stations[name] = [value, value, value, 1]
            else:
                stat = stations[name]
                stat[0] = min(stat[0], value)
                stat[1] = max(stat[1], value)
                stat[2] += value
                stat[3] += 1
    return stations


def main() -> int:
    if len(sys.argv) != 2:
        print("Использование: python main.py <файл измерений>", file=sys.stderr)
        return 2
    try:
        stations = collect_stats(Path(sys.argv[1]))
    except OSError as error:
        print(f"Ошибка чтения файла: {error}", file=sys.stderr)
        return 1
    for name in sorted(stations):
        minimum, maximum, total, count = stations[name]
        mean = rounded_mean_tenths(total, count)
        print(f"{name};{format_tenths(minimum)};{format_tenths(mean)};{format_tenths(maximum)}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
