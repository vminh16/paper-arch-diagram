# archdraw API reference

All lengths are points (pt). Origin top-left, y grows downward. `(cx, cy)` is a centre.
Every drawing call returns a `Box`. Colour arguments accept `"#RRGGBB"`, `"none"`, or a theme
colour name (`"residual"`, `"panel"`, `"red"`, ...).

## Contents
- Diagram, colours, z-order
- Box anchors
- Nodes: block, trapezoid, op, text, label
- Links: arrow, line, curve, dot
- Containers: frame, zoom, legend
- 3D and repeated: plate, cuboid, pyramid, sheets, tokens, matrix, image, block_arrow, brace, bars, chain
- Output: check, save, CLI

## Diagram

```python
Diagram(width, height, theme="pastel", **overrides)
```
`overrides` replace any theme key: `font`, `size`, `text`, `bold`, `line`, `lw`, `radius`,
`shadow`, `shape`, `arrow`, `arrow_lw`, `head=(type, w, len)` (type: triangle|stealth|arrow|oval;
w/len: sm|med|lg), `corner` (rounding of orthogonal arrows), `frame_line`, `frame_dash`,
`frame_lw`, `frame_radius`, `zoom_line`, `op_r`, `token`, `cube=(top, front, side, line)`,
`roles={name: (fill, line, text)}` (merged into the theme's roles), `colors={name: hex}`.

`d.color(name)` → hex. `d.role(name)` → (fill, line, text).
`d.slide` is the python-pptx slide; `d._reg(shape, layer)` adds a raw python-pptx shape to the
z-ordering. Layers: 0 frames/zoom lines, 1 links, 2 nodes, 3 free text (every `layer=` argument
accepts these numbers). Links sit under nodes, so a line may run "behind" a wide block.

Themes: `Diagram(w, h, theme=...)` takes a built-in name (`pastel`, `office`, `classic`,
`vivid`, `slate`; `archdraw.THEME_INFO` says what each suits), a dict or a `.json` file of
the form `{"base": "office", "font": "Arial", "roles": {"memory": ["#FFF2CC", "#BF9000",
null]}, "colors": {"accent": "#B03A2E"}}` (see `load_theme`). Extra keyword arguments still
override single keys on top of it.

## Box

Attributes: `x0, y0, w, h, x1, y1, cx, cy, center, kind, text`.
- `top(f=0.5, d=0)`, `bottom(f, d)`, `left(f, d)`, `right(f, d)` — point on that edge at
  fraction f (0 = left/top end), pushed outward by d.
- `corner("tl"|"tr"|"bl"|"br")`.
- `at(deg)` — point on the inscribed circle/ellipse (0 = right, 90 = up): use for op circles
  and ellipses when a link leaves at an angle.
- `toward(p, d=0)` — point on the outline facing point p (circle for round nodes): several
  links fanning into one op node each land radially, `d.arrow(src.top(), add.toward(src.top()))`.
- 3D boxes also have `.front` (front-face Box), `.top_center`, `.side_center`. Links into a
  3D shape go to the front face's edges (`b.front.left()`) when they come from the left/below,
  or to `top_center`/`side_center` when they come from above/the right — not to `front.top()`,
  which is hidden behind the top face. Pyramids have `.slabs`; tokens have `.cells`.
- `bbox(boxes, pad)` → (x0, y0, x1, y1) union, pad = number or (l, t, r, b).

## Nodes

```python
d.block(cx, cy, w, h, text="", role="plain", fill=None, line=None, text_color=None,
        shape=None, lw=None, dash=None, radius=None, size=None, bold=None, italic=False,
        shadow=None, stack=0, stack_offset=(2.5, -2.5), alpha=None, faded=False,
        vert=None, gradient=None, align="c", layer=2)
```
- `shape`: round (theme default radius), rect, pill, ellipse, octagon (Conv/L2 in the pastel example),
  hexagon, diamond, snip. `radius` sets corner radius (round) or cut size (octagon/snip).
- `stack=n`: n translucent copies behind (multi-head / per-layer copies).
- `faded=True`: inactive item (greyed text, translucent) — e.g. unselected experts.
- `vert="vert270"`: text reads bottom-to-top (tall narrow blocks); `"vert"` top-to-bottom.
- `gradient=("#dark", "#light")` linear fill.

```python
d.trapezoid(cx, cy, w, h, text="", narrow="top", taper=0.22, role=..., rotation=0, ...)
```
`narrow` = the short side: top | bottom | left | right. Encoder → `narrow="right"` when flow is
left→right (it shrinks), decoder → `narrow="left"`; vertical flow: ENC `narrow="top"`, DEC
`narrow="bottom"`. Text stays upright. `rotation` tilts the group (the classic example's CNN). Two stacked
trapezoids with opposite `narrow` make an hourglass (bottleneck).

```python
d.op(cx, cy, sym="+", r=None, shape="circle"|"square", fill="#FFFFFF", line=None, color=None,
     size=None, italic=None)
```
`"+"` and `"x"` are stroked (exactly centred); other symbols are typeset ("c", "σ", "α",
"$w$", "×", "⊙"). `color` = symbol colour. `sym=""` gives an empty circle (draw your own glyph
inside with `curve(..., layer=3)`).

```python
d.text(x, y, s, size=None, color=None, bold=False, italic=False, align="c", valign="m",
       rotation=0, font=None, w=None, line_spacing=None, layer=3)
d.label(point, s, side="right"|"left"|"above"|"below", gap=2, **text_kwargs)
```
`align`/`valign` say which edge of the text sits at (x, y). `rotation=90/270` turns it about
its centre (check() uses the turned footprint). Markup: `**bold**`, `$math$` (letters
italic), `x_t`, `x_{t+1}`, `x^2`, `x^{(l)}`, `\n`. LaTeX inside `$...$`: Greek, accents
(`\hat{y}` → ŷ), `\top`, `\times`, `\cdot`, `\sum`, `\sqrt{d_k}` → √dk, `\frac{a}{b}` → a/b,
`\to`, `\in`, `\le`, `\oplus`, `\mathcal{L}` → ℒ, `\mathbb{R}` → ℝ, `\text{rec}` (upright),
`\,` `\!` `\quad`; unknown commands stay as typed and `check()` lists them. Mixed styles:
`[("Loss", {"color": "#C00000", "bold": True}), (": Alignment", {"color": "#C00000"})]`.

## Links

```python
d.arrow(p0, p1, route="straight", via=None, mid=None, color=None, lw=None, head="end",
        dash=None, corner=None, alpha=None, stub=False, layer=1)
d.line(p0, p1, ...)        # same, head="none"
```
- `route`: straight | hv (horizontal then vertical) | vh | hvh (jog at x=`mid`) | vhv (jog at
  y=`mid`). Or `via=[(x, y), ...]` for any orthogonal path. Corners are rounded by `corner`.
- `head`: end | start | both | none. `dash`: dash | dot | sysdot | longdash | dashdot.
- `stub=True` marks a deliberately free end (input/output stub) so `check()` ignores it.
- `behind=True` says the link deliberately passes behind blocks (under a wide shared block),
  so `check()` does not report those crossings (crossing a label is still reported).
- `via=` takes any points, orthogonal or not; with `corner=0` it draws a polyline.
- Straight 2-point links are real PowerPoint connectors; bent ones are editable freeform paths.

```python
d.curve(p0, p1, start="h"|"v", end="h"|"v", k=0.5, ctrl=None, ...)
```
Cubic S-curve leaving p0 horizontally/vertically and entering p1 likewise. `k` = tension.
Also takes `stub=` and `behind=`.

`d.dot(p, r=1.3)` — junction dot at a split.

## Containers

```python
d.frame(items=None, rect=None, pad=6, line=None, lw=None, dash=None, radius=None, fill=None,
        alpha=None, label=None, label_pos="bottom", label_size=None, label_color=None,
        label_bold=False, layer=0)
```
Around Boxes (`items` + `pad`) or `rect=(x0, y0, x1, y1)`. `label_pos`: `bottom` (caption
under the frame, outside), `top` (above, outside), `top-left` (inside the top-left corner),
`bottom-inside` (inside, along the bottom edge), `left` (outside, left of it, e.g. "N×").
`dash="solid"` for panels. Give `pad` enough to hold every residual loop, split dot and side
input of the group: `check()` reports links and blocks lying on a frame edge.

`d.zoom(src, dst, pairs=None, color=None, lw=0.5, dash="dot")` — dotted lines from corners of
`src` to corners of `dst`; pairs chosen from relative position, or give
`(("tr", "tl"), ("br", "bl"))` — choose corners whose lines cross nothing; if none do,
move the detail panel.

```python
d.legend(x, y, items, cols=1, sw=(10, 7), row_h=None, col_gap=10, size=None, frame=False,
         frame_fill=None, frame_line=None, pad=5)
```
items: `(label, spec)` with spec `{"role": r}`, `{"fill":..., "line":..., "shape":...}`,
`{"op": sym}` (any op symbol: "c", "+", "x", "σ") or `{"link": color, "dash": ...}` for a
line sample (e.g. `{"link": "accent"}` for a highlighted path, `{"link": "arrow", "dash":
"dash"}` for an optional path). (x, y) = top-left. The frame is a thin dashed outline by
default; `frame_fill=` makes it a solid panel.

## 3D and repeated elements

```python
d.cuboid(cx, cy, w, h, depth, angle=45, top=None, front=None, side=None, line=None, lw=None,
         text=None)
```
Oblique box; (cx, cy, w, h) is the front face, `depth` the receding edge, `angle` its
direction (45 up-right, 135 up-left). `text=` writes on the front face. Use it for a single
tensor block when a plate does not fit; avoid near-cubes (w ≈ h ≈ depth): they read as boxes,
not feature maps. In a **vertical** (bottom-up) figure use flat slabs (h small, w large) so
tensors stack like layers instead of standing like towers.

`d.plate(cx, cy, h, thick=5, depth=None, label=None)` — **the default way to draw a feature
map** (as in the office example): thin slab, white front `thick` wide, grey receding face 0.3·h long,
theme outline. For a backbone draw one plate per stage with h ∝ spatial size and thick ∝
channels (e.g. C2 h=44 thick=4 → C5 h=16 thick=10), centres on one row, label under each.

`d.pyramid(cx, cy, widths, h=5, depth=None, angle=30, **cuboid_kw)` — slabs of decreasing
width, each resting on the previous top face; (cx, cy) = bottom slab front centre.

`d.sheets(cx, cy, w, h, n=3, offset=(-5, -5), fill=None, gradient=None, grad_angle=315)` —
stacked sheets (front one at (cx, cy)); `gradient=d.color("sheet")` gives the classic example's look.

`d.tokens(cx, cy, n, size=7, gap=3, orient="h"|"v", colors=None, line=None, radius=0,
frame=False, frame_pad=3, frame_radius=4, ellipsis=None, labels=None, label_size=None)` —
token row/column. `colors`: one or a list of colour/role names, cycled over real cells (the
ellipsis slot is skipped); `labels`: one text per real cell (markup ok); `ellipsis=i` puts
"⋮/…" dots in slot i; `.cells` gives each real token's Box. Decision-transformer sequence:
`d.tokens(cx, cy, 9, size=12, labels=["$\\hat{R}_1$", "$s_1$", "$a_1$"] * 3,
colors=["ffn", "attn", "linear"])`.

`d.matrix(cx, cy, values, cell=7, fills=None, colors=None, line=None, lw=0.4, size=None,
bold=False)` — grid; `values` 2-D (None = blank). `fills`/`colors`: one colour, dict
value→colour, or 2-D list. Image-grid icon: `d.matrix(cx, cy, [[None]*3]*3, cell=4.5)`.

`d.image(cx, cy, w, h, path=None, text="image")` — photo (give the right aspect) or grey
placeholder showing `text` ("mask", "depth", "frame t").

`d.series(x0, cy, w, h, seed=0, n=24, color=None)` — small time-series squiggle for signal /
forecasting inputs; a different `seed` per variate. Returns a Box; link from `.right()`.
`d.block_arrow(cx, cy, w, h, direction)` — fat arrow. `d.brace(x, y0, y1, side, w)`.
`d.bars(x0, y1, values, ...)` — tiny bar chart icon (router scores).

`d.chain(items, start, step=None, axis="y"|"x", arrows=True, w=, h=, gap=None, **block_kw)` —
blocks from `start` (centre of the first), joined by arrows. `step` = constant centre pitch
(negative = upward/leftward); `gap` = constant edge-to-edge space instead, for blocks of
different widths/heights (negative = upward/leftward). items are strings or dicts of block
arguments (`{"text": "Patch Embed", "w": 50, "role": "linear"}`). Returns the list of Boxes.

## Output

`d.check(tol=0.6)` → list of warnings (also printed by `save`): text overflow, overlaps
(nodes and labels), off-canvas, loose arrow ends, links passing through a label or a block
they don't connect to (unless `behind=True`), links running along a frame edge, blocks
touching/straddling a frame edge, unknown LaTeX commands.

`d.color(name)` accepts '#RRGGBB', a theme colour, a role name (its fill) or a theme key
(`line`, `arrow`, `text`, `token`, `frame_line`); an unknown name raises an error listing the
valid ones. The canvas must be 72–4032 pt on each side (PowerPoint's slide limits).

`d.save(path, preview=True, dpi=300)` — writes .pptx, prints warnings, renders .pdf + .png
next to it (LibreOffice + pdftoppm), returns the png path.

CLI:
```
python archdraw.py render fig.pptx [dpi]
python archdraw.py zoom fig.png x0 y0 x1 y1 [dpi]     # pt coords; crop saved in the temp dir
python archdraw.py palette ref.png [n]                # dominant colours of a reference
python archdraw.py themes                             # built-in styles, described in words
python archdraw.py gallery styles.png                 # one sample figure per built-in style
python archdraw.py theme ref.png [base] > style.json  # starter theme file from a reference
```
