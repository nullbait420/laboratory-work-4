import argparse
import os

import sys

from maze_io import MazeFormatError, parse_maze
from render import MazeAnimator, render_static_maze
from search import bfs, dfs_iterative, dfs_recursive


def _format_result(label, length, visited, path):
    if path is None:
        return f"{label} NO {visited}"
    return f"{label} {length} {visited} {path}"


def _run_dfs_with_animation(maze, anim_dir, fps, scale):
    anim = MazeAnimator(maze, anim_dir, scale=1)

    def on_dfs_step(event, idx):
        if event == "visit":
            anim.on_step("frontier", idx)
        elif event == "backtrack":
            anim.on_step("visited", idx)
        else:
            anim.on_step(event, idx)

    length, visited, path = dfs_iterative(maze, on_step=on_dfs_step)
    anim.animate_path(path, path_color_key="dfs")
    anim.build_video(os.path.join(anim_dir, "dfs.mp4"), fps=fps, video_scale=scale)
    return length, visited, path


def _run_bfs_with_animation(maze, anim_dir, fps, scale):
    anim = MazeAnimator(maze, anim_dir, scale=1)
    length, visited, path = bfs(maze, on_step=anim.on_step)
    anim.animate_path(path, path_color_key="bfs")
    anim.build_video(os.path.join(anim_dir, "bfs.mp4"), fps=fps, video_scale=scale)
    return length, visited, path


def main():
    parser = argparse.ArgumentParser(description="Поиск пути в лабиринте (DFS и BFS)")
    parser.add_argument("input_path", help="Путь к входному файлу лабиринта")
    parser.add_argument("output_path", help="Путь к выходному файлу")
    parser.add_argument(
        "--draw",
        metavar="PREFIX",
        help="Сохранить BMP-изображения путей с указанным префиксом имени",
    )
    parser.add_argument(
        "--animate",
        metavar="DIR",
        help="Сохранить кадры анимации (и MP4 при наличии ffmpeg) в папку",
    )
    parser.add_argument(
        "--scale",
        type=int,
        default=16,
        help="Размер одной клетки в пикселях для изображений и видео (по умолчанию 16)",
    )
    parser.add_argument(
        "--fps",
        type=int,
        default=24,
        help="Частота кадров видео при сборке через ffmpeg (по умолчанию 24)",
    )
    parser.add_argument(
        "--recursive",
        action="store_true",
        help="Использовать рекурсивный DFS вместо стекового",
    )

    args = parser.parse_args()

    out_dir = os.path.dirname(args.output_path)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)

    try:
        maze = parse_maze(args.input_path)
    except MazeFormatError as err:
        with open(args.output_path, "w", encoding="utf-8", newline="\n") as f:
            f.write(f"ERROR {err.line_num} {err.code}\n")
        return

    if args.animate:
        dfs_dir = os.path.join(args.animate, "dfs")
        bfs_dir = os.path.join(args.animate, "bfs")
        dfs_len, dfs_vis, dfs_path = _run_dfs_with_animation(
            maze, dfs_dir, args.fps, args.scale
        )
        bfs_len, bfs_vis, bfs_path = _run_bfs_with_animation(
            maze, bfs_dir, args.fps, args.scale
        )
    else:
        if args.recursive:
            dfs_len, dfs_vis, dfs_path = dfs_recursive(maze)
        else:
            dfs_len, dfs_vis, dfs_path = dfs_iterative(maze)
        bfs_len, bfs_vis, bfs_path = bfs(maze)

    lines = [
        _format_result("DFS", dfs_len, dfs_vis, dfs_path),
        _format_result("BFS", bfs_len, bfs_vis, bfs_path),
    ]
    with open(args.output_path, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")

    if args.draw:
        prefix = args.draw
        if prefix.lower().endswith(".bmp"):
            prefix = prefix[:-4]

        render_static_maze(
            maze,
            f"{prefix}_both.bmp",
            dfs_path=dfs_path,
            bfs_path=bfs_path,
            scale=args.scale,
        )
        render_static_maze(
            maze,
            f"{prefix}_dfs.bmp",
            dfs_path=dfs_path,
            scale=args.scale,
        )
        render_static_maze(
            maze,
            f"{prefix}_bfs.bmp",
            bfs_path=bfs_path,
            scale=args.scale,
        )


if __name__ == "__main__":
    main()