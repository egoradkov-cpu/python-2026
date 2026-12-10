"""Последовательно выполняет основные серии экспериментов lab3."""

import argparse
from pathlib import Path

from benchmark import measure_configuration

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "lab3" / "results"
VERSIONS = ["v1-dict", "v2-class", "v3-slots", "v4-bytes"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("stage", choices=["core", "variants", "stations"])
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--large-repeats", type=int, default=3)
    parser.add_argument("--versions", nargs="+", default=VERSIONS)
    args = parser.parse_args()
    data = args.data_dir.resolve()

    if args.stage == "core":
        for rows, filename, repeats in [
            (1_000_000, "m1m.txt", args.repeats),
            (10_000_000, "m10m.txt", args.repeats),
            (100_000_000, "m100m.txt", args.large_repeats),
        ]:
            for version in args.versions:
                measure_configuration(version, data / filename, rows, repeats, RESULTS / "bench.csv")
    elif args.stage == "variants":
        for chunk_mb in [1, 4, 16, 64, 256]:
            measure_configuration(
                "v5-chunks", data / "m10m.txt", 10_000_000,
                args.repeats, RESULTS / "variants.csv", chunk_mb=chunk_mb,
            )
    else:
        for count in [10, 50, 100, 200, 411]:
            for version in args.versions:
                measure_configuration(
                    version, data / f"stations_{count}.txt", 1_000_000,
                    args.repeats, RESULTS / "stations.csv", station_count=count,
                )


if __name__ == "__main__":
    main()
