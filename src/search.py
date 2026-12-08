from collections import deque
from stack import Stack

WALL = 4


def _build_path(parent_dir, start_idx, exit_idx, cols):
    path = []
    cur = exit_idx
    while cur != start_idx:
        d = parent_dir[cur]
        path.append(d)
        if d == "U":
            cur += cols
        elif d == "D":
            cur -= cols
        elif d == "L":
            cur += 1
        elif d == "R":
            cur -= 1
    path.reverse()
    return "".join(path)


def _get_neighbors(v, rows, cols, order):
    r = v // cols
    c = v % cols
    neighbors = []
    for d in order:
        if d == "U" and r > 0:
            neighbors.append((d, v - cols))
        elif d == "D" and r + 1 < rows:
            neighbors.append((d, v + cols))
        elif d == "L" and c > 0:
            neighbors.append((d, v - 1))
        elif d == "R" and c + 1 < cols:
            neighbors.append((d, v + 1))
    return neighbors


def dfs_iterative(maze, on_step=None):
    rows = maze["rows"]
    cols = maze["cols"]
    grid = maze["grid"]
    order = maze["order"]
    start_idx = maze["start"]
    exit_idx = maze["exit"]

    total = rows * cols
    visited = bytearray(total)
    parent_dir = [None] * total

    visited[start_idx] = 1
    visited_count = 1
    if on_step is not None:
        on_step("visit", start_idx)

    if start_idx == exit_idx:
        return 0, 1, ""

    stack = Stack()
    stack.push([start_idx, 0])

    last_row = rows - 1
    last_col = cols - 1

    while stack:
        frame = stack.peek()
        v = frame[0]
        d_idx = frame[1]

        if d_idx == 4:
            stack.pop()
            if on_step is not None:
                on_step("backtrack", v)
            continue

        frame[1] = d_idx + 1
        d = order[d_idx]

        r = v // cols
        c = v % cols
        u = -1
        if d == "U" and r > 0:
            u = v - cols
        elif d == "D" and r < last_row:
            u = v + cols
        elif d == "L" and c > 0:
            u = v - 1
        elif d == "R" and c < last_col:
            u = v + 1

        if u != -1 and grid[u] != WALL and not visited[u]:
            visited[u] = 1
            visited_count += 1
            parent_dir[u] = d
            if on_step is not None:
                on_step("visit", u)

            if u == exit_idx:
                path = _build_path(parent_dir, start_idx, exit_idx, cols)
                return len(path), visited_count, path

            stack.push([u, 0])

    return None, visited_count, None


def dfs_recursive(maze):
    rows = maze["rows"]
    cols = maze["cols"]
    grid = maze["grid"]
    order = maze["order"]
    start_idx = maze["start"]
    exit_idx = maze["exit"]

    visited = bytearray(rows * cols)
    visited_count = 0
    path = []

    def _dfs(v):
        nonlocal visited_count
        visited[v] = 1
        visited_count += 1
        if v == exit_idx:
            return True

        for d, u in _get_neighbors(v, rows, cols, order):
            if grid[u] != WALL and not visited[u]:
                if _dfs(u):
                    path.append(d)
                    return True
        return False

    found = _dfs(start_idx)
    if not found:
        return None, visited_count, None

    path.reverse()
    result_path = "".join(path)
    return len(result_path), visited_count, result_path


def bfs(maze, on_step=None):
    rows = maze["rows"]
    cols = maze["cols"]
    grid = maze["grid"]
    order = maze["order"]
    start_idx = maze["start"]
    exit_idx = maze["exit"]

    total = rows * cols
    visited = bytearray(total)
    parent_dir = [None] * total

    visited[start_idx] = 1
    queue = deque([start_idx])
    visited_count = 0

    if on_step is not None:
        on_step("frontier", start_idx)

    last_row = rows - 1
    last_col = cols - 1

    while queue:
        v = queue.popleft()
        visited_count += 1
        if on_step is not None:
            on_step("visit", v)

        if v == exit_idx:
            path = _build_path(parent_dir, start_idx, exit_idx, cols)
            return len(path), visited_count, path

        r = v // cols
        c = v % cols
        for d in order:
            u = -1
            if d == "U" and r > 0:
                u = v - cols
            elif d == "D" and r < last_row:
                u = v + cols
            elif d == "L" and c > 0:
                u = v - 1
            elif d == "R" and c < last_col:
                u = v + 1

            if u != -1 and grid[u] != WALL and not visited[u]:
                visited[u] = 1
                parent_dir[u] = d
                queue.append(u)
                if on_step is not None:
                    on_step("frontier", u)

    return None, visited_count, None