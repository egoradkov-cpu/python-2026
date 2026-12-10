"""Запускает версию в текущем процессе и сообщает её ресурсы в stderr."""

import json
import runpy
import sys
from pathlib import Path

import psutil

RESOURCE_MARKER = "__RESOURCES__="


def main() -> None:
    script, *args = sys.argv[1:]
    script_path = Path(script).resolve()
    sys.argv = [str(script_path), *args]
    sys.path.insert(0, str(script_path.parent))
    try:
        runpy.run_path(str(script_path), run_name="__main__")
    finally:
        process = psutil.Process()
        cpu = process.cpu_times()
        if sys.platform == "win32":
            peak_bytes = process.memory_info().peak_wset
        else:
            import resource

            peak = resource.getrusage(resource.RUSAGE_SELF).ru_maxrss
            peak_bytes = peak if sys.platform == "darwin" else peak * 1024
        resources = {
            "user_s": cpu.user,
            "sys_s": cpu.system,
            "max_rss_mb": peak_bytes / (1024**2),
        }
        print(RESOURCE_MARKER + json.dumps(resources), file=sys.stderr)


if __name__ == "__main__":
    main()
