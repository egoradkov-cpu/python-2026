"""Замеряет фазы чтения, разбора, агрегации и вывода."""

import argparse
import csv
import json
import subprocess
import sys
import time
from pathlib import Path

from phased_solution import PHASE_MARKER
from runner import RESOURCE_MARKER

ROOT = Path(__file__).resolve().parents[1]
FIELDS = ["rows", "run", "wall_s", "read_s", "parse_s", "aggregate_s", "output_s"]


def run_once(input_path: Path) -> tuple[float, dict[str, float]]:
    command = [
        sys.executable, str(ROOT / "lab3" / "runner.py"),
        str(ROOT / "lab3" / "phased_solution.py"), str(input_path),
    ]
    started = time.perf_counter()
    completed = subprocess.run(command, cwd=ROOT, stdout=subprocess.DEVNULL,
                               stderr=subprocess.PIPE, text=True)
    wall_s = time.perf_counter() - started
    if completed.returncode != 0:
        raise RuntimeError(completed.stderr)
    phase_line = next(line for line in completed.stderr.splitlines() if line.startswith(PHASE_MARKER))
    phases = json.loads(phase_line[len(PHASE_MARKER):])
    return wall_s, phases


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--data-dir", type=Path, required=True)
    parser.add_argument("--repeats", type=int, default=5)
    args = parser.parse_args()
    output = ROOT / "lab3" / "results" / "phases.csv"
    is_new = not output.exists()
    with output.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        if is_new:
            writer.writeheader()
        for rows, filename in [(1_000_000, "m1m.txt"), (10_000_000, "m10m.txt")]:
            path = args.data_dir.resolve() / filename
            run_once(path)  # прогрев
            for run in range(1, args.repeats + 1):
                wall_s, phases = run_once(path)
                writer.writerow({"rows": rows, "run": run, "wall_s": wall_s, **phases})
                file.flush()
                print(f"Фазы: {rows:,}, запуск {run}: {wall_s:.3f} с", flush=True)


if __name__ == "__main__":
    main()
