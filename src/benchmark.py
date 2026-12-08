import argparse
import os
import random
import sys
import time

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
if SCRIPT_DIR not in sys.path:
    sys.path.insert(0, SCRIPT_DIR)

from maze_io import parse_maze
from search import bfs, dfs_iterative, dfs_recursive
from svg_chart import render_line_chart

DEFAULT_SIZES = [
    (32, 32),
    (64, 32),
    (64, 64),
    (128, 64),
    (128, 128),
    (256, 128),
    (256, 256),
    (512, 256),
    (512, 512),
    (1024, 512),
    (1024, 1024),
]


def generate_maze_in_memory(rows, cols, seed, loops=0.2, order="URLD"):
    rng = random.Random(seed)
    grid = bytearray([4] * (rows * cols))

    max_odd_r = rows - 2 if rows % 2 == 1 else rows - 3
    max_odd_c = cols - 2 if cols % 2 == 1 else cols - 3

    start_r, start_c = 1, 1
    grid[start_r * cols + start_c] = 2
    stack = [(start_r, start_c)]
    dirs = [(-2, 0), (2, 0), (0, -2), (0, 2)]

    while stack:
        r, c = stack[-1]
        candidates = []
        for dr, dc in dirs:
            nr = r + dr
            nc = c + dc
            if 1 <= nr <= max_odd_r and 1 <= nc <= max_odd_c:
                if grid[nr * cols + nc] == 4:
                    candidates.append((nr, nc))

        if not candidates:
            stack.pop()
            continue

        nr, nc = rng.choice(candidates)
        grid[((r + nr) // 2) * cols + ((c + nc) // 2)] = 2
        grid[nr * cols + nc] = 2
        stack.append((nr, nc))

    if loops > 0.0:
        for r in range(1, max_odd_r + 1):
            for c in range(1, max_odd_c + 1):
                idx = r * cols + c
                if grid[idx] != 4:
                    continue
                horiz_open = (
                    c > 1
                    and c < max_odd_c
                    and grid[idx - 1] == 2
                    and grid[idx + 1] == 2
                )
                vert_open = (
                    r > 1
                    and r < max_odd_r
                    and grid[idx - cols] == 2
                    and grid[idx + cols] == 2
                )
                if (horiz_open or vert_open) and rng.random() < loops:
                    grid[idx] = 2

    start_idx = start_r * cols + start_c
    exit_idx = max_odd_r * cols + max_odd_c
    grid[start_idx] = 10
    grid[exit_idx] = 9

    return {
        "order": order,
        "rows": rows,
        "cols": cols,
        "grid": grid,
        "start": start_idx,
        "exit": exit_idx,
    }


def count_ve(maze):
    rows = maze["rows"]
    cols = maze["cols"]
    grid = maze["grid"]
    v = 0
    e = 0
    for r in range(rows):
        base = r * cols
        for c in range(cols):
            idx = base + c
            if grid[idx] != 4:
                v += 1
                if c + 1 < cols and grid[idx + 1] != 4:
                    e += 1
                if r + 1 < rows and grid[idx + cols] != 4:
                    e += 1
    return v, e


def _calc_stats(samples_sec):
    ordered = sorted(samples_sec)
    n = len(ordered)
    if n % 2 == 1:
        median = ordered[n // 2]
    else:
        median = (ordered[n // 2 - 1] + ordered[n // 2]) / 2.0

    return {
        "median_ms": median * 1000.0,
        "min_ms": ordered[0] * 1000.0,
        "max_ms": ordered[-1] * 1000.0,
    }


def measure_algorithm(fn, maze, warmup, repeats):
    checksum = 0
    try:
        for _ in range(warmup):
            length, visited, path = fn(maze)
            checksum ^= (length or 0) * 1315423911 + visited

        timings = []
        for _ in range(repeats):
            t0 = time.perf_counter()
            length, visited, path = fn(maze)
            t1 = time.perf_counter()
            timings.append(t1 - t0)
            checksum ^= (length or 0) * 2654435761 + visited + (len(path) if path else 0)
    except RecursionError:
        return None, 0

    return _calc_stats(timings), checksum


def _fmt_cell(stats):
    if stats is None:
        return "—"
    if stats == "ERR":
        return "RecursionError"
    return f"{stats['median_ms']:.2f} [{stats['min_ms']:.1f}-{stats['max_ms']:.1f}]"


def main():
    parser = argparse.ArgumentParser(description="Бенчмарк DFS и BFS по протоколу")

    source_group = parser.add_mutually_exclusive_group()
    source_group.add_argument(
        "--gen",
        action="store_true",
        help="Генерировать серию лабиринтов в памяти (режим по умолчанию)",
    )
    source_group.add_argument(
        "--file",
        metavar="PATH",
        help="Замерить один конкретный файл лабиринта",
    )
    source_group.add_argument(
        "--dir",
        metavar="PATH",
        help="Замерить все лабиринты в указанной папке",
    )

    parser.add_argument(
        "--dfs",
        choices=["both", "stack", "rec"],
        default="both",
        help="Режим DFS: both (оба столбца, по умолчанию), stack или rec",
    )
    parser.add_argument("--seed", type=int, default=562133, help="Seed для --gen")
    parser.add_argument("--loops", type=float, default=0.2, help="Доля петель для --gen")
    parser.add_argument("--order", default="URLD", help="Порядок обхода для --gen")
    parser.add_argument("--warmup", type=int, default=3, help="Холостые прогоны (>=3)")
    parser.add_argument("--repeats", type=int, default=9, help="Число замеров (>=7)")
    parser.add_argument("--out-dir", default="bench_results", help="Папка для SVG-графика")
    args = parser.parse_args()

    if args.warmup < 3:
        parser.error("По протоколу число холостых прогонов (--warmup) должно быть >= 3")
    if args.repeats < 7:
        parser.error("По протоколу число замеров (--repeats) должно быть >= 7")

    items = []
    if args.file:
        items.append((os.path.basename(args.file), parse_maze(args.file)))
    elif args.dir:
        names = sorted(
            f for f in os.listdir(args.dir) if f.endswith(".in") or f.endswith(".txt")
        )
        for name in names:
            items.append((name, parse_maze(os.path.join(args.dir, name))))
        items.sort(key=lambda pair: pair[1]["rows"] * pair[1]["cols"])
    else:
        for idx, (cols, rows) in enumerate(DEFAULT_SIZES):
            maze = generate_maze_in_memory(
                rows,
                cols,
                seed=args.seed + idx,
                loops=args.loops,
                order=args.order,
            )
            items.append((f"{cols}x{rows}", maze))

    run_stack = args.dfs in ("both", "stack")
    run_rec = args.dfs in ("both", "rec")

    print("-" * 124)
    print(
        f"{'Лабиринт':<13} | {'V + E':>9} | "
        f"{'DFS стек, мс':<19} | {'DFS рек., мс':<19} | {'BFS, мс':<19} | "
        f"{'t / (V + E), мс (стек / рек / BFS)':<30}"
    )
    print("-" * 124)

    total_checksum = 0
    stack_time_pts = []
    rec_time_pts = []
    bfs_time_pts = []

    valid_points = 0
    first_rec_crash = None

    for label, maze in items:
        total_cells = maze["rows"] * maze["cols"]
        v, e = count_ve(maze)
        ve = max(1, v + e)

        st_stack = None
        if run_stack:
            st_stack, c1 = measure_algorithm(dfs_iterative, maze, args.warmup, args.repeats)
            total_checksum ^= c1

        st_rec = None
        rec_crashed = False
        if run_rec:
            st_rec, c2 = measure_algorithm(dfs_recursive, maze, args.warmup, args.repeats)
            if st_rec is None:
                rec_crashed = True
                if first_rec_crash is None:
                    first_rec_crash = (label, total_cells)
            else:
                total_checksum ^= c2

        st_bfs, c3 = measure_algorithm(bfs, maze, args.warmup, args.repeats)
        total_checksum ^= c3

        ref_dfs = st_stack if st_stack is not None else st_rec
        if ref_dfs is not None and ref_dfs["median_ms"] > 10.0 and st_bfs["median_ms"] > 10.0:
            valid_points += 1
            mark = "*"
        else:
            mark = " "

        ratio_stack_str = "—"
        if st_stack is not None:
            ratio_stack = st_stack["median_ms"] / ve
            ratio_stack_str = f"{ratio_stack:.2e}"
            stack_time_pts.append(
                {
                    "x": total_cells,
                    "y": st_stack["median_ms"],
                    "y_min": st_stack["min_ms"],
                    "y_max": st_stack["max_ms"],
                }
            )

        ratio_rec_str = "—"
        if st_rec is not None:
            ratio_rec = st_rec["median_ms"] / ve
            ratio_rec_str = f"{ratio_rec:.2e}"
            rec_time_pts.append(
                {
                    "x": total_cells,
                    "y": st_rec["median_ms"],
                    "y_min": st_rec["min_ms"],
                    "y_max": st_rec["max_ms"],
                }
            )

        ratio_bfs = st_bfs["median_ms"] / ve
        bfs_time_pts.append(
            {
                "x": total_cells,
                "y": st_bfs["median_ms"],
                "y_min": st_bfs["min_ms"],
                "y_max": st_bfs["max_ms"],
            }
        )

        rec_display = "ERR" if rec_crashed else st_rec
        ratio_col = f"{ratio_stack_str} / {ratio_rec_str} / {ratio_bfs:.2e}"

        print(
            f"{mark}{label:<12} | {ve:>9} | "
            f"{_fmt_cell(st_stack):<19} | {_fmt_cell(rec_display):<19} | {_fmt_cell(st_bfs):<19} | "
            f"{ratio_col:<30}"
        )

    print("-" * 124)
    print(f"* Точек > 10 мс: {valid_points} | Контрольная сумма: {total_checksum}")
    if first_rec_crash is not None:
        print(
            f"Предел рекурсии (limit={sys.getrecursionlimit()}): "
            f"RecursionError начиная с {first_rec_crash[0]} (клеток = {first_rec_crash[1]})"
        )

    if len(items) >= 2:
        time_series = []
        if stack_time_pts:
            time_series.append({"name": "DFS (явный стек)", "color": "#8250df", "points": stack_time_pts})
        if rec_time_pts:
            time_series.append({"name": "DFS (рекурсия)", "color": "#e16f24", "points": rec_time_pts})
        if bfs_time_pts:
            time_series.append({"name": "BFS (очередь)", "color": "#0969da", "points": bfs_time_pts})

        chart_path = os.path.join(args.out_dir, "time_vs_cells.svg")
        render_line_chart(
            chart_path,
            title="Время поиска пути в лабиринте: DFS vs BFS",
            subtitle=f"Медиана [мин-макс] по {args.repeats} прогонам (warmup={args.warmup})",
            x_label="Число клеток поля",
            y_label="Время выполнения (мс)",
            series_list=time_series,
        )
        print(f"График сохранён: {chart_path}")


if __name__ == "__main__":
    main()