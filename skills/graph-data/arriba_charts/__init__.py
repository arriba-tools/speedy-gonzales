"""Data charts as standalone SVGs, in light and dark mode. Standard library only.

    from arriba_charts import SERIES, Svg, bar_table, caption, legend
"""

from .charts import bar_table, change_bars, dot_table, line_graph, waterfall
from .parts import (DARK, FILL_INK, GRID, HEAT_BETTER, HEAT_STEPS, HEAT_WORSE, INK, INK_SOFT,
                    OUTLINE, SERIES, SHAPES, SURFACE, WARN, Axis, Svg, axes, bar_path, better_arrow,
                    better_hint, callout, caption, dodge_markers, esc, fmt_bytes, fmt_mem, fmt_pct,
                    fmt_speed, footnote, heat_cell, heat_header, heat_key, host_specs, legend,
                    marker, nice_log_ticks, nice_step, nice_ticks, outline, pct, segment,
                    text_width)

__all__ = [
    "bar_table", "change_bars", "dot_table", "line_graph", "waterfall",
    "DARK", "FILL_INK", "GRID", "HEAT_BETTER", "HEAT_STEPS", "HEAT_WORSE", "INK", "INK_SOFT",
    "OUTLINE", "SERIES", "SHAPES", "SURFACE", "WARN", "Axis", "Svg", "axes", "bar_path",
    "better_arrow", "better_hint", "callout", "caption", "dodge_markers", "esc", "fmt_bytes",
    "fmt_mem", "fmt_pct", "fmt_speed", "footnote", "heat_cell", "heat_header", "heat_key",
    "host_specs", "legend", "marker", "nice_log_ticks", "nice_step", "nice_ticks", "outline", "pct",
    "segment", "text_width",
]
