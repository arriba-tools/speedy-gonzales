---
name: graph-data
description: House style and shared SVG primitives for data graphs rendered by Python scripts (benchmark results, comparisons, profiles, any chart a repo's scripts produce). Use before writing or changing a script that draws a chart, adding a graph to a repo, or when a repo has a vendored data_graphs.py or uses arriba_charts.
---

# Data graphs

Graphs are self-contained SVGs written by standard-library-only Python scripts, no
matplotlib or other packages. They render on GitHub (READMEs, PR comments, gists) in both
light and dark mode.

Commit, attach and post the SVG itself. Only the SVG follows the reader's light or dark mode. On
GitHub, `gh arriba upload FILE.svg` uploads one and prints the markdown to put in a PR, issue or
discussion. It needs the gh-arriba extension (`gh extension install arriba-tools/gh-arriba`).

## Shared code

The `arriba_charts` folder beside this file does the drawing. It is a copy from a release of
[charts](https://github.com/arriba-tools/charts), which is where it gets changed. Import everything
from it by name, as in `from arriba_charts import Svg, bar_table`:

- **Whole charts**, which take one call each: `line_graph`, `dot_table`, `bar_table`,
  `change_bars` and `waterfall`.
- **The parts they are drawn with**: palette, dark-mode map, `Svg`, `axes`, `marker`,
  `dodge_markers`, `better_hint`, `better_arrow`, `callout`, `outline`, `legend`, `caption`,
  `bar_path`, `segment`, `heat_cell`, `heat_header`, `heat_key`, `nice_step`, `nice_ticks`,
  `nice_log_ticks`, `host_specs`, `footnote`, and number formatters (`pct`, `fmt_pct`, ...).

### Getting it into a project

- Use what the project has and leave its version as it is. Switch or update it only when that is
  the task. An older project has a vendored `data_graphs.py`, which is this code before it became a
  package. Import from that, whole charts included.
- A project that has neither installs the package with [uv](https://docs.astral.sh/uv/). Name a
  release, so that a later one can't change its graphs:

  ```
  uv add git+https://github.com/arriba-tools/charts --tag <release>
  ```

  A script without a `pyproject.toml` has this at its top instead, and runs with `uv run graph.py`:

  ```python
  # /// script
  # requires-python = ">=3.9"
  # dependencies = ["arriba-charts @ git+https://github.com/arriba-tools/charts@<release>"]
  # ///
  ```

- Scripts that have to run with plain `python3` and nothing installed keep a copy of the folder
  beside them. This gets the latest release, and later updates the copy:

  ```
  gh release download -R arriba-tools/charts -p arriba_charts.zip -D /tmp --clobber
  unzip -o /tmp/arriba_charts.zip -d scripts
  ```

- When a project switches from `data_graphs.py`, change its imports to `arriba_charts` and delete
  the file. When it switches from a copied folder to the package, delete the folder, since Python
  uses a copy next to the script first, without a warning.
- A graph outside any project draws with the folder beside this file:

  ```
  PYTHONPATH=<this skill's folder> python3 -B graph.py
  ```

### Changing it

- Never edit a copy or take single functions from it into a graph script. A change goes into
  charts, and reaches a project when that takes a later release.
- Data loading, row parsing, and panel layout are specific to each project and stay in its own
  scripts. Only drawing code that more than one project uses belongs in charts.
- When you make a chart that another project could use, offer the user a pull request that adds it
  to charts, and open one only if they agree. Its
  [AGENTS.md](https://github.com/arriba-tools/charts/blob/main/AGENTS.md) says how.

## Before drawing

- Write down the one sentence the graph has to say, and put it in the title. If it takes two
  sentences, draw two graphs.
- Show the thing itself where you can. The signal, the curve or the path is understood at first
  look, a diagram of quantities worked out from it has to be explained.
- Draw only what the sentence needs, and leave out the parts that only you know the names of.
- Label what happens ("cancel", "add up") rather than what the parts are called.

### When a graph is turned down

- Find out whether the look or the idea is at fault. Thin strokes and better colors don't help a
  graph whose reader asks what it is.
- Restyle it once. If that version is turned down too, drop the idea and start from another
  sentence or another kind of picture.
- Ask two or three others for an idea, each without seeing yours or each other's. Tell them what
  was turned down, what the reader liked before, and that "no graph" is an answer. When several
  name the same picture, draw that one.
- Show one graph at a time, with its sentence. Only when the choice is between looks, put them on
  one sheet, numbered and at their final size.

## What every chart has

Every chart has these four things (a heatmap and a `bar_table` swap the axes and the arrow for
their headings and key, a chart with no better direction has no arrow, and a picture of a shape
can have a reference line in place of the axes):

1. **SVG with light and dark mode.** Build it with `Svg` and colors from the module
   constants, `Svg.finish` adds the dark-mode swap.
2. **Labeled axes.** Draw the plot frame with `axes(...)`, which requires an x and y label
   naming the quantity and its unit ("throughput (MB/s)", "compressed size (MiB)") and
   returns the scales for placing data. Say "lower is better" in the label when an axis is
   inverted from the usual sense.
3. **A better/faster arrow**, when one direction is better, as for speed or size. Leave it
   out of a chart that has none, such as a distribution or a physical quantity over time.
   Place it with `better_hint(svg, x, y, w, h, where)` using the same plot box passed to
   `axes`:
   - `"corner"`: diagonal at the top right inside the plot, when better is a corner
     (faster and smaller).
   - `"axis"`: horizontal, extending the x axis to the right, for a horizontal measure on
     a plot with an x title. Needs about 80px of right margin.
   - `"below"`: horizontal under the left end, for bar columns and timelines with no x
     title beneath them.
   - `"right"`: vertical in the margin right of the plot, for one vertical measure. Needs
     about 30px of right margin.
   - `"inside"`: vertical inside the plot's right edge, when there's no margin and that
     corner of the plot is empty.

   Pass `label="faster"` or `"smaller"` to name the measure and `reverse=True` when lower
   is better. Mark an arrow whose meaning needs a caveat with an asterisk
   (`label="better*"`) and explain it in the panel subtitle. Use `better_arrow` with
   explicit coordinates only when none of the placements fit.
4. **Points of interest marked.** Use `callout` to ring and label what the reader should
   notice: the regression, the winner, the crossover, the default setting. Use `outline` when
   that is a stretch of a curve: the sizes that got slower, the range others have measured.

## Color

- Series take `SERIES` slots by position in a fixed order. Never cycle the palette, never
  pick colors by hand. More series than slots means the chart needs splitting.
- The last slot is neutral gray, for the series of least interest (a baseline, the
  reference build). Order inputs so it lands there.
- The default background is `SURFACE`, `#201f1d` in dark mode. A repo that needs another
  one passes it to `Svg(width, surface=..., dark_surface=...)` rather than editing the
  constants, e.g. solsta-bench's slate `dark_surface="#15171a"`. Keep drawing rings and
  gaps in `SURFACE`, they follow the override.
- Only use colors from the module constants. Any new themed color needs a `DARK` entry, or
  it keeps its light value in dark mode.
- Dark mode comes from the `<style>` block `Svg.finish` writes, which rewrites fill and
  stroke attributes by value. Don't use CSS classes or inline `style=` for colors, the swap
  can't reach them.

## Marks

- Markers are 11px with a 2px surface ring and a `<title>` so hovering shows the exact
  value. Use `marker`, and a second variable gets a shape from `SHAPES`, not another color.
- Run point series through `dodge_markers` so equal values stay visible.
- Use log axes (`(lo, hi, "log")` in `axes`) for values spanning more than about 10x.
- Keep callouts and outlines few, two or three per chart, or nothing stands out.
- Give the range in an `outline`'s label ("10 to 200 files"). The line runs `r` pixels past the
  first and last points, so where points are dense it takes in a few more.
- `outline` hides nothing under it, so it can be drawn before or after the data. Its color,
  `OUTLINE`, is kept for outlines and is no series' color.

### Arrows

- End an arrow just short of the mark it points at, or the mark hides its head.
- Two arrows on the same line hide each other. Draw the lower one wider, or move them apart.
- Keep arrows drawn over a colored area thin, and in one color that stands out everywhere on it.

### Fitted curves

- Draw no line where there is neither data nor a tested formula, and say in the graph when a curve
  is fitted.
- Before you present a fit as a pattern, fit the plainest other curve with as many free numbers,
  such as a parabola. If it does nearly as well, the pattern only describes the points, and the
  text has to say so.

## A graph among others

For a graph that joins others in a paper, a report or a page:

- Draw it with their functions, axes, strokes and type sizes from the first version on. A sketch in
  another style gets judged by its style.
- A color keeps its meaning through the whole document. Don't give an arrow the color that stands
  for a series in another graph.
- Look at it between two of the others, at the size it will have there.

## Part of a larger range

A graph of part of the data, or one stretched by a log axis, doesn't show where that part sits
in the whole. When the data goes further than the graph:

- Draw the whole range first, with the enlarged part shaded and labeled ("enlarged in 2").
- Keep the same vertical scale in every panel, so the curve is recognizable from one to the next.
- Change one thing per panel, the range or the kind of scale. If both must change, put a panel
  with an ordinary scale between them.
- Label ticks with the quantity itself (3.001), not its distance from a limit (0.001).
- Say in the subtitle how the scale runs, such as "each step left is ten times closer to 3".

A graph that already shows the whole range needs one panel.

## Lines by size

Use `line_graph` to show how a build and its baseline scale with a quantity such as input size,
thread count or number of files. Each line's label carries its last value and the change against the
baseline there. It draws its own axes, arrow and labels.

- Measure at four sizes or more, and include the largest one people use. Two points can't show a
  curve.
- Give things measured in the same way, such as two kinds of scan, as rows of one graph. Things with
  different units need a graph each.
- Leave out a size a build failed at, which leaves a gap in its line, and say why in the warnings.
- For sizes that double from 1 to 64 pass `xaxis=(0.8, 80, "log")`, or the small ones crowd
  together. The room at both ends keeps the first and last markers off the axis.
- The label tells the change at the largest size only. When the change differs a lot by size, say so
  in the subtitle.

## Heatmaps

Use a heatmap for a change against a baseline across a grid of configurations and inputs,
such as an A/B timing of every function on every machine and compiler.

- Draw each cell with `heat_cell`: green when better, red when worse, plain inside the
  noise, stronger from 10% and 25%. The caller decides what counts as past the noise, and the
  subtitle states that rule.
- For timings over several rounds, count a change as real when the fastest halves of the two
  builds' rounds don't overlap. Don't pair the rounds up and count how many agree: other jobs
  only ever slow a round, so a disturbed round of one build loses to a clean one of the other.
- Pass `floor=1` to `heat_cell` and `heat_key` when the grid mixes changes too small to matter
  with larger ones that aren't confirmed. The first turn gray, the second striped, and no cell
  is left plain, which reads as missing.
- Put the raw values behind each change in the cell's `tip`, such as both times and the
  control's drift.
- Head the columns with `heat_header`, a group name spanning its columns (the machine) over
  each column's own name (the compiler). Row names sit left of the first panel only, with
  thin `GRID` rules between groups of rows.
- Name what better and worse mean in `heat_key`, e.g. `better="PR faster"`, and place it at
  the top right. When a cell can be plain for another reason than noise, such as rounds that
  disagree, say so with `plain="unclear"`.
- Split the grid into panels, one per function or subject, rather than one wide table.
- Show every panel at once. A grid too big for one page becomes several figures, never one
  behind buttons or filters, which hide data.

## Dot plot with a table

Use `dot_table` for several tools against one baseline across a list of inputs, such as the time
of five libraries per file. Each row holds a dot per tool and the values behind the dots. It draws
its own axis, arrow and legend.

- Never cut a value off at the edge of the scale. `dot_table` widens the scale to fit every value
  and turns to a log one past 10x.
- Show a failed or missing result as such, by giving its reason as the value ("failed").
- A total covers only the inputs every tool finished, and says how many ("All 11 of 12"). Say in
  the subtitle when a few large inputs make up most of it.
- Order the rows by the main tool's change, or by a property of the inputs, and name the order in
  the subtitle.
- Compare like with like. Tools that trade speed for size need both, in two tables or a scatter.

## Bars of change

Use `change_bars` when the change itself is the result, such as how much smaller each release's
updates got, and there's one figure per row instead of runs. Better grows to the right and worse to
the left, and its headings take the place of the axis and the arrow. When there are runs to show,
use `bar_table`.

- Put the values behind the change in the columns, since -50% of very little is still very little.
- When rows rest on different amounts of data, give that a column too ("105 of 1,258"), and name a
  row that rests on very little in the warnings.
- Order the rows by change or by a property of the inputs, and name the order in the subtitle.
- Show a failed or missing result by giving its reason in place of the change ("failed").

## Waterfall

Use `waterfall` to show which steps make up a change, such as what each optimization took off the
startup time between two releases. Each bar begins where the last one ended, between the measured
start and end. It draws its own key and headings. To show when steps ran, draw a timeline with
`segment` instead.

- Make the changes one after another and measure after each. Changes measured on their own often
  don't add up. Say in the subtitle how they were measured.
- Pass the measured end, never the sum of the steps. What they don't add up to gets a row named
  "unexplained". When that row is larger than most steps, find out why before showing the graph.
- Keep the steps in the order they were made, since each change is measured on top of the ones
  before it.
- Bars start at zero, so steps of a percent or two are hard to see. Use `change_bars` for those.
- Name what the whole bars are with `whole="whole startup"`, or the key calls them "total".
- Show a step without a result by giving its reason in place of the change ("failed"). Its effect
  then ends up in the next step or in "unexplained", so name it in the warnings.

## Bars with every run

Use `bar_table` for a build against its baseline, or a few builds, on workloads that were each run
several times. A bar is the median, or another value you choose, and the dots around its end are the
runs, so the reader sees whether a change is larger than the spread. It draws its own headings,
which say which way is better, and a line that explains the bars and dots.

- Pass every run. The scale stretches to fit a slow one, so never drop it to make the bars longer.
- For timings on a machine doing other work, pass `bar=("Fastest", min)`. Other work only ever slows
  a run, so the fastest one is the least disturbed.
- Draw the key at the top right with `legend(svg, right, y, zip(builds, SERIES), mark="■")`, in the
  same order as `builds`, the baseline first.
- Each row has its own scale. When the reader should compare rows with each other, use a chart with
  one axis instead.
- When the dots of two builds overlap, the change may be noise. Judge it by the fastest halves, as
  for a heatmap, and say in the subtitle which changes aren't confirmed.
- Show a failed or missing result by giving its reason in place of the runs ("failed").

## Text and numbers

- Numbers that line up in columns (tick labels, table cells, values beside bars) use
  `tabular=True` on `Svg.text`.
- Text drawn on a colored fill (segment labels) takes a fixed ink chosen for contrast with
  that fill, it doesn't follow the theme.

- Show changes as signed percentages (`fmt_pct`, e.g. -18.4%), never speedup ratios
  (1.23x).
- Every graph ends with `footnote`: what produced each series (name and version or commit),
  the machine specs from `host_specs` plus anything the data records, and the repository
  link. Pass `command` when one command gets the data again.
- Conditions that make the numbers suspect (high load, CPU scaling, debug builds, noisy
  rows above 3% CV, skipped inputs) go in the footnote's warnings, which draws a ⚠ badge.
  Never signal a warning by color alone.
- Scripts that draw a graph also print the same numbers as a table on stdout.

## Checking a graph

Look at every graph you draw or redraw before committing, posting or showing it. A script that
ran, or numbers that match, say nothing about how the graph reads. Render it in light and dark mode:

```
python3 <this skill's folder>/arriba_charts/render.py FILE.svg
python3 <this skill's folder>/arriba_charts/render.py --dark FILE.svg
```

Each prints the path of an image the size of the graph, drawn with headless Chrome. `qlmanage`
crops wide graphs. The images are only for you to look at, post the SVG.

Then open both images and read the graph as someone who sees nothing else:

- **Labels fit.** None collide, run off an edge or cover data, and no mark hides another. Every
  series has a legend entry or direct label.
- **Labels make sense.** The title names what was measured and what it is compared with. No label
  is a file name, a variable or a build tag that the reader wouldn't know. The key explains every
  look a cell or mark has, and nothing that isn't in the graph. Words such as "darker" have to
  hold in both modes.
- **The graph is right.** Units, scales, the better arrow and the direction of the colors agree with
  the table on stdout. Check a few values against it.
- **The graph has a place.** Its reader can tell which part of the data it shows, and panels of the
  same curve look like the same curve (see Part of a larger range).
- **It works at first look.** Show the image alone, without its caption, to someone who knows
  nothing of it, such as an agent started for this, and ask what it says. If they can't tell, go back
  to Before drawing.
- **The graph is useful.** Say in one sentence what it tells the reader. If you can't, or that
  sentence would do on its own, change the graph or leave it out.

Fix what fails, then render it and look again.
