"""Записывает CPU и RSS первой и последней версий во время выполнения."""

import argparse
import csv
import subprocess
import sys
import time
from pathlib import Path

import psutil

ROOT = Path(__file__).resolve().parents[1]


def trace(version: str, input_path: Path, interval: float) -> list[dict[str, float]]:
    script = ROOT / "versions" / version / "main.py"
    process = subprocess.Popen([sys.executable, str(script), str(input_path)],
                               cwd=ROOT, stdout=subprocess.DEVNULL,
                               stderr=subprocess.PIPE, text=True)
    parent = psutil.Process(process.pid)
    started = time.perf_counter()
    rows = []
    try:
        while process.poll() is None:
            try:
                processes = [parent, *parent.children(recursive=True)]
                cpu_s = 0.0
                rss_bytes = 0
                for item in processes:
                    cpu = item.cpu_times()
                    cpu_s += cpu.user + cpu.system
                    rss_bytes += item.memory_info().rss
                rows.append({"t": time.perf_counter() - started,
                             "cpu_s": cpu_s, "rss_mb": rss_bytes / 1024**2})
            except psutil.Error:
                break
            time.sleep(interval)
    finally:
        if process.poll() is None:
            process.wait()
    if process.returncode != 0:
        raise RuntimeError(process.stderr.read())
    return rows


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("input", type=Path)
    parser.add_argument("--interval", type=float, default=0.05)
    args = parser.parse_args()
    input_path = args.input.resolve()
    for version in ["v1-dict", "v4-bytes"]:
        subprocess.run([sys.executable, str(ROOT / "versions" / version / "main.py"),
                        str(input_path)], cwd=ROOT, stdout=subprocess.DEVNULL, check=True)
        rows = trace(version, input_path, args.interval)
        output = ROOT / "lab3" / "results" / f"trace_{version}.csv"
        with output.open("w", newline="", encoding="utf-8") as file:
            writer = csv.DictWriter(file, fieldnames=["t", "cpu_s", "rss_mb"])
            writer.writeheader()
            writer.writerows(rows)
        print(f"{version}: {len(rows)} отсчётов", flush=True)


if __name__ == "__main__":
    main()
