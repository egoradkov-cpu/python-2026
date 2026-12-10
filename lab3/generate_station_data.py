"""Генерирует файлы с разным числом уникальных станций для эксперимента."""

import argparse
import random
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def load_stations(count: int) -> list[tuple[str, float]]:
    stations: list[tuple[str, float]] = []
    with (ROOT / "data" / "weather_stations.csv").open(encoding="utf-8") as file:
        for line in file:
            if line.startswith("#") or not line.strip():
                continue
            name, mean = line.rstrip("\n").split(";")
            stations.append((name, float(mean)))
    if not 1 <= count <= len(stations):
        raise ValueError(f"station-count должен быть от 1 до {len(stations)}")
    return stations[:count]


def generate(output: Path, rows: int, count: int, seed: int) -> None:
    rng = random.Random(seed)
    stations = load_stations(count)
    with output.open("w", encoding="utf-8", newline="\n") as file:
        written = 0
        while written < rows:
            size = min(100_000, rows - written)
            lines = []
            for name, mean in rng.choices(stations, k=size):
                tenths = round(rng.gauss(mean, 10.0) * 10)
                tenths = max(-999, min(999, tenths))
                lines.append(f"{name};{tenths / 10:.1f}\n")
            file.write("".join(lines))
            written += size


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("output", type=Path)
    parser.add_argument("--rows", type=int, default=1_000_000)
    parser.add_argument("--station-count", type=int, required=True)
    parser.add_argument("--seed", type=int, default=42)
    args = parser.parse_args()
    generate(args.output, args.rows, args.station_count, args.seed)


if __name__ == "__main__":
    main()
