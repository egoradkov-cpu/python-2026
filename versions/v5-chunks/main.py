"""Экспериментальная версия: блочное бинарное чтение и StationStats."""

import os
import sys
from collections.abc import Iterator
from pathlib import Path

from stats import StationStats

DEFAULT_CHUNK_MB = 16


def parse_tenths(raw: bytes) -> int:
    return round(float(raw) * 10)


def iter_lines(path: Path, chunk_size: int) -> Iterator[bytes]:
    """Выдаёт строки, не сохраняя в памяти весь входной файл."""
    remainder = b""
    with path.open("rb", buffering=0) as file:
        while chunk := file.read(chunk_size):
            parts = (remainder + chunk).split(b"\n")
            remainder = parts.pop()
            yield from parts
    if remainder:
        yield remainder


def collect_stats(path: Path, chunk_size: int) -> dict[bytes, StationStats]:
    stations: dict[bytes, StationStats] = {}
    for line in iter_lines(path, chunk_size):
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
        print("Использование: uv run main.py <файл измерений>", file=sys.stderr)
        return 2
    try:
        chunk_mb = int(os.environ.get("CHUNK_MB", str(DEFAULT_CHUNK_MB)))
        if chunk_mb <= 0:
            raise ValueError
    except ValueError:
        print("CHUNK_MB должен быть положительным целым числом", file=sys.stderr)
        return 2

    path = Path(sys.argv[1])
    try:
        stations = collect_stats(path, chunk_mb << 20)
    except OSError as error:
        print(f"Ошибка чтения файла: {error}", file=sys.stderr)
        return 1

    for name in sorted(stations):
        print(f"{name.decode('utf-8')};{stations[name]!r}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
