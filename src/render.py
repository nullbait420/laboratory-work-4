import os
import shutil
import struct
import subprocess

COLORS = {
    4: (55, 65, 81),                            # wall
    2: (17, 24, 39),                            # pass
    10: (34, 197, 94),                          # start
    9: (239, 68, 68),                           # exit
    "visited": (30, 41, 59),                    # visited
    "frontier": (245, 158, 11),                 # DFS stack | BFS wave
    "dfs": ((251, 146, 60), (236, 72, 153)),    # DFS gradient: start -> exit
    "bfs": ((56, 189, 248), (45, 212, 191)),    # BFS gradient: start -> exit
    "both": (250, 204, 21),                     # DFS & BFS overlap
}

DIRS = {
    "U": (-1, 0),
    "D": (1, 0),
    "L": (0, -1),
    "R": (0, 1),
}


def _interpolate_color(color_spec, t):
    if not isinstance(color_spec[0], (tuple, list)):
        return color_spec

    t = max(0.0, min(1.0, t))
    (r1, g1, b1), (r2, g2, b2) = color_spec
    return (
        int(round(r1 + (r2 - r1) * t)),
        int(round(g1 + (g2 - g1) * t)),
        int(round(b1 + (b2 - b1) * t)),
    )


def _resolve_rgb(cell):
    if isinstance(cell, tuple) and len(cell) == 3 and isinstance(cell[0], int):
        return cell
    val = COLORS[cell]
    if isinstance(val[0], (tuple, list)):
        return val[0]
    return val


def write_bmp(filepath, rows, cols, state_grid, scale=16):
    out_w = cols * scale
    out_h = rows * scale
    row_bytes = out_w * 3
    pad = (4 - row_bytes % 4) % 4
    pixel_data_size = (row_bytes + pad) * out_h
    file_size = 54 + pixel_data_size

    header = struct.pack(
        "<2sIHHI IIIHHIIIIII",
        b"BM",
        file_size,
        0,
        0,
        54,
        40,
        out_w,
        out_h,
        1,
        24,
        0,
        pixel_data_size,
        2835,
        2835,
        0,
        0,
    )

    body = bytearray()
    padding = b"\x00" * pad

    for r in range(rows - 1, -1, -1):
        row_buf = bytearray()
        base = r * cols
        for c in range(cols):
            red, green, blue = _resolve_rgb(state_grid[base + c])
            bgr = bytes((blue, green, red))
            row_buf.extend(bgr * scale)
        row_buf.extend(padding)
        for _ in range(scale):
            body.extend(row_buf)

    with open(filepath, "wb") as f:
        f.write(header)
        f.write(body)


def _trace_path_indices(start_idx, cols, moves):
    r = start_idx // cols
    c = start_idx % cols
    indices = []
    for move in moves:
        dr, dc = DIRS[move]
        r += dr
        c += dc
        indices.append(r * cols + c)
    return indices


def _build_gradient_map(start_idx, cols, moves, color_spec):
    if not moves:
        return {}
    indices = _trace_path_indices(start_idx, cols, moves)
    denom = max(1, len(indices) - 1)
    color_map = {}
    for i, idx in enumerate(indices):
        color_map[idx] = _interpolate_color(color_spec, i / denom)
    return color_map


def render_static_maze(maze, filepath, dfs_path=None, bfs_path=None, scale=16):
    rows = maze["rows"]
    cols = maze["cols"]
    start_idx = maze["start"]
    exit_idx = maze["exit"]

    state_grid = list(maze["grid"])

    dfs_colors = _build_gradient_map(start_idx, cols, dfs_path, COLORS["dfs"])
    bfs_colors = _build_gradient_map(start_idx, cols, bfs_path, COLORS["bfs"])

    for idx in dfs_colors.keys() | bfs_colors.keys():
        if idx == start_idx or idx == exit_idx:
            continue
        if idx in dfs_colors and idx in bfs_colors:
            state_grid[idx] = "both"
        elif idx in dfs_colors:
            state_grid[idx] = dfs_colors[idx]
        else:
            state_grid[idx] = bfs_colors[idx]

    parent_dir = os.path.dirname(filepath)
    if parent_dir:
        os.makedirs(parent_dir, exist_ok=True)

    write_bmp(filepath, rows, cols, state_grid, scale=scale)


class MazeAnimator:
    def __init__(self, maze, out_dir, step_skip=None, scale=1):
        self.rows = maze["rows"]
        self.cols = maze["cols"]
        self.start_idx = maze["start"]
        self.exit_idx = maze["exit"]
        self.state_grid = list(maze["grid"])
        self.out_dir = out_dir
        self.scale = scale

        if step_skip is None:
            self.step_skip = max(1, (self.rows * self.cols) // 250)
        else:
            self.step_skip = max(1, step_skip)

        self.step_counter = 0
        self.frame_idx = 0
        os.makedirs(out_dir, exist_ok=True)
        self._save_frame()

    def _save_frame(self):
        filename = f"frame_{self.frame_idx:05d}.bmp"
        filepath = os.path.join(self.out_dir, filename)
        write_bmp(filepath, self.rows, self.cols, self.state_grid, scale=self.scale)
        self.frame_idx += 1

    def on_step(self, event, idx):
        if idx != self.start_idx and idx != self.exit_idx:
            if event == "frontier":
                self.state_grid[idx] = "frontier"
            elif event == "visit":
                self.state_grid[idx] = "visited"
            elif event == "backtrack":
                self.state_grid[idx] = "visited"

        if self.step_counter % self.step_skip == 0:
            self._save_frame()
        self.step_counter += 1

    def animate_path(self, moves, path_color_key="dfs"):
        self._save_frame()
        if moves:
            indices = _trace_path_indices(self.start_idx, self.cols, moves)
            denom = max(1, len(indices) - 1)
            color_spec = COLORS[path_color_key]
            for i, idx in enumerate(indices):
                if idx != self.start_idx and idx != self.exit_idx:
                    self.state_grid[idx] = _interpolate_color(color_spec, i / denom)
                self._save_frame()

        for _ in range(15):
            self._save_frame()

    def build_video(self, output_mp4, fps=24, video_scale=16):
        if shutil.which("ffmpeg") is None:
            return False

        total_scale = max(1, video_scale // self.scale)
        cmd = [
            "ffmpeg",
            "-y",
            "-framerate",
            str(fps),
            "-i",
            os.path.join(self.out_dir, "frame_%05d.bmp"),
            "-vf",
            f"scale=iw*{total_scale}:ih*{total_scale}:flags=neighbor",
            "-c:v",
            "libx264",
            "-pix_fmt",
            "yuv420p",
            output_mp4,
        ]
        subprocess.run(
            cmd,
            check=True,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        return True