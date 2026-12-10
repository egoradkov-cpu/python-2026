"""Версия 3: меньше строковых операций и StationStats со __slots__."""

import sys
from pathlib import Path

from stats import StationStats


def parse_tenths(raw: str) -> int:
    # float понимает завершающий \n, поэтому отдельный rstrip не нужен.
    return round(float(raw) * 10)


def collect_stats(path: Path) -> dict[str, StationStats]:
    stations: dict[str, StationStats] = {}
    with path.open(encoding="utf-8") as file:
        for line in file:
            name, _, raw_temperature = line.rpartition(";")
            value = parse_tenths(raw_temperature)
            stat = stations.get(name)
            if stat is None:
                stations[name] = StationStats(value)
            else:
                stat.update(value)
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
        print(f"{name};{stations[name]!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
