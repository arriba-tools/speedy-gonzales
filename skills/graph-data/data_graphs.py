"""Shared SVG drawing primitives for data graphs.

Canonical copy: skills/graph-data/data_graphs.py in
github.com/arriba-tools/speedy-gonzales. Projects vendor this file next to their
graph scripts, edit the canonical copy and copy it back out rather than
changing a vendored one. Standard library only.

    from data_graphs import GRID, INK, SERIES, Svg, footnote, marker
"""

import math
import platform
import statistics
import subprocess
import sys
import textwrap
import zlib

SURFACE = "#fcfcfb"
INK = "#0b0b0b"
INK_SOFT = "#52514e"
GRID = "#e7e6e2"
WARN = "#c98500"
OUTLINE = "#138a9d"
FILL_INK = "#111111"  # Text on a colored fill. It must differ from INK, which dark mode swaps.
# Categorical slots in fixed order, assigned by series position, never cycled.
# The neutral last slot is for a series of least interest, order inputs so.
SERIES = ["#2a78d6", "#eb6834", "#1baf7a", "#eda100",
          "#e87ba4", "#008300", "#4a3aa7", "#e34948", "#a6339a", "#7a7668"]

# Dark-mode counterparts, the same hues re-stepped for the dark surface.
# Colors absent here keep their light value in both modes.
DARK = {
    SURFACE: "#201f1d",
    INK: "#e8e6e3",
    INK_SOFT: "#a8a49d",
    GRID: "#343230",
    WARN: "#d69a2d",
    OUTLINE: "#17a2b8",
    "#eb6834": "#dd5c26",
    "#eda100": "#c08800",
    "#e87ba4": "#d1678f",
    "#4a3aa7": "#7263cf",
    "#a6339a": "#c257b5",
    "#7a7668": "#948e82",
}

SHAPES = ["circle", "square", "diamond", "triangle", "cross", "triangle-down"]


def esc(s):
    return s.replace("&", "&amp;").replace("<", "&lt;").replace(">", "&gt;")


def fmt_speed(bps):
    if bps >= 1e9:
        return f"{bps / 1e9:.2f} GB/s"
    return f"{bps / 1e6:.0f} MB/s"


def fmt_bytes(n):
    if n >= 1048576:
        return f"{n // 1048576}M"
    if n >= 1024:
        return f"{n // 1024}K"
    return str(n)


def fmt_mem(b):
    if b >= 1048576:
        return f"{b / 1048576:.2f} MiB"
    return f"{b / 1024:.1f} KiB"


def fmt_pct(d):
    """Signed percentage change, the only way changes are presented."""
    # A change just short of -100% keeps the digits that say something is left
    digits = next((n for n in range(1, 5) if d > -100 and round(d, n) != -100), 1)
    # Adding zero turns a rounded -0.0 into 0.0
    return f"{round(d, digits) + 0.0:+.{digits}f}%"


def pct(v, base):
    """Change from base to v as fmt_pct text, empty without a base."""
    return fmt_pct((v - base) / base * 100) if base else ""


def text_width(s, size=12):
    """Rough rendered width of s in system-ui at size px, for layout."""
    return len(s) * size * 0.58


class Svg:
    """Collects body elements; the height is decided at finish time.

    surface and dark_surface override the background for light and dark mode.
    Everything drawn in SURFACE, such as marker rings and segment gaps,
    follows the override, so draw with SURFACE and pass the colors here.
    """

    def __init__(self, width, surface=SURFACE, dark_surface=DARK[SURFACE]):
        self.w = width
        self.parts = []
        self.surface = surface
        self.dark_surface = dark_surface

    def add(self, s):
        self.parts.append(s)

    def text(self, x, y, s, size=12, fill=INK_SOFT, anchor="start", weight="normal",
             tabular=False):
        # Tabular figures keep numbers in a column aligned digit for digit
        num = ' font-variant-numeric="tabular-nums"' if tabular else ""
        self.add(f'<text x="{x:.1f}" y="{y:.1f}" font-size="{size}" fill="{fill}" '
                 f'text-anchor="{anchor}" font-weight="{weight}"{num}>{esc(s)}</text>')

    def line(self, x1, y1, x2, y2, stroke, width=1):
        self.add(f'<line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2:.1f}" y2="{y2:.1f}" '
                 f'stroke="{stroke}" stroke-width="{width}"/>')

    def finish(self, height):
        parts = self.parts
        dark = {**DARK, SURFACE: self.dark_surface}
        if self.surface != SURFACE:
            parts = [p.replace(f'"{SURFACE}"', f'"{self.surface}"') for p in parts]
            dark[self.surface] = dark.pop(SURFACE)
        # Attribute selectors outrank presentation attributes, so dark mode
        # swaps every themed color in place without touching the body markup.
        rules = "".join(f'[fill="{l}"]{{fill:{d}}}[stroke="{l}"]{{stroke:{d}}}'
                        for l, d in dark.items())
        header = [
            f'<svg xmlns="http://www.w3.org/2000/svg" width="{self.w}" '
            f'height="{height}" viewBox="0 0 {self.w} {height}" '
            f'font-family="system-ui, sans-serif">',
            f'<style>@media (prefers-color-scheme: dark){{{rules}}}</style>',
            f'<rect width="{self.w}" height="{height}" fill="{self.surface}"/>']
        if any("url(#heat-" in p for p in parts):
            header.append(heat_stripes())
        return "\n".join(header + parts + ["</svg>"]) + "\n"


def marker(svg, shape, x, y, color, title):
    """11px marker with a 2px surface ring and a hover title."""
    r = 5.5
    ring = f'stroke="{SURFACE}" stroke-width="2"'
    if shape == "circle":
        body = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{r}" fill="{color}" {ring}/>'
    elif shape == "square":
        body = (f'<rect x="{x - r:.1f}" y="{y - r:.1f}" width="{2 * r:.1f}" '
                f'height="{2 * r:.1f}" fill="{color}" {ring}/>')
    elif shape == "diamond":
        pts = f"{x:.1f},{y - r - 1:.1f} {x + r + 1:.1f},{y:.1f} {x:.1f},{y + r + 1:.1f} {x - r - 1:.1f},{y:.1f}"
        body = f'<polygon points="{pts}" fill="{color}" {ring}/>'
    elif shape == "triangle":
        pts = f"{x:.1f},{y - r - 1:.1f} {x + r + 1:.1f},{y + r:.1f} {x - r - 1:.1f},{y + r:.1f}"
        body = f'<polygon points="{pts}" fill="{color}" {ring}/>'
    elif shape == "cross":
        a, c = 2.2, r + 1
        pts = " ".join(f"{x + dx:.1f},{y + dy:.1f}" for dx, dy in (
            (-a, -c), (a, -c), (a, -a), (c, -a), (c, a), (a, a),
            (a, c), (-a, c), (-a, a), (-c, a), (-c, -a), (-a, -a)))
        body = f'<polygon points="{pts}" fill="{color}" {ring}/>'
    else:  # triangle-down
        pts = f"{x:.1f},{y + r + 1:.1f} {x + r + 1:.1f},{y - r:.1f} {x - r - 1:.1f},{y - r:.1f}"
        body = f'<polygon points="{pts}" fill="{color}" {ring}/>'
    svg.add(f"<g>{body}<title>{esc(title)}</title></g>")


def dodge_markers(series_pts, step=5.0, tol=3.0):
    """Spread markers that would sit on top of each other.

    series_pts maps a series index to {slot: (x, y)}. Series within tol
    pixels of the same y at a slot are moved step pixels apart, the lower
    series index to the left, so series sharing a value all stay visible.
    The lines keep the true x.
    """
    out = {i: dict(pts) for i, pts in series_pts.items()}
    slots = set().union(*(set(pts) for pts in series_pts.values())) if series_pts else set()
    for slot in slots:
        stacked = sorted((pts[slot][1], i) for i, pts in series_pts.items() if slot in pts)
        cluster = []
        for y, i in stacked:
            if cluster and y - cluster[-1][0] > tol:
                spread_cluster(out, slot, [c for _, c in cluster], step)
                cluster = []
            cluster.append((y, i))
        if cluster:
            spread_cluster(out, slot, [c for _, c in cluster], step)
    return out


def spread_cluster(out, slot, members, step):
    members = sorted(members)
    for q, i in enumerate(members):
        x, y = out[i][slot]
        out[i][slot] = (x + (q - (len(members) - 1) / 2) * step, y)


def better_arrow(svg, x1, y1, x2, y2, label="better"):
    """Semi-transparent direction-of-better hint with a label along the shaft,
    "better" for a corner of a two-axis chart, "faster" or "smaller" for one axis."""
    ln = math.hypot(x2 - x1, y2 - y1)
    ux, uy = (x2 - x1) / ln, (y2 - y1) / ln
    head = (f"{x2:.1f},{y2:.1f} "
            f"{x2 - 9 * ux - 4 * uy:.1f},{y2 - 9 * uy + 4 * ux:.1f} "
            f"{x2 - 9 * ux + 4 * uy:.1f},{y2 - 9 * uy - 4 * ux:.1f}")
    mx, my = (x1 + x2) / 2, (y1 + y2) / 2
    ang = math.degrees(math.atan2(y2 - y1, x2 - x1))
    if ang > 90 or ang < -90:
        ang += 180  # keep the label reading left to right
    svg.add(f'<g opacity="0.35"><line x1="{x1:.1f}" y1="{y1:.1f}" x2="{x2 - 6 * ux:.1f}" '
            f'y2="{y2 - 6 * uy:.1f}" stroke="{INK_SOFT}" stroke-width="2"/>'
            f'<polygon points="{head}" fill="{INK_SOFT}"/>'
            f'<text x="{mx:.1f}" y="{my - 7:.1f}" font-size="11" fill="{INK_SOFT}" '
            f'text-anchor="middle" transform="rotate({ang:.1f} {mx:.1f} {my:.1f})">'
            f'{esc(label)}</text></g>')


def better_hint(svg, x, y, w, h, where="corner", label="better", reverse=False):
    """better_arrow placed against the plot box at (x, y, w, h).

    corner: diagonal up and right inside the top right of the plot, for
            charts where better is a corner (faster and smaller).
    axis:   horizontal, extending the x axis past its right end, for a
            horizontal measure on a plot with an x title. Leave about 80px
            of margin there.
    below:  horizontal under the left end of the box, for bar columns and
            timelines without an x title beneath them.
    right:  vertical in the margin right of the plot, for one vertical
            measure. Leave about 30px of margin there.
    inside: vertical inside the plot's right edge, when there's no margin
            and the top right of the plot is empty.
    reverse points the arrow the other way, for lower-is-better measures.
    """
    if where == "corner":
        pts = (x + w - 128, y + 82, x + w - 40, y + 24)
    elif where == "axis":
        pts = (x + w + 12, y + h, x + w + 76, y + h)
    elif where == "below":
        pts = (x, y + h + 14, x + 64, y + h + 14)
    elif where == "right":
        pts = (x + w + 18, y + 92, x + w + 18, y + 30)
    elif where == "inside":
        pts = (x + w - 14, y + 90, x + w - 14, y + 20)
    else:
        raise ValueError(f"unknown better_hint placement {where!r}")
    if reverse:
        pts = pts[2:] + pts[:2]
    better_arrow(svg, *pts, label=label)


def legend(svg, right, y, items, mark="\u25cf"):
    """Dots and labels right-aligned at right, items as (label, color). Pass mark="\u25a0"
    for squares, when the colors are those of bars.

    The row is one text run, so each dot stays beside its own label whatever
    widths the font gives the labels.
    """
    run = "".join(
        f'<tspan dx="{16 if k else 0}" font-size="14" fill="{color}">{esc(mark)}</tspan>'
        f'<tspan dx="5" fill="{INK}">{esc(label)}</tspan>'
        for k, (label, color) in enumerate(items))
    svg.add(f'<text x="{right:.1f}" y="{y}" font-size="11" text-anchor="end">{run}</text>')


def caption(svg, x, y, title, sub):
    """Panel title and subtitle, returns the first content baseline."""
    svg.text(x, y, title, size=12, fill=INK)
    svg.text(x, y + 16, sub, size=10)
    return y + 46


def bar_path(x, y, w, h):
    """Horizontal bar with a 4px rounded data end, square at the baseline."""
    r = min(4, w / 2)
    return (f"M{x:.1f} {y:.1f} h{w - r:.1f} a{r} {r} 0 0 1 {r} {r} v{h - 2 * r:.1f} "
            f"a{r} {r} 0 0 1 {-r} {r} h{-(w - r):.1f} z")


def segment(svg, x0, x1, y, h, fill, tip, label=None, ink=None, stroke=None, opacity=None):
    """A stacked or timeline segment with a 2px surface gap after it, labeled when it fits.

    label is a list of candidate texts, longest first, the first that fits is
    drawn. ink is the label color, pick it for contrast with fill. The default
    doesn't change with the theme since it sits on the fill, except over a
    see-through fill, where the surface shows.
    """
    ink = ink or (FILL_INK if opacity is None else INK)
    w = x1 - x0
    if w < 0.5:
        return
    edge = ""
    if stroke:
        # Inset by half the stroke so the segment spans exactly its extent
        x0, w, y, h = x0 + 0.75, w - 1.5, y + 0.75, h - 1.5
        edge = f' stroke="{stroke}" stroke-width="1.5"'
    if opacity is not None:
        edge += f' fill-opacity="{opacity}"'
    svg.add(f'<rect x="{x0:.1f}" y="{y:.2f}" width="{max(w - 2, 0.5):.1f}" height="{h:.2f}" '
            f'rx="2" fill="{fill}"{edge}><title>{esc(tip)}</title></rect>')
    for text in label or []:
        if w - 2 > text_width(text, 10) + 10:
            svg.text(x0 + (w - 2) / 2, y + h / 2 + 3.5, text, size=10, fill=ink,
                     anchor="middle", tabular=True)
            break


CHANGE_ROW = 26


def change_bars(svg, x, y, w, rows, columns=(), lower_better=True, better="faster",
                worse="slower", kind="Workload"):
    """The percent change of each row as a bar from zero, beside columns of figures.

    rows are (label, change, cells), the change being a percentage, or a text such as "failed" for a
    row without one. cells are texts, one for each heading in columns. kind heads the labels.

    A better change grows to the right whichever its sign, and a worse one to the left in another
    color. better and worse name the two sides in the heading. All rows share one scale. Draws its
    own headings, which need no axis, arrow or legend. Returns the bottom.
    """
    if any(len(cells) != len(columns) for _, _, cells in rows):
        raise ValueError("every row needs a cell for each column")
    sizes = [None if isinstance(c, str) else -c if lower_better else c for _, c, _ in rows]
    texts = [c if isinstance(c, str) else fmt_pct(c) for _, c, _ in rows]
    right = max([s for s in sizes if s is not None] + [0])
    left = max([-s for s in sizes if s is not None] + [0])
    label_w = max(text_width(s, 12) for s in [kind] + [label for label, _, _ in rows]) + 24
    widths = [max(text_width(s, 11) for s in [head] + [cells[k] for _, _, cells in rows]) + 20
              for k, head in enumerate(columns)]
    # Room for a bar's text past its end, and for the heading of a side with short bars
    pad = max([text_width(t, 11) for t in texts] +
              [text_width(f"{s} \u2192", 11) for s in (better, worse)]) + 14
    x0, x1 = x + label_w, x + w - sum(widths)
    room = x1 - x0 - pad * (2 if left else 1)
    if room < 160:
        raise ValueError(f"no room for the bars, make w at least {math.ceil(w + 160 - room)}")
    scale = room / ((left + right) or 1)
    zero = x0 + (pad + left * scale if left else 0)

    svg.line(x, y - 12, x + w, y - 12, GRID, 2)
    svg.text(x, y + 6, kind, size=11)
    svg.text(zero, y + 6, f"{better} \u2192", size=11)
    if left:
        svg.text(zero - 10, y + 6, f"\u2190 {worse}", size=11, anchor="end")
    ends = [x1 + sum(widths[:k + 1]) for k in range(len(widths))]
    for cx, head in zip(ends, columns):
        svg.text(cx, y + 6, head, size=11, anchor="end")

    top = y + 16
    for k, ((label, _, cells), size, text) in enumerate(zip(rows, sizes, texts)):
        cy = top + CHANGE_ROW * (k + 0.5)
        svg.line(x, cy + CHANGE_ROW / 2, x + w, cy + CHANGE_ROW / 2, GRID)
        svg.text(x, cy + 4, label, size=12, fill=INK, weight="bold")
        length, side = abs(size or 0) * scale, -1 if (size or 0) < 0 else 1
        if length >= 0.5:
            svg.add(f'<path transform="translate({zero:.1f} {cy:.1f}) scale({side} 1)" '
                    f'd="{bar_path(0, -7, length, 14)}" fill="{SERIES[0 if side > 0 else 1]}">'
                    f'<title>{esc(f"{label}: {text}")}</title></path>')
        svg.text(zero + side * (length + 6), cy + 4, text, size=11,
                 fill=INK_SOFT if size is None else INK, anchor="start" if side > 0 else "end",
                 weight="normal" if size is None else "bold", tabular=True)
        for cx, cell in zip(ends, cells):
            svg.text(cx, cy + 4, cell, size=11, anchor="end", tabular=True)
    bottom = top + CHANGE_ROW * len(rows)
    svg.line(zero, top, zero, bottom, INK_SOFT)
    return bottom


# Heatmap cells: green when better, red when worse, plain inside the noise
HEAT_BETTER, HEAT_WORSE = SERIES[2], SERIES[7]
# Fill opacity by size of change, largest step first
HEAT_STEPS = ((25.0, "0.62"), (10.0, "0.40"), (0.0, "0.20"))


def heat_stripes():
    """Diagonal stripe fills for unconfirmed cells, fainter than the lightest solid step."""
    return "<defs>" + "".join(
        f'<pattern id="heat-{name}" width="10" height="10" patternUnits="userSpaceOnUse" '
        f'patternTransform="rotate(45)"><rect width="5" height="10" fill="{color}" '
        f'fill-opacity="0.15"/></pattern>'
        for name, color in (("better", HEAT_BETTER), ("worse", HEAT_WORSE))) + "</defs>"


def heat_cell(svg, x, y, w, h, change, real, tip, lower_better=True, floor=None):
    """One heatmap cell holding a percent change, colored only when real.

    real says the change is past the noise; the caller decides that and states the
    rule in the subtitle. The label is the change to a whole percent with a true
    minus sign, bold from 10% on. tip is the hover title, give it the raw values
    behind the change. Pass lower_better=False when a rise is better (throughput).

    floor leaves no cell plain: a change that rounds to under that many percent is gray
    and shows a decimal, and a larger one that isn't real is striped. Give heat_key the
    same floor.
    """
    better = (change < 0) == lower_better
    small = floor is not None and round(abs(change), 1) < floor
    if small:
        real = False
        fill = f'fill="{GRID}"'
    elif real:
        op = next(o for lim, o in HEAT_STEPS if abs(change) >= lim)
        fill = f'fill="{HEAT_BETTER if better else HEAT_WORSE}" fill-opacity="{op}"'
    elif floor is not None:
        fill = f'fill="url(#heat-{"better" if better else "worse"})"'
    else:
        fill = f'fill="{SURFACE}"'
    # One group holds the tip so hovering the label shows it too
    svg.add(f'<g><title>{esc(tip)}</title>')
    svg.add(f'<rect x="{x + 1:.1f}" y="{y + 1:.1f}" width="{w - 2}" height="{h - 2}" rx="3" '
            f'{fill}/>')
    digits = 1 if small else 0
    label = f"{change:+.{digits}f}%" if round(change, digits) else "0%"
    svg.text(x + w / 2, y + h / 2 + 4, label.replace("-", "\u2212"), size=10,
             fill=INK_SOFT if small or (floor is None and not real) else INK,
             anchor="middle", tabular=True,
             weight="bold" if real and abs(change) >= 10 else "normal")
    svg.add("</g>")


def heat_header(svg, x, y, cols, w):
    """Two-level column headings over cells w wide: each group's name spans its
    columns with a rule under it, each column's own name sits on the line below.

    cols are (group, name) in column order, a group being consecutive equal names.
    """
    k = 0
    while k < len(cols):
        j = k
        while j < len(cols) and cols[j][0] == cols[k][0]:
            j += 1
        svg.text(x + (k + j) / 2 * w, y, cols[k][0], size=11, fill=INK, anchor="middle")
        if j - k > 1:
            svg.line(x + k * w + 4, y + 4, x + j * w - 4, y + 4, GRID)
        k = j
    for k, (_, name) in enumerate(cols):
        svg.text(x + (k + 0.5) * w, y + 16, name, size=10, anchor="middle")


def heat_key(svg, right, y, better="faster", worse="slower", plain="within noise",
             floor=None):
    """Swatches for better, worse and what a plain cell means, right-aligned at right, and
    the opacity steps on the line below. With floor, as in heat_cell, the striped and gray
    cells take the place of the plain one."""
    # One text run, as in legend, so the swatches stay beside their labels
    run = ""
    for label, color in ((better, HEAT_BETTER), (worse, HEAT_WORSE)):
        for k, (_, op) in enumerate(reversed(HEAT_STEPS)):
            gap = 18 if run and not k else 1
            run += (f'<tspan dx="{gap}" font-size="15" fill="{color}" fill-opacity="{op}">'
                    f'\u25a0</tspan>')
        run += f'<tspan dx="5" fill="{INK}">{esc(label)}</tspan>'
    if floor is None:
        run += f'<tspan dx="18" fill="{INK}">plain: {esc(plain)}</tspan>'
    else:
        for label, fills in (("unconfirmed", ("url(#heat-better)", "url(#heat-worse)")),
                             (f"under {floor:g}%", (GRID,))):
            for k, fill in enumerate(fills):
                run += (f'<tspan dx="{1 if k else 18}" font-size="15" fill="{fill}">'
                        f'\u25a0</tspan>')
            run += f'<tspan dx="5" fill="{INK}">{esc(label)}</tspan>'
    svg.add(f'<text x="{right:.1f}" y="{y}" font-size="11" text-anchor="end">{run}</text>')
    svg.text(right, y + 16, f"stronger color: {HEAT_STEPS[1][0]:.0f}% and "
             f"{HEAT_STEPS[0][0]:.0f}% or more", size=10, anchor="end")


class Axis:
    """Maps data values onto one pixel span, linear or log."""

    def __init__(self, lo, hi, p0, p1, log=False):
        if log and lo <= 0:
            raise ValueError("log axis needs positive values")
        self.lo, self.hi, self.p0, self.p1, self.log = lo, hi, p0, p1, log

    def __call__(self, v):
        f = math.log10 if self.log else float
        t = (f(v) - f(self.lo)) / ((f(self.hi) - f(self.lo)) or 1)
        return self.p0 + t * (self.p1 - self.p0)

    def ticks(self):
        if self.log:
            return nice_log_ticks(self.lo, self.hi)
        return nice_ticks(self.lo, self.hi)


def axes(svg, x, y, w, h, xaxis, yaxis, xlabel, ylabel, xfmt=str, yfmt=str):
    """Plot frame with gridlines, tick labels, and the two axis titles.

    Returns the (xmap, ymap) Axis pair for placing data. xaxis and yaxis are
    (lo, hi) or (lo, hi, "log"). The labels are required and should name the
    quantity and its unit, e.g. "compressed size (MiB)" or "throughput (MB/s)";
    an empty one raises so a chart can't ship with an unlabeled axis.
    """
    if not xlabel.strip() or not ylabel.strip():
        raise ValueError("both axes need a label naming the quantity and unit")
    xmap = Axis(xaxis[0], xaxis[1], x, x + w, log=xaxis[2:] == ("log",))
    ymap = Axis(yaxis[0], yaxis[1], y + h, y, log=yaxis[2:] == ("log",))
    for v in xmap.ticks():
        px = xmap(v)
        svg.line(px, y, px, y + h, GRID)
        svg.text(px, y + h + 15, xfmt(v), size=11, anchor="middle", tabular=True)
    widest = 0
    for v in ymap.ticks():
        py = ymap(v)
        svg.line(x, py, x + w, py, GRID)
        svg.text(x - 6, py + 4, yfmt(v), size=11, anchor="end", tabular=True)
        widest = max(widest, text_width(yfmt(v), 11))
    svg.line(x, y + h, x + w, y + h, INK_SOFT)
    svg.line(x, y, x, y + h, INK_SOFT)
    svg.text(x + w / 2, y + h + 34, xlabel, size=12, fill=INK, anchor="middle")
    # The y title clears the widest tick label, leave that much margin left of x
    lx, cy = x - widest - 18, y + h / 2
    svg.add(f'<text x="{lx:.1f}" y="{cy:.1f}" font-size="12" fill="{INK}" '
            f'text-anchor="middle" transform="rotate(-90 {lx:.1f} {cy:.1f})">'
            f'{esc(ylabel)}</text>')
    return xmap, ymap


LABEL_GAP = 28


def spread_labels(ys, lo, hi):
    """The label positions ys moved LABEL_GAP apart, in the same order and within lo to hi."""
    order = sorted(range(len(ys)), key=lambda i: ys[i])
    if LABEL_GAP * (len(ys) - 1) > hi - lo:
        raise ValueError(f"no room for the labels, make h at least "
                         f"{LABEL_GAP * (len(ys) - 1) + 1}")
    out = list(ys)
    for a, b in zip(order, order[1:]):
        out[b] = max(out[b], out[a] + LABEL_GAP)
    edge = hi
    for i in reversed(order):
        out[i] = min(out[i], edge)
        edge = out[i] - LABEL_GAP
    return out


def line_graph(svg, x, y, w, h, rows, builds, measure, xlabel, xfmt, yfmt, lower_better=True,
               better="faster", xaxis=None):
    """Each build's values along a quantity such as input size as a line, its change at the end.

    rows are (label, {build: {x: value}}), one for each thing measured. builds are names in order,
    the first being the baseline, which is gray. Color tells builds apart and marker shape tells
    rows apart. A line has a gap where its build has no value but another has.

    measure names the value ("time per pass"), and xfmt and yfmt format an x and a value with their
    units. The value axis starts at zero, and turns to a log one when values span more than 10x.
    xaxis is as in axes, by default from zero to the largest x.

    x and w take in the labels on both sides, and h is the height of the plot alone. Draws its own
    axes, better arrow and line labels, which need no legend. Returns the bottom.
    """
    if not 2 <= len(builds) <= len(SERIES) or len(rows) > len(SHAPES):
        raise ValueError(f"needs 2 to {len(SERIES)} builds and at most {len(SHAPES)} rows")
    base = builds[0]
    lines = [(f"{n}, {label}" if len(rows) > 1 else n, SERIES[j - 1], shape, values[n],
              values.get(base, {}) if j else {})
             for (label, values), shape in zip(rows, SHAPES)
             for j, n in enumerate(builds) if values.get(n)]
    xs = sorted({k for line in lines for k in line[3]})
    drawn = [v for line in lines for v in line[3].values()]
    lo, hi = min(drawn), max(drawn)
    log = lo > 0 and hi / lo > 10
    if log:
        yaxis = (10.0 ** math.floor(math.log10(lo)), 10.0 ** math.ceil(math.log10(hi)), "log")
    elif lo >= 0:
        step = nice_step(hi or 1, 4)
        yaxis = (0, math.ceil(hi / step) * step or step)
    else:
        raise ValueError("the axis starts at zero, so no value can be negative")

    def tick(v):
        # Over several powers of ten only those are labeled, the lines between them stay
        whole = abs(math.log10(v) - round(math.log10(v))) < 1e-9 if log else True
        return yfmt(v) if whole or yaxis[1] / yaxis[0] < 1000 else ""

    ends = []
    for name, color, shape, values, before in lines:
        last = max(values)
        note = yfmt(values[last]) + (f" at {xfmt(last)}" if last != xs[-1] else "")
        change = pct(values[last], before.get(last)) if last in before else ""
        ends.append((name, f"{note}, {change}" if change else note, shape, color, values[last]))
    left = max(text_width(tick(v), 11) for v in Axis(*yaxis[:2], 0, 1, log=log).ticks()) + 34
    label_w = max(max(text_width(name, 11), text_width(note, 10)) for name, note, *_ in ends) + 30
    plot_w = w - left - label_w - 30
    if plot_w < 160:
        raise ValueError(f"no room for the lines, make w at least {math.ceil(w + 160 - plot_w)}")

    px = x + left
    xmap, ymap = axes(svg, px, y, plot_w, h, xaxis or (0, xs[-1]), yaxis, xlabel,
                      f"{measure} ({'log, ' if log else ''}{'lower' if lower_better else 'higher'} "
                      f"is better)", xfmt=xfmt, yfmt=tick)
    better_hint(svg, px, y, plot_w + label_w, h, "right", better, reverse=lower_better)
    for _, color, _, values, _ in lines:
        part = []
        for k in xs + [None]:
            if k in values:
                part.append(f"{xmap(k):.1f},{ymap(values[k]):.1f}")
                continue
            if len(part) > 1:
                svg.add(f'<polyline points="{" ".join(part)}" fill="none" stroke="{color}" '
                        f'stroke-width="2"/>')
            part = []
    spots = dodge_markers({i: {k: (xmap(k), ymap(v)) for k, v in line[3].items()}
                           for i, line in enumerate(lines)})
    for i, (name, color, shape, values, before) in enumerate(lines):
        for k, (mx, my) in spots[i].items():
            change = pct(values[k], before.get(k)) if k in before else ""
            marker(svg, shape, mx, my, color, f"{name}, {xfmt(k)}: {yfmt(values[k])}"
                   f"{f', {change}' if change else ''}")
    lx = px + plot_w + 28
    heights = spread_labels([ymap(v) for *_, v in ends], y, y + h)
    for (name, note, shape, color, _), ly in zip(ends, heights):
        marker(svg, shape, lx - 10, ly - 5, color, name)
        svg.text(lx, ly - 1, name, size=11, fill=INK)
        svg.text(lx, ly + 12, note, size=10, tabular=True)
    return y + h + 40


DOT_ROW = 28


def dot_axis(ratios, p0, p1):
    """Scale and ticks for values relative to the baseline, log once they span more than 10x."""
    lo, hi = min(ratios + [1.0]), max(ratios + [1.0])
    if lo > 0 and hi / lo > 10:
        pad = (hi / lo) ** 0.05
        axis = Axis(lo / pad, hi * pad, p0, p1, log=True)
        ticks = axis.ticks()
    else:
        pad = (hi - lo) * 0.06 or 0.01
        axis = Axis(lo - pad, hi + pad, p0, p1)
        ticks = [1 + t / 100 for t in nice_ticks((axis.lo - 1) * 100, (axis.hi - 1) * 100, 10)]
    return axis, ticks


def dot_table(svg, x, y, w, rows, tools, base, head, measure, fmt, lower_better=True,
              better="faster", total=("All", sum)):
    """Each tool's change against base as a dot, one row per input, beside a table of the values.

    rows are (label, {tool: value}). Give a tool without a value a text such as "failed", which
    the table shows in its place. tools are (name, detail) in series order, base among them, the
    detail being a version or similar. head is the tool the graph is about: a line joins its dot
    to base, and the last column is its change. measure names the quantity ("decompression time")
    and fmt formats one value.

    total is (label, function) for a first row over the inputs every tool has a value for, whose
    label counts them when some are left out. Use max as the function for a peak. Pass total=None
    for values that can't be combined, such as throughput.

    Draws its own axis, better arrow and legend, the legend being the table's headings. Returns
    the bottom and the rows as drawn, total included, for the table on stdout.
    """
    names = [n for n, _ in tools]
    if base not in names or head not in names or head == base:
        raise ValueError("base and head have to be two of the tools")
    if len(names) - 1 > len(SERIES):
        raise ValueError("more tools than colors, split the graph")
    color = dict(zip((n for n in names if n != base), SERIES))
    rows = [(label, {n: v.get(n, "no data") for n in names}) for label, v in rows]
    full = [v for _, v in rows if not any(isinstance(v[n], str) for n in names)]
    has_total = total is not None and len(full) > 1
    if has_total:
        count = f"{len(full)} of {len(rows)}" if len(full) < len(rows) else f"{len(full)}"
        rows = [(f"{total[0]} {count}", {n: total[1](v[n] for v in full) for n in names})] + rows

    def show(v):
        return v if isinstance(v, str) else fmt(v)

    def ratio(v, n):
        return None if isinstance(v[n], str) or isinstance(v[base], str) or not v[base] else (
            v[n] / v[base])

    label_w = max(text_width(label, 12) for label, _ in rows) + 24
    widths = [max([text_width(n, 11) + 20, text_width(detail, 10)] +
                  [text_width(show(v[n]), 11) for _, v in rows]) + 14 for n, detail in tools]
    change_w = max([text_width(head, 11), text_width(f"vs {base}", 10)] +
                   [text_width(pct(v[head], v[base]), 11) for _, v in rows
                    if ratio(v, head) is not None]) + 18
    px0, px1 = x + label_w, x + w - sum(widths) - change_w - 14
    if px1 - px0 < 160:
        raise ValueError(f"no room for the dots, make w at least {w + 160 - (px1 - px0):.0f}")

    drawn = [q for _, v in rows for n in names if (q := ratio(v, n)) is not None]
    axis, ticks = dot_axis(drawn, px0, px1)
    # Swapped coordinates, so that dodge_markers moves dots that touch up and down
    spots = dodge_markers(
        {i: {k: (0.0, axis(q)) for k, (_, v) in enumerate(rows) if (q := ratio(v, n)) is not None}
         for i, n in enumerate(names) if n != base}, step=6.0, tol=12.0)
    row_h = max([DOT_ROW] + [2 * dy + 16 for p in spots.values() for dy, _ in p.values()])
    top, bottom = y + 34, y + 44 + row_h * len(rows)
    base_x = axis(1)
    taken = [(base_x, text_width(base, 11))]
    for t in ticks:
        text = f"{(t - 1) * 100:+.6g}%"
        tw = text_width(text, 11)
        if all(abs(axis(t) - tx) > (tw + ow) / 2 + 8 for tx, ow in taken):
            taken.append((axis(t), tw))
            svg.line(axis(t), top, axis(t), bottom, GRID)
            svg.text(axis(t), bottom + 15, text, size=11, anchor="middle", tabular=True)
    svg.line(base_x, top, base_x, bottom, INK_SOFT)
    svg.text(base_x, bottom + 15, base, size=11, fill=INK, anchor="middle")
    svg.text((px0 + px1) / 2, bottom + 34, f"change in {measure} against {base}, "
             f"{'lower' if lower_better else 'higher'} is better"
             f"{', log scale' if axis.log else ''}", size=12, fill=INK, anchor="middle")
    if lower_better:
        better_arrow(svg, px0 + 70, top - 8, px0, top - 8, label=better)
    else:
        better_arrow(svg, px1 - 70, top - 8, px1, top - 8, label=better)

    rights = []
    for width in widths:
        rights.append((rights[-1] if rights else px1 + 14) + width)
    for (n, detail), cx in zip(tools, rights):
        mark, fill = ("|", INK_SOFT) if n == base else ("\u25cf", color[n])
        svg.add(f'<text x="{cx:.1f}" y="{y + 6:.1f}" font-size="11" text-anchor="end">'
                f'<tspan font-size="14" fill="{fill}">{mark}</tspan>'
                f'<tspan dx="4" fill="{INK}" font-weight="{"bold" if n == head else "normal"}">'
                f'{esc(n)}</tspan></text>')
        svg.text(cx, y + 20, detail, size=10, anchor="end")
    svg.text(x + w, y + 6, head, size=11, fill=INK, anchor="end", weight="bold")
    svg.text(x + w, y + 20, f"vs {base}", size=10, anchor="end")

    for k, (label, v) in enumerate(rows):
        cy = top + 5 + row_h * (k + 0.5)
        weight = "bold" if has_total and k == 0 else "normal"
        svg.text(px0 - 12, cy + 4, label, size=12, fill=INK, anchor="end", weight=weight)
        if has_total and k == 0:
            svg.line(x, cy + row_h / 2, x + w, cy + row_h / 2, GRID)
        if ratio(v, base) is None:
            note = "no comparison"
            fits = base_x + 8 + text_width(note, 10) < px1
            svg.text(base_x + (8 if fits else -8), cy + 4, note, size=10,
                     anchor="start" if fits else "end")
        for cx, n in zip(rights, names):
            svg.text(cx, cy + 4, show(v[n]), size=11, fill=INK if n == head else INK_SOFT,
                     anchor="end", weight=weight, tabular=True)
        if (q := ratio(v, head)) is not None:
            svg.add(f'<line x1="{base_x:.1f}" y1="{cy:.1f}" x2="{axis(q):.1f}" '
                    f'y2="{cy:.1f}" stroke="{color[head]}" stroke-width="3" '
                    f'stroke-opacity="0.35"/>')
            svg.text(x + w, cy + 4, pct(v[head], v[base]), size=11, fill=INK, anchor="end",
                     weight="bold", tabular=True)
        # Top to bottom, so that each dot covers only part of the one before
        for (dy, sx), n in sorted((p[k], names[i]) for i, p in spots.items() if k in p):
            marker(svg, "circle", sx, cy + dy, color[n], f"{label}, {n}: {show(v[n])}, {base} "
                   f"{show(v[base])}, {pct(v[n], v[base])}")
    return bottom + 40, rows


BAR_H, BAR_PITCH, RUN_R = 14, 20, 3


def run_dot(svg, x, y, color, tip):
    """One run as a small ring in a shade of color that stands out on a bar of that color."""
    # Half ink over the color, so the ring is darker in light mode and lighter in dark mode
    ring = f'<circle cx="{x:.1f}" cy="{y:.1f}" r="{RUN_R}" stroke-width="1.25"'
    svg.add(f'<g>{ring} fill="{SURFACE}" stroke="{color}"/>'
            f'{ring} fill="none" stroke="{INK}" stroke-opacity="0.5"/>'
            f'<title>{esc(tip)}</title></g>')


def spread_runs(xs, reach):
    """Offsets up and down, at most reach, that keep dots at the sorted xs visible."""
    lanes = [0.0] + [side * reach * k / 4 for k in (4, 3, 2, 1) for side in (-1, 1)]
    placed = []
    for px in xs:
        # Capped at touching, so that a dot with room around it stays in the middle
        placed.append((px, max(lanes, key=lambda dy: min(
            [2 * RUN_R + 1] + [math.hypot(px - qx, dy - qy) for qx, qy in placed]))))
    return [dy for _, dy in placed]


def bar_table(svg, x, y, w, rows, builds, measure, fmt, lower_better=True, better="faster",
              kind="Workload", bar=("Median", statistics.median)):
    """A bar for each build with every run as a dot around its end, beside the numbers.

    rows are (label, {build: runs}), the runs being a list of values. Give a build without runs a
    text such as "failed", which the table shows in place of its median. builds are names in series
    order, the first being the baseline that the changes are against. measure heads the bars ("Time
    per operation"), kind heads the labels, and fmt formats one value.

    bar is (heading, function) for the value a bar shows out of its runs. Pass ("Fastest", min) for
    timings on a machine doing other work, which only ever slows a run.

    Each row has its own scale from zero to its largest run, so that rows of very different size
    can share a graph. Draws its own headings and a line saying what the bars and dots are. Draw
    the key with legend(svg, right, y, zip(builds, SERIES), mark="\u25a0").

    Returns the bottom and the rows with the bars' values in place of runs, for the table on stdout.
    """
    if not 2 <= len(builds) <= len(SERIES):
        raise ValueError(f"needs 2 to {len(SERIES)} builds")
    base = builds[0]
    rows = [(label, {n: runs.get(n) or "no data" for n in builds}) for label, runs in rows]
    counts = [len(r) for _, runs in rows for r in runs.values() if not isinstance(r, str)]
    if any(v < 0 for _, runs in rows for r in runs.values() if not isinstance(r, str) for v in r):
        raise ValueError("bars start at zero, so no value can be negative")
    mids = [(label, {n: r if isinstance(r, str) else bar[1](r) for n, r in runs.items()})
            for label, runs in rows]

    def show(v):
        return v if isinstance(v, str) else fmt(v)

    def change(mid, n):
        return "" if isinstance(mid[n], str) or isinstance(mid[base], str) else (
            pct(mid[n], mid[base]))

    label_w = max(text_width(s, 12) for s in [kind] + [label for label, _ in rows]) + 24
    mid_w = max(text_width(s, 11) for s in
                [bar[0]] + [show(v) for _, mid in mids for v in mid.values()]) + 24
    change_w = max(text_width(s, 12) for s in
                   ["Change"] + [change(mid, n) for _, mid in mids for n in builds[1:]]) + 24
    px0, px1 = x + label_w, x + w - mid_w - change_w - RUN_R
    heading = f"{measure} \u00b7 {'shorter' if lower_better else 'longer'} is {better}"
    short = max(160, text_width(heading, 11)) - (px1 - px0)
    if short > 0:
        raise ValueError(f"no room for the bars, make w at least {math.ceil(w + short)}")

    svg.line(x, y - 12, x + w, y - 12, GRID, 2)
    svg.text(x, y + 6, kind, size=11)
    svg.text(px0, y + 6, heading, size=11)
    svg.text(x + w - change_w, y + 6, bar[0], size=11, anchor="end")
    svg.text(x + w, y + 6, "Change", size=11, anchor="end")

    row_h = BAR_PITCH * len(builds) + 24
    top = y + 14
    for k, ((label, runs), (_, mid)) in enumerate(zip(rows, mids)):
        y0, cy = top + row_h * k, top + row_h * (k + 0.5)
        svg.text(x, cy + 4, label, size=12, fill=INK, weight="bold")
        svg.line(px0, y0 + 8, px0, y0 + row_h - 8, GRID, 2)
        svg.line(x, y0 + row_h, x + w, y0 + row_h, GRID)
        largest = max((v for r in runs.values() if not isinstance(r, str) for v in r), default=0)
        axis = Axis(0, largest, px0, px1)
        for i, n in enumerate(builds):
            by = cy + BAR_PITCH * (i - (len(builds) - 1) / 2)
            missing = isinstance(mid[n], str)
            svg.text(x + w - change_w, by + 4, show(mid[n]), size=11,
                     fill=INK_SOFT if missing else INK, anchor="end",
                     weight="bold" if i and not missing else "normal", tabular=True)
            if i:
                # A lone change belongs to the row, several each to their own bar
                svg.text(x + w, (cy if len(builds) == 2 else by) + 4, change(mid, n), size=12,
                         fill=INK, anchor="end", weight="bold", tabular=True)
            if missing:
                continue
            values = sorted(runs[n])
            tip = (f"{label}, {n}: {bar[0].lower()} {fmt(mid[n])} of {len(values)}, "
                   f"{fmt(values[0])} to {fmt(values[-1])}")
            svg.add(f'<path d="{bar_path(px0, by - BAR_H / 2, axis(mid[n]) - px0, BAR_H)}" '
                    f'fill="{SERIES[i]}"><title>{esc(tip)}</title></path>')
            xs = [axis(v) for v in values]
            for v, px, dy in zip(values, xs, spread_runs(xs, BAR_H / 2 - RUN_R)):
                run_dot(svg, px, by + dy, SERIES[i], f"{label}, {n}: {fmt(v)}")

    bottom = top + row_h * len(rows)
    lo, hi = min(counts, default=0), max(counts, default=0)
    count = f"{lo}" if lo == hi else f"{lo} to {hi}"
    scale = ("Each row starts at zero with its own scale." if len(rows) > 1
             else "Bars start at zero.")
    lines = textwrap.wrap(f"Bars show the {bar[0].lower()}, dots show runs ({count} of each). "
                          f"{scale}", int(w / text_width(" ", 10)))
    for k, line in enumerate(lines):
        svg.text(x, bottom + 18 + 14 * k, line, size=10)
    return bottom + 8 + 14 * len(lines), mids


STRIP_H, STRIP_GAP = 120, 28


def run_strips(svg, x, y, w, panels, builds, columns=3, paired=False):
    """A small panel per measurement, holding a column of dots per build and a line at its median.

    panels are (title, better, fmt, {build: runs}). better is "lower" or "higher", and fmt formats
    one value with its unit. The runs are in the order they ran, with None for one that failed. Give
    a build without runs a text such as "failed", which its column shows. builds are names in series
    order, the first being the baseline.

    paired says that the builds took turns, so that run k of every build belongs to one cycle. A
    change is then the median of the changes within each cycle, which leaves out the drift of the
    machine over the runs. It can differ from the change between the medians shown.

    Each panel has its own scale from zero to its largest run. Draws its own headings and a line
    saying what the marks are, and needs no legend.

    Returns the bottom and (title, {build: median}, {build: change}) per panel, for the table on
    stdout. A change is a percentage, or None when there is nothing to compare.
    """
    if not 2 <= len(builds) <= len(SERIES):
        raise ValueError(f"needs 2 to {len(SERIES)} builds")
    base = builds[0]
    found = []
    for title, better, fmt, runs in panels:
        if better not in ("lower", "higher"):
            raise ValueError(f'better has to be "lower" or "higher", not {better!r}')
        runs = {n: runs.get(n) or "no data" for n in builds}
        runs = {n: r if isinstance(r, str) or any(v is not None for v in r) else "failed"
                for n, r in runs.items()}
        lists = [r for r in runs.values() if not isinstance(r, str)]
        if any(v < 0 for r in lists for v in r if v is not None):
            raise ValueError("panels start at zero, so no value can be negative")
        if paired and len({len(r) for r in lists}) > 1:
            raise ValueError(f"{title}: paired builds need equal runs, with None for a failed one")
        mids = {n: r if isinstance(r, str) else statistics.median(v for v in r if v is not None)
                for n, r in runs.items()}
        changes = {}
        for n in builds[1:]:
            pairs = [(mids[base], mids[n])]
            if isinstance(mids[base], str) or isinstance(mids[n], str):
                pairs = []
            elif paired:
                pairs = [(a, b) for a, b in zip(runs[base], runs[n]) if None not in (a, b)]
            ratios = [b / a for a, b in pairs if a]
            changes[n] = (statistics.median(ratios) - 1) * 100 if ratios else None
        top = max((v for r in lists for v in r if v is not None), default=0) or 1
        step = nice_step(top, 3)
        found.append((title, better, fmt, runs, mids, changes, math.ceil(top / step) * step))

    left = max(text_width(fmt(t), 10) for _, _, fmt, *_, hi in found for t in nice_ticks(0, hi, 3))
    left += 8
    panel_w = (w - STRIP_GAP * (columns - 1)) / columns
    slot = (panel_w - left) / len(builds)
    need = max([text_width(n, 11) for n in builds] +
               [text_width(m if isinstance(m, str) else fmt(m), 11)
                for _, _, fmt, _, mids, *_ in found for m in mids.values()] + [40]) + 8
    title_w = max(text_width(title, 12) + text_width(f"{better} is better", 10)
                  for title, better, *_ in found) + 12
    short = max(need * len(builds) + left, title_w) - panel_w
    if short > 0:
        raise ValueError(f"no room for the panels, make w at least "
                         f"{math.ceil(w + short * columns)} or use fewer columns")

    for k, (title, better, fmt, runs, mids, changes, hi) in enumerate(found):
        x0, y0 = x + (panel_w + STRIP_GAP) * (k % columns), y + (STRIP_H + 94) * (k // columns)
        px0, px1, top = x0 + left, x0 + panel_w, y0 + 36
        svg.text(x0, y0, title, size=12, fill=INK, weight="bold")
        svg.text(px1, y0, f"{better} is better", size=10, anchor="end")
        axis = Axis(0, hi, top + STRIP_H, top)
        for t in nice_ticks(0, hi, 3):
            svg.line(px0, axis(t), px1, axis(t), GRID if t else INK_SOFT)
            svg.text(px0 - 6, axis(t) + 4, fmt(t), size=10, anchor="end", tabular=True)
        for i, n in enumerate(builds):
            cx, reach = px0 + slot * (i + 0.5), min(32.0, slot / 2 - 4)
            svg.text(cx, top + STRIP_H + 16, n, size=11, fill=INK, anchor="middle")
            if i and changes[n] is not None:
                svg.text(cx, top + STRIP_H + 30, fmt_pct(changes[n]), size=11, fill=INK,
                         anchor="middle", weight="bold", tabular=True)
            if isinstance(mids[n], str):
                svg.text(cx, top + STRIP_H - 8, mids[n], size=11, anchor="middle")
                continue
            svg.text(cx, top - 10, fmt(mids[n]), size=11, fill=INK, anchor="middle", tabular=True)
            svg.add(f'<line x1="{cx - reach:.1f}" y1="{axis(mids[n]):.1f}" x2="{cx + reach:.1f}" '
                    f'y2="{axis(mids[n]):.1f}" stroke="{SERIES[i]}" stroke-width="3" '
                    f'stroke-opacity="0.6"><title>{esc(f"{title}, {n}: median {fmt(mids[n])}")}'
                    f'</title></line>')
            count = len(runs[n])
            gap = min(7.0, (2 * reach - 2 * RUN_R) / max(count - 1, 1))
            for j, v in enumerate(runs[n]):
                if v is not None:
                    run_dot(svg, cx + (j - (count - 1) / 2) * gap, axis(v), SERIES[i],
                            f"{title}, {n}, run {j + 1}: {fmt(v)}")

    bottom = y + (STRIP_H + 94) * math.ceil(len(found) / columns) - 28
    note = "Dots show runs from first to last, lines show medians. "
    if paired:
        note += f"A change is the median of those within each cycle, against {base}. "
    else:
        note += f"A change is between medians, against {base}. "
    note += "Each panel starts at zero with its own scale." if len(found) > 1 else ""
    lines = textwrap.wrap(note, int(w / text_width(" ", 10)))
    for k, line in enumerate(lines):
        svg.text(x, bottom + 18 + 14 * k, line, size=10)
    return bottom + 8 + 14 * len(lines), [(f[0], f[4], f[5]) for f in found]


def callout(svg, x, y, label, dx=24, dy=-24):
    """Mark a point of interest: a ring around it and a leader to a label.

    dx and dy place the label relative to the point, pick them so the label
    sits in empty space and doesn't cover other marks.
    """
    svg.add(f'<circle cx="{x:.1f}" cy="{y:.1f}" r="10" fill="none" '
            f'stroke="{INK}" stroke-width="1.5"/>')
    ln = math.hypot(dx, dy) or 1
    svg.line(x + 10 * dx / ln, y + 10 * dy / ln, x + dx, y + dy, INK)
    svg.text(x + dx + (4 if dx >= 0 else -4), y + dy + 4, label, size=11, fill=INK,
             anchor="start" if dx >= 0 else "end", weight="bold")


def nearest_on(p, a, b):
    """The point closest to p on the segment from a to b."""
    dx, dy = b[0] - a[0], b[1] - a[1]
    t = ((p[0] - a[0]) * dx + (p[1] - a[1]) * dy) / ((dx * dx + dy * dy) or 1)
    t = min(1, max(0, t))
    return a[0] + t * dx, a[1] + t * dy


def smooth_path(pts):
    """Even out the wobble of noisy points, moving none of them more than 2px."""
    out = pts
    for _ in range(2):
        out = (out[:1] + [tuple((p + 2 * q + s) / 4 for p, q, s in zip(a, b, c))
                          for a, b, c in zip(out, out[1:], out[2:])] + out[-1:])
    for i, (p, q) in enumerate(zip(pts, out)):
        k = 2 / max(2, math.dist(p, q))
        out[i] = (p[0] + (q[0] - p[0]) * k, p[1] + (q[1] - p[1]) * k)
    return out


def outline(svg, pts, x, y, label, *detail, r=10):
    """Mark a stretch of a curve: a line around its points and a leader to a label.

    pts are the points' pixel positions, in order along the curve. The leader ends
    at (x, y), pick it so the label sits in empty space. The lines of detail go
    under the label. r is the line's distance from the points, 7 suits dots smaller
    than marker's.
    """
    if not pts:
        raise ValueError("no points to outline")
    keep = [pts[0]]
    for p in pts[1:]:
        if math.dist(p, keep[-1]) > 1.5:
            keep.append(p)
    keep = smooth_path(keep + [pts[-1]])
    path = "M" + " L".join(f"{px:.1f},{py:.1f}" for px, py in keep)
    shape = f'd="{path}" fill="none" stroke-linecap="round" stroke-linejoin="round"'
    xs, ys = zip(*keep)
    box = (f'x="{min(xs) - r - 2:.1f}" y="{min(ys) - r - 2:.1f}" '
           f'width="{max(xs) - min(xs) + 2 * r + 4:.1f}" '
           f'height="{max(ys) - min(ys) + 2 * r + 4:.1f}"')
    # A mask id has to differ from those of other graphs on the same page
    hole = f"outline-{zlib.crc32(f'{path} {r}'.encode()):08x}"
    svg.add(f'<mask id="{hole}" maskUnits="userSpaceOnUse" {box}><rect {box} fill="white"/>'
            f'<path {shape} stroke="black" stroke-width="{2 * r - 1.5}"/></mask>')
    svg.add(f'<path {shape} stroke="{OUTLINE}" stroke-width="{2 * r + 1.5}" '
            f'mask="url(#{hole})" pointer-events="none"/>')
    qx, qy = min((nearest_on((x, y), a, b) for a, b in zip(keep, keep[1:])),
                 key=lambda q: math.dist(q, (x, y)))
    ln = math.dist((qx, qy), (x, y))
    if ln > r:
        svg.line(qx + r * (x - qx) / ln, qy + r * (y - qy) / ln, x, y, OUTLINE, 1.5)
    side = 1 if x >= qx else -1
    for k, line in enumerate((label,) + detail):
        svg.text(x + 5 * side, y + 4 + 15 * k, line, size=11, fill=INK,
                 anchor="start" if side > 0 else "end", weight="normal" if k else "bold")


def nice_step(span, count=3):
    """Round 1, 2, or 5 step giving about count intervals over span."""
    raw = span / count
    mag = 10 ** math.floor(math.log10(raw))
    return next(m * mag for m in (1, 2, 5, 10) if m * mag >= raw)


def nice_ticks(lo, hi, n=5):
    """About n round-numbered ticks covering [lo, hi] on a linear axis."""
    if hi <= lo:
        return [lo]
    step = nice_step(hi - lo, n)
    v = math.ceil(lo / step - 1e-9) * step
    ticks = []
    while v <= hi + step * 1e-9:
        ticks.append(round(v, 12))
        v += step
    return ticks


def nice_log_ticks(lo, hi):
    # A range under a decade falls back to every integer multiple
    for mults in ((1, 2, 5), range(1, 10)):
        ticks = []
        e = math.floor(math.log10(lo))
        while 10 ** e <= hi * 1.001:
            for mult in mults:
                v = mult * 10 ** e
                if lo * 0.999 <= v <= hi * 1.001:
                    ticks.append(v)
            e += 1
        if len(ticks) >= 3:
            break
    return ticks


def host_specs():
    """CPU, RAM, and OS of this machine, empty when they can't be read."""
    if sys.platform == "darwin":
        try:
            brand = subprocess.check_output(
                ["sysctl", "-n", "machdep.cpu.brand_string"], text=True).strip()
            mem = int(subprocess.check_output(
                ["sysctl", "-n", "hw.memsize"], text=True)) // (1024 ** 3)
            return f"{brand}, {mem} GB, macOS {platform.mac_ver()[0]}"
        except (subprocess.SubprocessError, OSError, ValueError):
            return ""
    if sys.platform.startswith("linux"):
        try:
            with open("/proc/cpuinfo") as f:
                for line in f:
                    if line.startswith("model name"):
                        return line.split(":", 1)[1].strip()
        except OSError:
            pass
        return ""
    if sys.platform == "win32":
        try:
            import ctypes
            import winreg
            key = winreg.OpenKey(winreg.HKEY_LOCAL_MACHINE,
                                 r"HARDWARE\DESCRIPTION\System\CentralProcessor\0")
            brand = " ".join(winreg.QueryValueEx(key, "ProcessorNameString")[0].split())
            mem_kb = ctypes.c_ulonglong()
            ctypes.windll.kernel32.GetPhysicallyInstalledSystemMemory(ctypes.byref(mem_kb))
            mem = int(mem_kb.value) // (1024 ** 2)
            build = sys.getwindowsversion().build
            release = "11" if build >= 22000 else platform.win32_ver()[0]
            return f"{brand}, {mem} GB, Windows {release} {platform.win32_ver()[1]}"
        except (OSError, ValueError, AttributeError):
            return ""
    return ""


def footnote(svg, sources, machine, warnings, body_bottom, repo_url=None, command=None):
    """Source, machine, warning, and repository lines below the body, returns the height.

    sources are short "name version" strings for each series' origin. They wrap to
    the chart's width, and the repository link takes its own line when it needs one.
    command is what a reader runs to get the data again, on a line of its own.
    """
    room = svg.w - 32
    link = repo_url.removeprefix("https://") if repo_url else ""
    link_room = text_width(link, 10) + 16 if link else 0
    chars = int(room / text_width(" ", 10))
    lines = ["  ·  ".join(sources + ([machine] if machine else []))]
    if text_width(lines[0], 10) + (0 if command else link_room) > room:
        lines = [line.strip(" ·") for part in ("  ·  ".join(sources), machine) if part
                 for line in textwrap.wrap(part, chars)] or [""]
    if command:
        lines += textwrap.wrap(f"reproduce: {command}", chars, break_on_hyphens=False)
    if text_width(lines[-1], 10) + link_room > room:
        lines.append("")
    height = body_bottom + 28 + 14 * (len(lines) - 1) + (16 if warnings else 0)
    y = height - 12 - 14 * (len(lines) - 1)
    for k, line in enumerate(lines):
        if line:
            svg.text(16, y + 14 * k, line, size=10)

    # Warning badge above the footnote, never color alone
    if warnings:
        svg.text(16, y - 16, "⚠", size=10, fill=WARN)
        svg.text(30, y - 16, " · ".join(warnings), size=10)

    # Repository link on the bottom line
    if link:
        svg.add(f'<a href="{repo_url}"><text x="{svg.w - 16}" y="{height - 12}" '
                f'font-size="10" fill="{INK_SOFT}" text-anchor="end" '
                f'text-decoration="underline">{esc(link)}'
                f'</text></a>')
    return height
