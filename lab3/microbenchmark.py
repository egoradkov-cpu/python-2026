"""Сравнение четырёх способов хранения статистики: timeit и tracemalloc."""

import csv
import timeit
import tracemalloc
from dataclasses import dataclass
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


class DictStore:
    def __init__(self, value: int = 0) -> None:
        self.data = {"min": value, "max": value, "total": value, "count": 1}

    def update(self, value: int) -> None:
        data = self.data
        data["min"] = min(data["min"], value)
        data["max"] = max(data["max"], value)
        data["total"] += value
        data["count"] += 1


class ClassStore:
    def __init__(self, value: int = 0) -> None:
        self.minimum = self.maximum = self.total = value
        self.count = 1

    def update(self, value: int) -> None:
        if value < self.minimum:
            self.minimum = value
        if value > self.maximum:
            self.maximum = value
        self.total += value
        self.count += 1


class SlotsStore:
    # Наследуемся не от ClassStore: иначе базовый класс оставил бы экземпляру __dict__.
    __slots__ = ("minimum", "maximum", "total", "count")

    def __init__(self, value: int = 0) -> None:
        self.minimum = self.maximum = self.total = value
        self.count = 1

    def update(self, value: int) -> None:
        if value < self.minimum:
            self.minimum = value
        if value > self.maximum:
            self.maximum = value
        self.total += value
        self.count += 1


@dataclass
class DataclassStore:
    minimum: int = 0
    maximum: int = 0
    total: int = 0
    count: int = 1

    def update(self, value: int) -> None:
        if value < self.minimum:
            self.minimum = value
        if value > self.maximum:
            self.maximum = value
        self.total += value
        self.count += 1


def main() -> None:
    stores = [DictStore, ClassStore, SlotsStore, DataclassStore]
    timing_rows = []
    memory_rows = []
    for cls in stores:
        setup = f"store = cls(); values = list(range(-500, 500))"
        statement = "for i in range(1000): store.update(values[i])"
        times = timeit.repeat(statement, setup=setup, globals={"cls": cls},
                              repeat=7, number=1000)
        for run, seconds in enumerate(times, 1):
            timing_rows.append({"storage": cls.__name__, "run": run,
                                "wall_s": seconds, "ns_per_update": seconds / 1_000_000 * 1e9})
        tracemalloc.start()
        objects = [cls(index) for index in range(100_000)]
        used, _ = tracemalloc.get_traced_memory()
        tracemalloc.stop()
        memory_rows.append({"storage": cls.__name__, "objects": len(objects),
                            "bytes_per_object": used / len(objects)})
        print(cls.__name__, f"медиана {sorted(times)[3]:.3f} с", flush=True)

    results = ROOT / "lab3" / "results"
    with (results / "microbenchmark.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["storage", "run", "wall_s", "ns_per_update"])
        writer.writeheader()
        writer.writerows(timing_rows)
    with (results / "memory.csv").open("w", newline="", encoding="utf-8") as file:
        writer = csv.DictWriter(file, fieldnames=["storage", "objects", "bytes_per_object"])
        writer.writeheader()
        writer.writerows(memory_rows)


if __name__ == "__main__":
    main()
