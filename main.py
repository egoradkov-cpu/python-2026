"""Версия 4: бинарное построчное чтение и разбор bytes."""

import sys
from pathlib import Path

from stats import StationStats


def parse_tenths(raw: bytes) -> int:
    # Встроенный float разбирает bytes и завершающий \n без лишних копий.
    return round(float(raw) * 10)


def collect_stats(path: Path) -> dict[bytes, StationStats]:
    stations: dict[bytes, StationStats] = {}
    with path.open("rb") as file:
        for line in file:
            name, _, raw_temperature = line.rpartition(b";")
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
    # Порядок байтов UTF-8 совпадает с лексикографическим порядком кодов Unicode.
    for name in sorted(stations):
        print(f"{name.decode('utf-8')};{stations[name]!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
