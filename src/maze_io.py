VALID_CODES = {
    "4": 4,
    "2": 2,
    "10": 10,
    "9": 9,
}
REQUIRED_DIRS = set("UDLR")


class MazeFormatError(Exception):
    def __init__(self, line_num, code):
        self.line_num = line_num
        self.code = code
        super().__init__(f"ERROR {line_num} {code}")


def parse_maze(filepath):
    order = None
    width = None
    rows = 0
    grid = bytearray()
    start_idx = None
    exit_idx = None
    total_lines = 0

    with open(filepath, "r", encoding="utf-8", newline="\n") as f:
        for line_num, raw_line in enumerate(f, 1):
            total_lines = line_num
            tokens = raw_line.split()
            if not tokens:
                continue

            if order is None:
                if (
                    len(tokens) != 2
                    or tokens[0] != "ORDER"
                    or len(tokens[1]) != 4
                    or set(tokens[1]) != REQUIRED_DIRS
                ):
                    raise MazeFormatError(line_num, "bad_header")
                order = tokens[1]
                continue

            row_values = []
            for tok in tokens:
                val = VALID_CODES.get(tok)
                if val is None:
                    raise MazeFormatError(line_num, "bad_row")
                row_values.append(val)

            if width is None:
                width = len(row_values)
            elif len(row_values) != width:
                raise MazeFormatError(line_num, "bad_row")

            base_idx = rows * width
            for col, val in enumerate(row_values):
                if val == 10:
                    if start_idx is not None:
                        raise MazeFormatError(line_num, "bad_markers")
                    start_idx = base_idx + col
                elif val == 9:
                    if exit_idx is not None:
                        raise MazeFormatError(line_num, "bad_markers")
                    exit_idx = base_idx + col

            grid.extend(row_values)
            rows += 1

    if order is None:
        raise MazeFormatError(total_lines + 1, "bad_header")

    if start_idx is None or exit_idx is None:
        raise MazeFormatError(total_lines + 1, "bad_markers")

    return {
        "order": order,
        "rows": rows,
        "cols": width,
        "grid": grid,
        "start": start_idx,
        "exit": exit_idx,
    }