"""Whole charts, each drawn by one call with its own axes, headings and labels.

    from arriba_charts import bar_table, line_graph
"""

import math
import statistics
import textwrap

from .parts import (GRID, INK, INK_SOFT, SERIES, SHAPES, SURFACE, Axis, axes, bar_path,
                    better_arrow, better_hint, dodge_markers, esc, fmt_pct, legend, marker,
                    nice_step, nice_ticks, pct, text_width)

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
                # Half ink over the bar's color, so the ring stands out on the bar in both modes
                ring = f'<circle cx="{px:.1f}" cy="{by + dy:.1f}" r="{RUN_R}" stroke-width="1.25"'
                svg.add(f'<g>{ring} fill="{SURFACE}" stroke="{SERIES[i]}"/>'
                        f'{ring} fill="none" stroke="{INK}" stroke-opacity="0.5"/>'
                        f'<title>{esc(f"{label}, {n}: {fmt(v)}")}</title></g>')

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


STEP_ROW = 28


def waterfall(svg, x, y, w, start, steps, end, fmt, lower_better=True, better="faster",
              worse="slower", kind="Step", whole="total"):
    """How each step took a value from start to end, as bars that begin where the last one ended.

    start and end are (label, value), both measured. steps are (label, change) in the order they
    were made, the change having the unit of the value, or a text such as "failed" for a step
    without one. What the steps don't add up to is shown as a step of its own, "unexplained".

    better and worse name the two kinds of step in the key, and whole names the bars of start and
    end there. kind heads the labels, and fmt formats one value. Percentages are of start, so those
    of the steps add up to that of end. Draws its own key and headings. Returns the bottom.
    """
    first, last = start[1], end[1]
    rows, at = [(start[0], 0, first, "whole")], first
    for label, change in steps:
        if isinstance(change, str):
            rows.append((label, at, at, change))
            continue
        role = "better" if (change < 0) == lower_better else "worse"
        rows.append((label, at, at + change, role if fmt(abs(change)) != fmt(0) else "same"))
        at += change
    gap = abs(last - at)
    if gap > 1e-9 * abs(first) and fmt(gap) != fmt(0):
        rows.append(("unexplained", at, last, "unexplained"))
    rows.append((end[0], 0, last, "whole"))
    if first <= 0 or min(b for _, _, b, _ in rows) < -1e-9 * first:
        raise ValueError("bars start at zero, so start must be above it and no total below it")

    colors = {"better": SERIES[0], "worse": SERIES[1], "whole": SERIES[-1],
              "unexplained": SERIES[-1]}
    texts, shares = [], []
    for _, a, b, role in rows:
        sign = "" if role in ("whole", "same") else "+" if b > a else "-"
        texts.append(sign + fmt(abs(b - a)) if role in colors or role == "same" else role)
        shares.append(fmt_pct(100 * ((b - first) if role == "whole" else (b - a)) / first)
                      if role in colors else "")
    shares[0] = ""
    totals = [fmt(max(b, 0)) for _, _, b, _ in rows]
    heads = [f"vs {start[0]}", "total so far"]
    label_w = max(text_width(s, 12) for s in [kind] + [row[0] for row in rows]) + 24
    total_w = max(text_width(s, 11) for s in [heads[1]] + totals) + 20
    share_w = max(text_width(s, 11) for s in [heads[0]] + shares) + 20
    # Room for a bar's text past its end
    pad = max(text_width(t, 11) for t in texts) + 14
    x0, x1 = x + label_w, x + w - total_w
    room = x1 - share_w - pad - x0
    if room < 160:
        raise ValueError(f"no room for the bars, make w at least {math.ceil(w + 160 - room)}")
    scale = room / max(b for _, _, b, _ in rows)

    roles = {role for _, _, _, role in rows}
    legend(svg, x + w, y - 8, [(name, colors[role]) for name, role in
                               ((better, "better"), (worse, "worse"), (whole, "whole"))
                               if role in roles], mark="\u25a0")
    y += 20
    svg.line(x, y - 12, x + w, y - 12, GRID, 2)
    svg.text(x, y + 6, kind, size=11)
    svg.text(x0, y + 6, f"\u2190 {better}" if lower_better else f"{better} \u2192", size=11)
    for cx, head in zip((x1, x + w), heads):
        svg.text(cx, y + 6, head, size=11, anchor="end")

    top = y + 16
    for k, ((label, a, b, role), text, share, total) in enumerate(zip(rows, texts, shares, totals)):
        cy = top + STEP_ROW * (k + 0.5)
        svg.line(x, cy + STEP_ROW / 2, x + w, cy + STEP_ROW / 2, GRID)
        xa, xb = x0 + a * scale, x0 + b * scale
        if k:
            px = x0 + rows[k - 1][2] * scale
            svg.line(px, cy + 8 - STEP_ROW, px, cy + 8, INK_SOFT)
        color, bold = colors.get(role, INK_SOFT), "bold" if role == "whole" else "normal"
        if role in colors and abs(xb - xa) >= 0.5:
            faint = ' fill-opacity="0.35"' if role == "unexplained" else ""
            svg.add(f'<path transform="translate({xa:.1f} {cy:.1f}) scale({1 if b > a else -1} 1)" '
                    f'd="{bar_path(0, -8, abs(xb - xa), 16)}" fill="{color}"{faint}>'
                    f'<title>{esc(f"{label}: {text}")}</title></path>')
        svg.text(x, cy + 4, label, size=12, weight=bold,
                 fill=INK_SOFT if role == "unexplained" else INK)
        svg.text(max(xa, xb) + 7, cy + 4, text, size=11, fill=color, tabular=True,
                 weight="bold" if role in colors else "normal")
        svg.text(x1, cy + 4, share, size=11, fill=color, anchor="end", weight=bold, tabular=True)
        svg.text(x + w, cy + 4, total, size=11, fill=INK if role == "whole" else INK_SOFT,
                 anchor="end", weight=bold, tabular=True)
    bottom = top + STEP_ROW * len(rows)
    svg.line(x0, top, x0, bottom, INK_SOFT)
    return bottom
