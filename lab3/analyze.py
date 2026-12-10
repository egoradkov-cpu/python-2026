"""Строит все таблицы, графики и README.md по сохранённым сырым замерам."""

import platform
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import psutil
import seaborn as sns

ROOT = Path(__file__).resolve().parents[1]
RESULTS = ROOT / "lab3" / "results"
FIGURES = ROOT / "lab3" / "figures"
VERSIONS = ["v1-dict", "v2-class", "v3-slots", "v4-bytes"]
DESCRIPTIONS = {
    "v1-dict": "текст, float, списки",
    "v2-class": "класс StationStats",
    "v3-slots": "rpartition без rstrip и __slots__",
    "v4-bytes": "бинарное построчное чтение",
}


def save_figure(fig: plt.Figure, name: str) -> None:
    fig.tight_layout()
    fig.savefig(FIGURES / name, dpi=150)
    plt.close(fig)


def order_versions(frame: pd.DataFrame) -> pd.DataFrame:
    result = frame.copy()
    result["_order"] = result["version"].map({name: i for i, name in enumerate(VERSIONS)})
    return result.sort_values(["_order", "rows"] if "rows" in result else ["_order"]).drop(columns="_order")


def load_benchmarks() -> tuple[pd.DataFrame, pd.DataFrame]:
    runs = pd.read_csv(RESULTS / "bench.csv")
    runs["cpu_s"] = runs["user_s"] + runs["sys_s"]
    runs["cpu_util"] = runs["cpu_s"] / runs["wall_s"]
    runs["sys_share"] = runs["sys_s"] / runs["cpu_s"]
    runs["file_mb"] = runs["file_bytes"] / 1e6
    summary = (
        runs.groupby(["version", "rows"], as_index=False)
        .agg(
            median_s=("wall_s", "median"), min_s=("wall_s", "min"),
            std_s=("wall_s", "std"), runs=("wall_s", "size"),
            q25=("wall_s", lambda values: values.quantile(0.25)),
            q75=("wall_s", lambda values: values.quantile(0.75)),
            cpu_util=("cpu_util", "mean"), sys_share=("sys_share", "mean"),
            rss_mb=("max_rss_mb", "max"), file_mb=("file_mb", "first"),
        )
    )
    summary["iqr_s"] = summary["q75"] - summary["q25"]
    summary["cv_percent"] = 100 * summary["std_s"] / summary["median_s"]
    summary["ns_per_row"] = summary["median_s"] / summary["rows"] * 1e9
    summary["throughput_mb_s"] = summary["file_mb"] / summary["median_s"]
    summary["memory_bytes_per_row"] = summary["rss_mb"] * 1024**2 / summary["rows"]
    summary = order_versions(summary).reset_index(drop=True)
    summary["step_speedup"] = summary.groupby("rows")["median_s"].shift(1) / summary["median_s"]
    baseline = summary[summary["version"] == "v1-dict"].set_index("rows")["median_s"]
    summary["total_speedup"] = summary["rows"].map(baseline) / summary["median_s"]
    summary.to_csv(RESULTS / "summary.csv", index=False)

    group_median = runs.groupby(["version", "rows"])["wall_s"].transform("median")
    runs["relative_deviation"] = (runs["wall_s"] / group_median - 1).abs()
    stability = (
        runs.groupby(["version", "rows"], as_index=False)
        .agg(mean_deviation=("relative_deviation", "mean"),
             max_deviation=("relative_deviation", "max"))
    )
    stability.to_csv(RESULTS / "stability.csv", index=False)
    correlations = runs[["wall_s", "cpu_s", "sys_s", "max_rss_mb", "cpu_util"]].corr()
    correlations.to_csv(RESULTS / "correlations.csv")
    return runs, summary


def plot_core(runs: pd.DataFrame, summary: pd.DataFrame) -> None:
    largest_rows = int(runs["rows"].max())
    largest_runs = runs[runs["rows"] == largest_rows]
    largest = summary[summary["rows"] == largest_rows].copy()
    largest = order_versions(largest)

    fig, ax = plt.subplots(figsize=(9, 4.8))
    lower = np.maximum(0, largest["median_s"] - largest["min_s"])
    stats = largest_runs.groupby("version")["wall_s"].max()
    upper = np.array([stats[name] for name in largest["version"]]) - largest["median_s"].to_numpy()
    bars = ax.bar(largest["version"], largest["median_s"], yerr=[lower, upper], capsize=5)
    ax.bar_label(bars, fmt="%.2f")
    ax.set(xlabel="Версия", ylabel="Время, с",
           title=f"Обработка {largest_rows // 1_000_000} млн строк: медиана и min–max")
    ax.set_ylim(bottom=0)
    ax.grid(axis="y", alpha=0.25)
    save_figure(fig, "01_bar_versions.png")

    fig, ax = plt.subplots(figsize=(9, 4.8))
    sns.boxplot(data=largest_runs, x="version", y="wall_s", order=VERSIONS, color="white", ax=ax)
    sns.stripplot(data=largest_runs, x="version", y="wall_s", order=VERSIONS,
                  color="black", size=4, jitter=0.15, ax=ax)
    ax.set(xlabel="Версия", ylabel="Время, с", title="Распределение отдельных запусков")
    save_figure(fig, "02_runs_distribution.png")

    fig, ax = plt.subplots(figsize=(8, 5))
    sns.ecdfplot(data=runs, x="relative_deviation", hue="version", hue_order=VERSIONS, ax=ax)
    ax.set(xlabel="Абсолютное отклонение от медианы конфигурации",
           ylabel="Доля наблюдений", title="Устойчивость времени запусков")
    save_figure(fig, "15_stability.png")

    fig, ax = plt.subplots(figsize=(8, 5))
    sns.lineplot(data=runs, x="rows", y="wall_s", hue="version", hue_order=VERSIONS,
                 marker="o", estimator="median", errorbar=("pi", 50), ax=ax)
    ax.set(xscale="log", yscale="log", xlabel="Число строк", ylabel="Время, с",
           title="Масштабирование версий (медиана и IQR)")
    save_figure(fig, "03_scaling_loglog.png")

    grid = sns.relplot(data=runs, x="run", y="wall_s", hue="version", hue_order=VERSIONS,
                       col="rows", kind="line", marker="o", height=3.2, aspect=1.05,
                       facet_kws={"sharey": False})
    grid.set_axis_labels("Номер запуска", "Время, с")
    grid.set_titles("{col_name} строк")
    grid.savefig(FIGURES / "04_runs_facets.png", dpi=150)
    plt.close(grid.figure)

    fig, ax = plt.subplots(figsize=(8, 5))
    sns.scatterplot(data=summary, x="rss_mb", y="median_s", hue="version",
                    hue_order=VERSIONS, size="rows", sizes=(50, 250), ax=ax)
    ax.set(xlabel="Пиковая память, МиБ", ylabel="Медианное время, с",
           yscale="log", title="Компромисс между временем и памятью")
    save_figure(fig, "07_metrics_scatter.png")

    correlation = runs[["wall_s", "cpu_s", "sys_s", "max_rss_mb", "cpu_util"]].corr()
    fig, ax = plt.subplots(figsize=(7, 5.5))
    sns.heatmap(correlation, annot=True, fmt=".2f", cmap="vlag", vmin=-1, vmax=1, ax=ax)
    ax.set_title("Корреляция Пирсона между метриками запусков")
    save_figure(fig, "14_correlations.png")

    steps = summary[summary["version"] != "v1-dict"]
    fig, ax = plt.subplots(figsize=(9, 4.8))
    sns.barplot(data=steps, x="version", y="total_speedup", hue="rows", ax=ax)
    ax.axhline(1, color="black", linewidth=0.8)
    ax.set(xlabel="Шаг оптимизации", ylabel="Накопленное ускорение",
           title="Ускорение относительно исходной версии")
    save_figure(fig, "09_speedup_steps.png")


def analyze_variants() -> pd.DataFrame:
    data = pd.read_csv(RESULTS / "variants.csv")
    summary = data.groupby("chunk_mb", as_index=False).agg(
        median_s=("wall_s", "median"), min_s=("wall_s", "min"),
        iqr_s=("wall_s", lambda values: values.quantile(0.75) - values.quantile(0.25)),
        rss_mb=("max_rss_mb", "max"), runs=("wall_s", "size"),
    )
    summary.to_csv(RESULTS / "variants_summary.csv", index=False)
    fig, ax = plt.subplots(figsize=(8, 4.8))
    sns.boxplot(data=data, x="chunk_mb", y="wall_s", color="white", ax=ax)
    sns.stripplot(data=data, x="chunk_mb", y="wall_s", color="black", size=3, ax=ax)
    ax.set(xlabel="Размер блока, МиБ", ylabel="Время, с",
           title="Влияние размера блока чтения (10 млн строк)")
    save_figure(fig, "10_chunk_variants.png")

    grid = sns.catplot(data=data.assign(size="10 млн"), x="chunk_mb", y="wall_s",
                       col="size", kind="box", height=3.5)
    grid.set_axis_labels("Размер блока, МиБ", "Время, с")
    grid.savefig(FIGURES / "11_chunk_facet.png", dpi=150)
    plt.close(grid.figure)
    return summary


def analyze_stations() -> pd.DataFrame:
    data = pd.read_csv(RESULTS / "stations.csv")
    summary = data.groupby(["version", "station_count"], as_index=False).agg(
        median_s=("wall_s", "median"), iqr_s=("wall_s", lambda v: v.quantile(0.75) - v.quantile(0.25)),
        rss_mb=("max_rss_mb", "max"),
    )
    summary.to_csv(RESULTS / "stations_summary.csv", index=False)
    fig, ax = plt.subplots(figsize=(8, 4.8))
    sns.lineplot(data=data, x="station_count", y="wall_s", hue="version",
                 marker="o", estimator="median", errorbar=("pi", 50), ax=ax)
    ax.set(xlabel="Число различных станций", ylabel="Время, с",
           title="Влияние размера словаря (1 млн строк)")
    save_figure(fig, "12_station_counts.png")
    return summary


def analyze_phases() -> pd.DataFrame:
    data = pd.read_csv(RESULTS / "phases.csv")
    columns = ["read_s", "parse_s", "aggregate_s", "output_s"]
    summary = data.groupby("rows")[columns].mean().reset_index()
    summary.to_csv(RESULTS / "phases_summary.csv", index=False)
    labels = {"read_s": "чтение", "parse_s": "разбор", "aggregate_s": "агрегация", "output_s": "вывод"}
    fig, ax = plt.subplots(figsize=(7, 4.8))
    bottom = np.zeros(len(summary))
    for column in columns:
        values = summary[column].to_numpy()
        ax.bar(summary["rows"].astype(str), values, bottom=bottom, label=labels[column])
        bottom += values
    ax.set(xlabel="Число строк", ylabel="Время, с", title="Фазы инструментированной итоговой версии")
    ax.legend()
    save_figure(fig, "06_phases_stacked.png")
    return summary


def analyze_profiles() -> pd.DataFrame:
    profiles = pd.read_csv(RESULTS / "profiles.csv")
    profiles["share"] = profiles["tottime"] / profiles.groupby("version")["tottime"].transform("sum")
    important = profiles.sort_values("share", ascending=False).groupby("version").head(8)
    functions = important.groupby("func")["share"].max().nlargest(16).index
    heat = (important[important["func"].isin(functions)]
            .pivot_table(index="func", columns="version", values="share", aggfunc="sum", fill_value=0)
            .reindex(columns=VERSIONS))
    heat = heat.loc[heat.max(axis=1).sort_values().index]
    fig, ax = plt.subplots(figsize=(10, 8))
    sns.heatmap(heat, annot=True, fmt=".0%", cmap="rocket_r", ax=ax)
    ax.set(xlabel="Версия", ylabel="Функция", title="Доли собственного времени функций по cProfile")
    save_figure(fig, "05_profile_heatmap.png")
    important.to_csv(RESULTS / "profiles_top.csv", index=False)
    return important


def analyze_micro() -> tuple[pd.DataFrame, pd.DataFrame]:
    data = pd.read_csv(RESULTS / "microbenchmark.csv")
    memory = pd.read_csv(RESULTS / "memory.csv")
    summary = data.groupby("storage", as_index=False).agg(
        median_ns=("ns_per_update", "median"), min_ns=("ns_per_update", "min"),
        iqr_ns=("ns_per_update", lambda v: v.quantile(0.75) - v.quantile(0.25)),
    ).merge(memory[["storage", "bytes_per_object"]], on="storage")
    summary.to_csv(RESULTS / "micro_summary.csv", index=False)
    fig, ax = plt.subplots(figsize=(8, 4.8))
    sns.boxplot(data=data, x="storage", y="ns_per_update", color="white", ax=ax)
    sns.stripplot(data=data, x="storage", y="ns_per_update", color="black", size=3, ax=ax)
    ax.set(xlabel="Способ хранения", ylabel="нс на update", title="Микробенчмарк операций обновления")
    save_figure(fig, "13_microbenchmark.png")
    return summary, memory


def plot_traces() -> None:
    frames = []
    for version in ["v1-dict", "v4-bytes"]:
        frame = pd.read_csv(RESULTS / f"trace_{version}.csv")
        frame["version"] = version
        frames.append(frame)
    traces = pd.concat(frames, ignore_index=True)
    traces["cpu_util"] = traces.groupby("version")["cpu_s"].diff() / traces.groupby("version")["t"].diff()
    traces["cpu_smooth"] = traces.groupby("version")["cpu_util"].transform(
        lambda values: values.rolling(5, min_periods=1).mean())
    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5), sharey=False)
    for ax, version in zip(axes, ["v1-dict", "v4-bytes"]):
        part = traces[traces["version"] == version]
        memory_ax = ax.twinx()
        ax.plot(part["t"], part["cpu_smooth"], color="tab:blue", label="CPU")
        memory_ax.plot(part["t"], part["rss_mb"], color="tab:red", label="RSS")
        ax.set(xlabel="Время, с", ylabel="Загрузка CPU", title=version)
        memory_ax.set_ylabel("Память, МиБ")
    save_figure(fig, "08_resource_traces.png")


def scaling_table(summary: pd.DataFrame) -> pd.DataFrame:
    rows = []
    for version in VERSIONS:
        part = summary[summary["version"] == version]
        slope, _ = np.polyfit(np.log10(part["rows"]), np.log10(part["median_s"]), 1)
        _, startup_s = np.polyfit(part["rows"], part["median_s"], 1)
        rows.append({"version": version, "k": slope, "startup_ms": startup_s * 1000})
    result = pd.DataFrame(rows)
    result.to_csv(RESULTS / "scaling.csv", index=False)
    return result


def machine_info() -> str:
    cpu = platform.processor()
    if not cpu and Path("/proc/cpuinfo").exists():
        for line in Path("/proc/cpuinfo").read_text().splitlines():
            if line.startswith("model name"):
                cpu = line.split(":", 1)[1].strip()
                break
    return (f"{cpu or 'не определён'}; логических ядер: {psutil.cpu_count()}; "
            f"ОЗУ: {psutil.virtual_memory().total / 1024**3:.1f} ГиБ; "
            f"{platform.platform()}; Python {platform.python_version()}")


def version_commit(version: str) -> str:
    """Возвращает реальный хеш последнего коммита версии, если Git уже настроен."""
    completed = subprocess.run(
        ["git", "log", "-1", "--format=%h", "--", f"versions/{version}"],
        cwd=ROOT, capture_output=True, text=True,
    )
    return completed.stdout.strip() if completed.returncode == 0 and completed.stdout.strip() else "появится после git commit"


def build_report(summary: pd.DataFrame, variants: pd.DataFrame, stations: pd.DataFrame,
                 phases: pd.DataFrame, micro: pd.DataFrame) -> None:
    scaling = scaling_table(summary)
    largest_rows = int(summary["rows"].max())
    largest = summary[summary["rows"] == largest_rows]
    fastest = largest.loc[largest["median_s"].idxmin()]
    best_chunk = variants.loc[variants["median_s"].idxmin()]
    best_step = largest.dropna(subset=["step_speedup"]).sort_values("step_speedup", ascending=False).iloc[0]
    class_effects = []
    for rows, part in summary.groupby("rows"):
        times = part.set_index("version")["median_s"]
        class_effects.append({
            "rows": rows,
            "class_minus_dict_ns": (times["v2-class"] - times["v1-dict"]) / rows * 1e9,
            "slots_step_ns": (times["v3-slots"] - times["v2-class"]) / rows * 1e9,
        })
    class_effects_frame = pd.DataFrame(class_effects)
    class_effects_frame.to_csv(RESULTS / "class_effects.csv", index=False)

    compact = summary[["version", "rows", "median_s", "min_s", "iqr_s", "cv_percent",
                       "ns_per_row", "throughput_mb_s", "cpu_util", "sys_share",
                       "rss_mb", "memory_bytes_per_row", "step_speedup", "total_speedup"]].copy()
    version_table = pd.DataFrame({"version": VERSIONS, "change": [DESCRIPTIONS[v] for v in VERSIONS],
                                  "commit": [version_commit(v) for v in VERSIONS]})
    phase_table = phases.copy()
    phase_table["instrumented_sum_s"] = phase_table[["read_s", "parse_s", "aggregate_s", "output_s"]].sum(axis=1)

    content = f"""# Лабораторная работа №3: исследование производительности

## Воспроизведение

Сырые наблюдения находятся в `results/*.csv`. Все таблицы и графики ниже строятся автоматически:

```bash
uv run lab3/analyze.py
```

Повторный замер одной конфигурации:

```bash
uv run lab3/benchmark.py v4-bytes /путь/m10m.txt --rows 10000000 --repeats 5
```

Для каждой конфигурации выполнялся прогрев, затем 5 запусков; для {largest_rows // 1_000_000} млн строк — не менее 3. Каждый запуск выполнялся отдельным процессом, вывод решения отбрасывался.

## Машина и версии

{machine_info()}.

{version_table.to_markdown(index=False)}

Хеши намеренно не выдуманы: после создания своей истории команда `git log --oneline -- versions` показывает их для таблицы.

## Версии и размер файла

{compact.round(4).to_markdown(index=False)}

`sys_share` — доля системного процессорного времени; `memory_bytes_per_row` — пиковая RSS, делённая на число входных строк, а не память, выделяемая на каждую строку алгоритмом.

![Медиана и min–max](figures/01_bar_versions.png)

На {largest_rows // 1_000_000} млн строк быстрее всего оказалась **{fastest['version']}**: {fastest['median_s']:.3f} с. Наибольший локальный вклад на этом размере дал шаг **{best_step['version']}** с ускорением {best_step['step_speedup']:.3f} раза относительно предыдущего.

![Распределение запусков](figures/02_runs_distribution.png)

Разброс показан отдельными точками и IQR; выводы опираются на медианы, а не на один удачный запуск.

![ECDF отклонений от медианы](figures/15_stability.png)

Чем круче кривая поднимается около нуля, тем больше запусков имеют малое отклонение от медианы своей конфигурации.

![Логарифмическое масштабирование](figures/03_scaling_loglog.png)

{scaling.round(4).to_markdown(index=False)}

Наклон `k` получен через `np.polyfit(log10(n), log10(t), 1)`. Значение около 1 соответствует линейному росту. `startup_ms` — свободный член отдельной линейной аппроксимации `t = a·n + b`, то есть оценка постоянных накладных расходов в миллисекундах.

![Запуски по версиям и размерам](figures/04_runs_facets.png)

![Связь времени и памяти](figures/07_metrics_scatter.png)

![Накопленное ускорение](figures/09_speedup_steps.png)

## Варианты размера блока

{variants.round(4).to_markdown(index=False)}

Минимальная медиана получена при блоке **{int(best_chunk['chunk_mb'])} МиБ**. Малые блоки увеличивают число операций чтения и объединения, а большие повышают пиковую память из-за одновременного существования блока и списка строк.

![Размер блока](figures/10_chunk_variants.png)

![Фасетный график параметра](figures/11_chunk_facet.png)

## Фазы и профили

{phase_table.round(4).to_markdown(index=False)}

Это отдельная инструментированная копия: вызовы `perf_counter()` на каждой строке замедляют её, поэтому эти секунды нельзя сравнивать напрямую с обычными запусками. Важны доли фаз. Профили всех версий сохранены в `results/profiles.csv`.

![Составные столбцы фаз](figures/06_phases_stacked.png)

![Тепловая карта профилей](figures/05_profile_heatmap.png)

При переходе к классу в профиле появляется `update`; отказ от отдельного `rstrip` сокращает строковые операции, а байтовая версия убирает декодирование каждой текстовой строки. Доли профилировщика не обязаны численно совпадать с фазами: cProfile добавляет собственные накладные расходы.

## Способы хранения статистики

{micro.round(4).to_markdown(index=False)}

Изменение времени полной программы, нс на входную строку (положительное значение — замедление). `slots_step_ns` показывает совместный эффект `__slots__` и отказа от лишнего `rstrip`, а не изолированный эффект только слотов:

{class_effects_frame.round(4).to_markdown(index=False)}

![Микробенчмарк классов](figures/13_microbenchmark.png)

Микробенчмарк изолирует `update`, а полная программа дополнительно читает файл и разбирает строки. Поэтому разница в нс на строку в реальной программе вычисляется по `summary.csv` и не обязана равна разнице изолированных вызовов. `__slots__` ограничивает набор атрибутов и меняет расход памяти, но не гарантирует ускорение каждой операции.

## Размер словаря

{stations.round(4).to_markdown(index=False)}

![Число станций](figures/12_station_counts.png)

Сравнение проведено для двух версий на одинаковых файлах по 1 млн строк и пяти значениях числа станций. По точкам и IQR видно, насколько стоимость хеширования и доступа к словарю зависит от числа ключей.

## Ресурсы во времени

![CPU и память](figures/08_resource_traces.png)

Синяя линия — сглаженная загрузка CPU, красная — RSS. Первая и итоговая версии используют построчное чтение и небольшой объём памяти под статистику станций; отдельный рост RSS от размера блока виден уже в таблице экспериментальной v5.

## Связь метрик и устойчивость

Корреляции вычисляются из сырых наблюдений `wall_s`, `cpu_s`, `sys_s`, `max_rss_mb`, `cpu_util` и сохраняются в `results/correlations.csv`; отклонения запуска считаются относительно медианы своей конфигурации и сохраняются в `results/stability.csv`. Наибольшие отклонения и коэффициенты вариации видны в `summary.csv`; возможные причины выбросов — фоновые процессы и состояние кеша ОС. Высокая корреляция `wall_s` и `cpu_s` означает, что метрики во многом дублируют друг друга; слабее связанные RSS и `sys_s` дают дополнительную информацию.

![Корреляция метрик](figures/14_correlations.png)

## Сравнение с сервером и итог

Сервер проверки из этой среды недоступен, поэтому серверные числа здесь не выдуманы. После проверки нужно добавить его время и сравнить порядок версий; различия обычно связаны с CPU, диском, ОС и нагрузкой.

Итог по локальным данным: лучшая итоговая конфигурация — **{fastest['version']}**, лучший исследованный блок — **{int(best_chunk['chunk_mb'])} МиБ**. Ускорение и рост памяти оцениваются вместе: минимальное время не отменяет компромисса по RSS. Отрицательные шаги, если их медианное `step_speedup` меньше 1, видны в сводной таблице и считаются результатом эксперимента, а не скрываются.
"""
    (ROOT / "lab3" / "README.md").write_text(content, encoding="utf-8")


def main() -> None:
    RESULTS.mkdir(parents=True, exist_ok=True)
    FIGURES.mkdir(parents=True, exist_ok=True)
    sns.set_theme(style="whitegrid")
    runs, summary = load_benchmarks()
    plot_core(runs, summary)
    variants = analyze_variants()
    stations = analyze_stations()
    phases = analyze_phases()
    analyze_profiles()
    micro, _ = analyze_micro()
    plot_traces()
    build_report(summary, variants, stations, phases, micro)
    print("Таблицы, графики и lab3/README.md обновлены.")


if __name__ == "__main__":
    main()
