"""Статистика измерений одной метеостанции."""


def format_tenths(value: int) -> str:
    """Переводит целое число десятых градуса в строку без ошибок float."""
    sign = "-" if value < 0 else ""
    absolute = abs(value)
    return f"{sign}{absolute // 10}.{absolute % 10}"


def rounded_mean_tenths(total: int, count: int) -> int:
    """Округляет среднее до десятых по правилу «половина вверх»."""
    return (2 * total + count) // (2 * count)


class StationStats:
    """Минимум, максимум, сумма и число измерений в десятых градуса."""

    __slots__ = ("_min", "_max", "_total", "_count")

    def __init__(self, value: int) -> None:
        self._min = value
        self._max = value
        self._total = value
        self._count = 1

    def update(self, value: int) -> None:
        """Учитывает одно новое измерение."""
        if value < self._min:
            self._min = value
        if value > self._max:
            self._max = value
        self._total += value
        self._count += 1

    def merge(self, other: "StationStats") -> None:
        """Объединяет текущий объект со статистикой другого объекта."""
        if other._min < self._min:
            self._min = other._min
        if other._max > self._max:
            self._max = other._max
        self._total += other._total
        self._count += other._count

    @property
    def min(self) -> float:
        return self._min / 10

    @property
    def max(self) -> float:
        return self._max / 10

    @property
    def mean(self) -> float:
        return self._total / self._count

    @property
    def count(self) -> int:
        return self._count

    def __repr__(self) -> str:
        mean = rounded_mean_tenths(self._total, self._count)
        return f"{format_tenths(self._min)};{format_tenths(mean)};{format_tenths(self._max)}"
