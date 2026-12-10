"""Инструментированная копия итоговой v4 с замером фаз."""

import json
import sys
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from stats import StationStats  # noqa: E402
from main import parse_tenths  # noqa: E402

PHASE_MARKER = "__PHASES__="


def main() -> int:
    if len(sys.argv) != 2:
        return 2
    path = Path(sys.argv[1])
    phases = {"read_s": 0.0, "parse_s": 0.0, "aggregate_s": 0.0, "output_s": 0.0}
    stations: dict[bytes, StationStats] = {}

    with path.open("rb") as file:
        while True:
            started = time.perf_counter()
            line = file.readline()
            phases["read_s"] += time.perf_counter() - started
            if not line:
                break

            started = time.perf_counter()
            name, _, raw_temperature = line.rpartition(b";")
            value = parse_tenths(raw_temperature)
            phases["parse_s"] += time.perf_counter() - started

            started = time.perf_counter()
            stat = stations.get(name)
            if stat is None:
                stations[name] = StationStats(value)
            else:
                stat.update(value)
            phases["aggregate_s"] += time.perf_counter() - started

    started = time.perf_counter()
    for name in sorted(stations):
        print(f"{name.decode('utf-8')};{stations[name]!r}")
    phases["output_s"] += time.perf_counter() - started
    print(PHASE_MARKER + json.dumps(phases), file=sys.stderr)
    return 0


if __name__ == "__main__":
    sys.exit(main())
