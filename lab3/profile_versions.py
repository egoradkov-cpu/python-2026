"""Снимает cProfile с каждой версии и переводит отчёты в CSV."""

import argparse
import csv
import pstats
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
VERSIONS = ["v1-dict", "v2-class", "v3-slots", "v4-bytes"]
FIELDS = ["version", "file", "line", "func", "ncalls", "tottime", "cumtime"]


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--versions", nargs="+", default=VERSIONS)
    args = parser.parse_args()
    results = ROOT / "lab3" / "results"
    rows: list[dict[str, object]] = []
    for version in args.versions:
        profile_path = results / f"{version}.prof"
        script = ROOT / "versions" / version / "main.py"
        command = [sys.executable, "-m", "cProfile", "-o", str(profile_path),
                   str(script), str(args.input.resolve())]
        print(f"Профилирование {version}...", flush=True)
        subprocess.run(command, cwd=ROOT, stdout=subprocess.DEVNULL, check=True)
        stats = pstats.Stats(str(profile_path)).stats
        for (filename, line, func), (_, ncalls, tottime, cumtime, _) in stats.items():
            rows.append({"version": version, "file": filename, "line": line,
                         "func": func, "ncalls": ncalls,
                         "tottime": tottime, "cumtime": cumtime})
    with (results / "profiles.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        writer.writeheader()
        writer.writerows(rows)


if __name__ == "__main__":
    main()
