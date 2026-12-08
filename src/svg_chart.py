import html
import os


def _format_num(val):
    if val >= 1_000_000:
        return f"{val / 1_000_000:.2f}M"
    if val >= 10_000:
        return f"{val / 1_000:.0f}k"
    if val >= 1_000:
        return f"{val / 1_000:.1f}k"
    if val >= 100:
        return f"{val:.0f}"
    if val >= 10:
        return f"{val:.1f}"
    return f"{val:.2f}"


def render_line_chart(
    filepath,
    title,
    subtitle,
    x_label,
    y_label,
    series_list,
    width=920,
    height=520,
):
    pad_left = 85
    pad_right = 35
    pad_top = 75
    pad_bottom = 65

    plot_w = width - pad_left - pad_right
    plot_h = height - pad_top - pad_bottom

    all_x = []
    all_y = []
    for s in series_list:
        for pt in s["points"]:
            all_x.append(pt["x"])
            all_y.append(pt["y"])
            if "y_max" in pt:
                all_y.append(pt["y_max"])
            if "y_min" in pt:
                all_y.append(pt["y_min"])

    if not all_x or not all_y:
        return

    x_min = 0.0
    x_max = max(all_x) * 1.05
    if x_max <= x_min:
        x_max = x_min + 1.0

    y_min = 0.0
    y_max = max(all_y) * 1.12
    if y_max <= y_min:
        y_max = y_min + 1.0

    def map_x(x):
        return pad_left + ((x - x_min) / (x_max - x_min)) * plot_w

    def map_y(y):
        return pad_top + plot_h - ((y - y_min) / (y_max - y_min)) * plot_h

    lines = [
        f'<svg xmlns="http://www.w3.org/2000/svg" width="{width}" height="{height}" '
        f'viewBox="0 0 {width} {height}">',
        '<rect width="100%" height="100%" fill="#ffffff"/>',
        f'<text x="{pad_left}" y="30" font-family="sans-serif" font-size="18" '
        f'font-weight="bold" fill="#1f2328">{html.escape(title)}</text>',
        f'<text x="{pad_left}" y="52" font-family="sans-serif" font-size="12" '
        f'fill="#656d76">{html.escape(subtitle)}</text>',
    ]

    ticks = 5
    for i in range(ticks + 1):
        frac = i / ticks
        yv = y_min + frac * (y_max - y_min)
        yp = map_y(yv)
        lines.append(
            f'<line x1="{pad_left}" y1="{yp:.2f}" x2="{width - pad_right}" '
            f'y2="{yp:.2f}" stroke="#e6ebf1" stroke-width="1"/>'
        )
        lines.append(
            f'<text x="{pad_left - 10}" y="{yp + 4:.2f}" text-anchor="end" '
            f'font-family="monospace" font-size="11" fill="#57606a">'
            f'{_format_num(yv)}</text>'
        )

        xv = x_min + frac * (x_max - x_min)
        xp = map_x(xv)
        lines.append(
            f'<line x1="{xp:.2f}" y1="{pad_top}" x2="{xp:.2f}" '
            f'y2="{pad_top + plot_h}" stroke="#e6ebf1" stroke-width="1"/>'
        )
        lines.append(
            f'<text x="{xp:.2f}" y="{pad_top + plot_h + 20}" text-anchor="middle" '
            f'font-family="monospace" font-size="11" fill="#57606a">'
            f'{_format_num(xv)}</text>'
        )

    lines.append(
        f'<line x1="{pad_left}" y1="{pad_top}" x2="{pad_left}" '
        f'y2="{pad_top + plot_h}" stroke="#8c959f" stroke-width="1.5"/>'
    )
    lines.append(
        f'<line x1="{pad_left}" y1="{pad_top + plot_h}" x2="{width - pad_right}" '
        f'y2="{pad_top + plot_h}" stroke="#8c959f" stroke-width="1.5"/>'
    )

    lines.append(
        f'<text x="{pad_left + plot_w / 2:.2f}" y="{height - 16}" text-anchor="middle" '
        f'font-family="sans-serif" font-size="13" fill="#1f2328">'
        f'{html.escape(x_label)}</text>'
    )
    lines.append(
        f'<text x="22" y="{pad_top + plot_h / 2:.2f}" text-anchor="middle" '
        f'font-family="sans-serif" font-size="13" fill="#1f2328" '
        f'transform="rotate(-90 22 {pad_top + plot_h / 2:.2f})">'
        f'{html.escape(y_label)}</text>'
    )

    for s in series_list:
        color = s["color"]
        pts = sorted(s["points"], key=lambda p: p["x"])
        poly_coords = []

        for pt in pts:
            px = map_x(pt["x"])
            py = map_y(pt["y"])
            poly_coords.append(f"{px:.2f},{py:.2f}")

            if "y_min" in pt and "y_max" in pt:
                py_min = map_y(pt["y_min"])
                py_max = map_y(pt["y_max"])
                lines.append(
                    f'<line x1="{px:.2f}" y1="{py_min:.2f}" x2="{px:.2f}" '
                    f'y2="{py_max:.2f}" stroke="{color}" stroke-width="1.2" '
                    f'opacity="0.55"/>'
                )
                lines.append(
                    f'<line x1="{px - 4:.2f}" y1="{py_min:.2f}" x2="{px + 4:.2f}" '
                    f'y2="{py_min:.2f}" stroke="{color}" stroke-width="1.2" '
                    f'opacity="0.55"/>'
                )
                lines.append(
                    f'<line x1="{px - 4:.2f}" y1="{py_max:.2f}" x2="{px + 4:.2f}" '
                    f'y2="{py_max:.2f}" stroke="{color}" stroke-width="1.2" '
                    f'opacity="0.55"/>'
                )

        if len(poly_coords) > 1:
            lines.append(
                f'<polyline fill="none" stroke="{color}" stroke-width="2.5" '
                f'points="{" ".join(poly_coords)}"/>'
            )

        for pt in pts:
            px = map_x(pt["x"])
            py = map_y(pt["y"])
            lines.append(
                f'<circle cx="{px:.2f}" cy="{py:.2f}" r="4" fill="{color}" '
                f'stroke="#ffffff" stroke-width="1.2"/>'
            )

    leg_x = pad_left + 16
    leg_y = pad_top + 14
    leg_w = 230
    leg_h = 16 + len(series_list) * 24
    lines.append(
        f'<rect x="{leg_x}" y="{leg_y}" width="{leg_w}" height="{leg_h}" '
        f'rx="6" fill="#ffffff" fill-opacity="0.92" stroke="#d0d7de"/>'
    )
    for idx, s in enumerate(series_list):
        cy = leg_y + 20 + idx * 24
        lines.append(
            f'<line x1="{leg_x + 12}" y1="{cy - 4}" x2="{leg_x + 34}" '
            f'y2="{cy - 4}" stroke="{s["color"]}" stroke-width="3"/>'
        )
        lines.append(
            f'<circle cx="{leg_x + 23}" cy="{cy - 4}" r="3.5" fill="{s["color"]}"/>'
        )
        lines.append(
            f'<text x="{leg_x + 44}" y="{cy}" font-family="sans-serif" '
            f'font-size="12" fill="#1f2328">{html.escape(s["name"])}</text>'
        )

    lines.append("</svg>")

    out_dir = os.path.dirname(filepath)
    if out_dir:
        os.makedirs(out_dir, exist_ok=True)
    with open(filepath, "w", encoding="utf-8", newline="\n") as f:
        f.write("\n".join(lines) + "\n")