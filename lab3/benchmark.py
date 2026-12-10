"""Многократные замеры версий в отдельных процессах."""

import argparse
import csv
import json
import os
import subprocess
import sys
import time
from pathlib import Path

from runner import RESOURCE_MARKER

ROOT = Path(__file__).resolve().parents[1]
FIELDS = [
    "version", "rows", "input_file", "file_bytes", "run", "wall_s",
    "user_s", "sys_s", "max_rss_mb", "chunk_mb", "station_count",
]


def append_result(path: Path, result: dict[str, object]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    is_new = not path.exists() or path.stat().st_size == 0
    with path.open("a", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=FIELDS)
        if is_new:
            writer.writeheader()
        writer.writerow(result)
        file.flush()


def run_once(
    version: str,
    input_path: Path,
    chunk_mb: int | None = None,
) -> tuple[float, dict[str, float]]:
    script = ROOT / "versions" / version / "main.py"
    env = os.environ.copy()
    if chunk_mb is not None:
        env["CHUNK_MB"] = str(chunk_mb)
    command = [sys.executable, str(ROOT / "lab3" / "runner.py"), str(script), str(input_path)]
    started = time.perf_counter()
    completed = subprocess.run(
        command,
        cwd=ROOT,
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
        text=True,
    )
    wall_s = time.perf_counter() - started
    if completed.returncode != 0:
        raise RuntimeError(f"{version} завершилась с ошибкой:\n{completed.stderr}")
    marker_lines = [line for line in completed.stderr.splitlines() if line.startswith(RESOURCE_MARKER)]
    if not marker_lines:
        raise RuntimeError(f"Обёртка не вернула ресурсы для {version}: {completed.stderr}")
    resources = json.loads(marker_lines[-1][len(RESOURCE_MARKER):])
    return wall_s, resources


def measure_configuration(
    version: str,
    input_path: Path,
    rows: int,
    repeats: int,
    output: Path,
    chunk_mb: int | None = None,
    station_count: int | None = None,
) -> None:
    """Сначала прогрев без записи, затем repeats независимых запусков."""
    print(f"Прогрев: {version}, {rows:,} строк, chunk={chunk_mb}", flush=True)
    run_once(version, input_path, chunk_mb)
    file_bytes = input_path.stat().st_size
    for run in range(1, repeats + 1):
        wall_s, resources = run_once(version, input_path, chunk_mb)
        result: dict[str, object] = {
            "version": version,
            "rows": rows,
            "input_file": input_path.name,
            "file_bytes": file_bytes,
            "run": run,
            "wall_s": wall_s,
            **resources,
            "chunk_mb": chunk_mb if chunk_mb is not None else "",
            "station_count": station_count if station_count is not None else "",
        }
        append_result(output, result)
        print(
            f"{version} | {rows:,} | запуск {run}/{repeats} | "
            f"{wall_s:.3f} с | {resources['max_rss_mb']:.1f} МиБ",
            flush=True,
        )


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("version")
    parser.add_argument("input", type=Path)
    parser.add_argument("--rows", type=int, required=True)
    parser.add_argument("--repeats", type=int, default=5)
    parser.add_argument("--output", type=Path, default=ROOT / "lab3" / "results" / "bench.csv")
    parser.add_argument("--chunk-mb", type=int)
    parser.add_argument("--station-count", type=int)
    args = parser.parse_args()
    measure_configuration(
        args.version,
        args.input.resolve(),
        args.rows,
        args.repeats,
        args.output,
        args.chunk_mb,
        args.station_count,
    )


if __name__ == "__main__":
    main()
