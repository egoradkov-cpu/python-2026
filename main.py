"""Версия 2: текстовое чтение и класс StationStats."""

import sys
from pathlib import Path

from stats import StationStats


def collect_stats(path: Path) -> dict[str, StationStats]:
    stations: dict[str, StationStats] = {}
    with path.open(encoding="utf-8") as file:
        for line in file:
            name, raw_temperature = line.rstrip("\n").split(";")
            value = round(float(raw_temperature) * 10)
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
