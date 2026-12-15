---
name: paper-arch-diagram
description: Draw publication-quality model/system architecture figures in the style of top ML papers (transformer stacks with residuals, MoE, Mamba/SSM, attention blocks, CNN backbones + FPN/PAN necks, detectors, DETR/MAE-style pipelines, world models, multi-stage training pipelines) as native, fully editable PowerPoint shapes, with harmonious paper colour palettes, 3D feature-map plates, zoom-in detail panels and arrows that land exactly on block edges. Reads the model's source code (PyTorch/JAX modules, configs) to get the real architecture before drawing. Use this skill whenever the user wants to draw, redraw, recreate, sketch or polish a network architecture diagram, model overview, framework figure, pipeline figure or "hình kiến trúc / vẽ kiến trúc mô hình / vẽ hình cho paper / vẽ từ code" for a paper, thesis, poster or slide deck, points at model code and wants a figure of it, or gives a reference figure and asks for one "in the same style", even if they do not mention PowerPoint.
---

# Paper architecture diagrams in PowerPoint

You draw with a Python script that calls `scripts/archdraw.py`. It writes a **.pptx of native
shapes** (every block, arrow and label editable in PowerPoint), a **.pdf** (vector, for LaTeX)
and a **.png** preview you look at to check the result.

A good figure needs three things, in this order, and this skill guides each one:
1. **The right content** — the architecture as it really is, taken from the code when there
   is code, not reconstructed from a vague description.
2. **A design** — which kinds of component exist, one colour per kind, and a grid layout.
3. **Faithful execution** — the theme's look, untouched, and positions computed from
   constants and anchors so nothing is misaligned ("lệch").

## Workflow

### 1. Get the architecture — from the code whenever it exists

A prose description loses the details that make a figure correct: where the residual is
taken, what is concatenated with what, which branch is gated, how many times a block repeats,
which layer is different. Code has all of it. If the user has a repo, a model file, a config or
pastes code, read it before planning anything:

- **Find the entry point.** The model class named in the config/registry or the training
  script (`build_model`, `get_model`, `MODEL.NAME`, `@register_model`, `class XxxModel(nn.Module)`).
  `grep -rn "class .*(nn.Module)" <repo>` lists candidates.
- **Read `__init__` for the parts and `forward` for the flow.** `__init__` tells you which
  submodules exist and their sizes; `forward` gives the order, and is the only place that shows
  residual adds (`x = x + f(x)`), concatenations (`torch.cat`), splits (`chunk`, `split`),
  gating/multiplication, normalisation placement (pre- vs post-norm), and loops
  (`for blk in self.blocks`).
- **Read the config for counts and dims**: depth, number of experts/heads, top-k, channel
  widths, strides, and patterns such as `attn_every=4` or `if i % 4 == 3`.
- **Descend only as deep as the figure needs.** Main figure = top-level `forward`; a zoom-in
  panel = one submodule's `forward`. Don't draw every Linear.
- **Shapes, if useful and torch is available:** instantiate with a small config and run a dummy
  input with forward hooks printing `type(m).__name__, out.shape`; `print(model)` gives the tree.
  Never run training code or anything with side effects.
- **Use the code's names** for labels unless the paper uses others (ask if they differ).
- **Code vs paper:** if the repo also has a paper figure or README diagram and the code differs
  (an extra branch, a removed loss, a different order), draw the code and list the differences.
- **Not Python?** The same reading works in any language: in C/CUDA (llm.c) find the forward
  function and the struct of parameter tensors; in JAX/Flax read `__call__` / `@nn.compact`;
  in Keras read `call()` or the functional-API graph (`x = Layer(...)(x)`); in configs (YAML/JSON)
  read layer lists and repeat counts.

Write the result as a short **spec** at the top of your build script (docstring): nodes with
their kind, edges in order (mark residual / concat / gate / split), groups and repeat counts,
which block gets a zoom panel, tensor shapes where shown. If there is no code, write the same
spec from the user's description and list anything you had to assume — then confirm the
ambiguous points with the user instead of guessing silently. When you can't ask (one-shot
request, batch run), make the most standard choice and list every assumption in your reply.

### 2. Design before drawing

- **Style** — see "Choosing a style" below. Never assume the user knows the theme names.
- **Role table** — the most important design step. List the *kinds* of component in the
  spec and give each one theme role (= one fill). Same kind → same role everywhere, including
  inside zoom panels; different kinds → different roles. 3–5 roles per figure. Example for a
  detector in `office`: stage/backbone block → `block`; 1×1 conv, Up/Downsample, DP → `conv`;
  CSP/fusion → `csp` (ellipse); stem → `stem`; pooling → `pool`; heads → `head`; a summarised
  sub-network → `neck`. A figure where everything has the same fill looks flat and amateur.
- **Canvas** = final printed size in pt so fonts are real: 504 wide for two columns, 245 for one.
  Pick the height to fit the content; empty bands mean the canvas is too tall.
- **Grid sketch**: decide flow direction, then name the columns/rows (`X_IN, X_ENC, …`,
  `Y_TOP, Y_MID, …`) and standard block sizes. Every node sits on a grid intersection.

### 3. Write the build script — start from the closest example, read it fully

Open the closest example **and its PNG** before writing, read the whole script (they are short
and verified), and copy its structure, constants block and idioms:

- `examples/fig1_hybrid_transformer.py` — pastel; bottom-up stack, residual loops, add nodes,
  accent side path, dashed zoom panels, N× labels, legend, multi-head ghosts. (LLM, MoE, SSM)
- `examples/fig4_detector.py` — office; L→R overview with 3D pyramids and plates, curved
  fan-out, solid green panels, FPN/PAN grid with concat/add nodes. (CNN, detector, segmentation)
- `examples/fig5_detr_pretrain.py` — classic; two sub-figures from one function, gradient
  sheets, token column, vertical-text encoder, query tokens, attention mask, braces, losses.
  (DETR, MAE, self-supervised, anything with photos)
- `examples/fig3_world_model.py` — vivid; repeated time-step columns, shared wide block with
  links passing behind it (`behind=True`), legend panel, accent links. (RL, world models,
  unrolled sequences, decision transformers)

Full API with every parameter: `references/api.md`. Why each reference looks the way it does:
`references/styles.md`. If you need a signature that isn't documented, read the function in
`scripts/archdraw.py` rather than guessing.

Import it by absolute path so the script runs from anywhere (the outputs folder, a repo):
`sys.path.insert(0, "<absolute path of this skill>/scripts")`.

**Let the theme do the styling.** Pass `role=` names and theme colour names (`"accent"`,
`"panel"`; any role name also works as a colour, e.g. `colors=["conv", "csp"]`), not hex codes, line widths or arrowhead sizes. The themes were measured from the
reference figures; hand-picked colours and `lw=` overrides are the main reason a figure ends up
"off" — heavier lines, mismatched greys, colours that don't belong to the palette.

### 4. Run, read the warnings, look, iterate

`d.save()` prints `WARN` lines from `check()`: text overflowing its block, overlapping
nodes/labels, things off canvas, arrow ends that touch nothing, **links running through a
label or a block they don't connect to**, **links or blocks sitting on a frame edge**, unknown
LaTeX. Fix each one that isn't intentional: free ends (figure inputs/outputs) get `stub=True`;
a link that is meant to pass behind a wide shared block gets `behind=True`. Typical fixes: give
the frame more `pad` so residual loops and split points are inside it, move the link to a free
column/row, narrow a block so a side line clears it.

Then Read the PNG, and zoom into dense regions:
`python scripts/archdraw.py zoom fig.png x0 y0 x1 y1` (pt; the crop goes to the system temp
dir and its path is printed, so the outputs folder stays clean). Compare with the example's PNG /
the user's reference side by side and ask: same line weight? same arrowhead size? are colours
only from the role table? is spacing even? any big empty area? Usually 2–3 rounds.

### 5. Deliver

The .pptx plus .pdf/.png. Tell the user blocks, arrows and labels are separate editable
shapes; composites (3D plates, op nodes, token rows, legends) are groups — double-click to
edit a part; what you assumed where the code/description was ambiguous.

## Choosing a style

Users rarely know style names. Work out which of these four cases you are in:

1. **They gave a reference** (a figure image, a screenshot of a paper, "like the figure in
   paper X" with the image attached). Build a theme from it:
   `python scripts/archdraw.py theme ref.png <closest built-in> > style.json` — this pulls the
   fill colours (as `role1..roleN`, largest area first), outline/text colour and accent.
   Then *look at the reference* and finish the file: rename each role to the component kind
   that uses it (`"attn"`, `"memory"`, …), and set what colour can't tell you — `font`
   (serif vs sans), `radius` (0 = square corners, 2–4 = rounded), `lw` (outline weight),
   `shadow`, `bold` titles, `shape` ("rect"/"round"). Use it with
   `Diagram(504, 300, theme="style.json")` and compare your PNG with the reference side by
   side. Keep the JSON next to the figure so the next figure in the paper matches.
2. **They described it in words.** Map the words to the closest built-in, then adjust:
   "soft / pastel / like LLM papers" → `pastel`; "flat / PowerPoint-like / CNN" → `office`;
   "black and white / minimal / print-friendly" → `classic`; "colourful / bold / poster" →
   `vivid`; "modern / grey / slides / sans-serif" → `slate`. "Dark", "IEEE style", "match my
   university colours" etc. → a custom theme: start from the closest built-in and override
   (`theme={"base": "slate", "font": "Arial", "roles": {...}}`).
3. **They have a house style** (a `style.json` from an earlier figure, or lab colours):
   reuse it as is — consistency across a paper beats any single figure's looks.
4. **No preference.** Pick by content — `python scripts/archdraw.py themes` lists what each
   built-in suits — say which you used and in one line name an alternative ("I used the soft
   pastel style; a flat black-and-white version for print is one line to switch"). If the
   user seems unsure what they want, render `python scripts/archdraw.py gallery styles.png`
   (one sample per built-in) and show it so they can point at one.

A style change is a one-line change (`theme=`), so build the figure with `role=` names and
theme colour names, never hex codes in the drawing calls — then switching style recolours
everything consistently.

## Built-in style cards

Each card describes a style measured from a well-known kind of paper figure. Stay inside
the card unless the user asks otherwise.

**`pastel`** (soft LLM-paper look) — rounded blocks, light fills, thin dark-grey
outline, soft shadow, serif 7–9 pt. Roles: `attn` blue, `ffn` green (FFN/MoE/experts),
`linear` pink (projections), `norm` light grey (norm/embedding/conv), `routed` lavender,
`gate` stronger red for one highlighted block. Accent `residual` maroon for one special path
only. Octagons for nonlinear ops/conv, ⊕/⊗ circles, dashed rounded zoom frames with grey
dotted zoom lines, legend in a free corner.

**`office`** (flat PowerPoint look, detectors/CNNs) — square corners, flat fills, black 0.6 pt outlines, thin
0.5 pt dark-grey links with small heads, Times 8–9 pt. Roles: `block` pale lavender (stages),
`conv` steel blue (1×1 conv, Up/Downsample, DP), `csp` green **ellipse**, `stem` grey-blue,
`pool` peach, `head` orange with green outline, `neck` yellow with green outline (summary block).
Sub-networks sit in **solid green** panels (`frame(..., line="panel", dash="solid")`) captioned
at the bottom; the zoom panel for heads is **dashed green, rounded**. Feature maps are **thin
plates** (`d.plate`) or slab **pyramids** (`d.pyramid`), white/grey faces with the blue
outline — never fat cubes. Concat/add are small white circles (`op("c")`, `op("+")`).

**`classic`** (black & white with call-outs, DETR/MAE-style) — white blocks with black 0.75 pt outlines, **bold** serif
for main block titles only, regular weight for normal labels, red (`red`) and blue (`blue`)
bold call-outs for the 2–4 key ideas, black thin arrows with small heads. Encoders/decoders/CNNs
are trapezoids; stacked gradient sheets for encodings; grey tokens (`token`) in a rounded column.
**Images are photos** (`d.image(..., path=...)`) or the grey placeholder — never invent
colourful pixel grids. Patch grids use `d.matrix` with neutral greys (visible ≈ `#D9D9D9`,
masked ≈ `#7F7F7F`) or a photo split into tiles. The saturated `queries` colours are only for
DETR-style object queries; other learned tokens (mask tokens, [CLS]) are white or `token` grey
with a `blue` outline, so the eye goes to the call-outs, not to a column of bright squares.

**`vivid`** (colourful) — saturated fills with darker same-hue outlines, magenta `link` accent,
grey legend panel. **`slate`** (modern grey) — borderless grey pills, one dark central block, blue
tokens, sans-serif, red title/loss text.

Named colours per theme are listed in `references/styles.md`. Small tweaks without a theme
file: `Diagram(504, 300, theme="pastel", font="CMU Serif", roles={"memory": ("#FFF2CC", None,
None)})`.

## Universal style rules (hold for every style, built-in or custom)

- **Colour = component kind** (role table above); legend when more than ~3 fills.
- **Pastel fills, thin darker outlines.** Never saturated fills + thick black borders together.
- **One accent colour** for one special path or the call-outs; normal flow stays dark grey/black.
- **Uniform geometry.** Same-kind blocks share width and height; stacks share one centre x;
  rows share one centre y; constant pitch. Block height ≈ 1.7–2× font size.
- **Orthogonal arrows** for data flow; smooth curves only for fan-out/decoration; diagonals only
  for merges into one node and dotted zoom lines.
- **Arrows land on edges**, at midpoints or even fractions (`b.bottom(0.25)`), ≥ 8 pt of shaft.
- **Operators** are small circles (⊕ ⊗ © σ), radius 4–6 pt, drawn with `op()`.
- **Hierarchy through containers**: dashed frames for zoom/repeated groups, solid panels for
  named sub-networks, captions under panels.
- **3D only for tensors** (plates, pyramids, sheets) and multi-head ghosts (`stack=1..2`).
- **Typography**: serif 7–9 pt, annotations 1 pt smaller, captions 9–10 pt, math via `$...$`.
- **White space**: ≥ 6 pt between a label and any line or block; frames padded 6–10 pt; no
  large empty bands — shrink the canvas or move the legend into the gap.

## API at a glance (pt units, y grows downward, (cx, cy) = centre)

```python
import sys; sys.path.insert(0, "<this skill>/scripts")
from archdraw import Diagram
d = Diagram(504, 300, theme="pastel")
a = d.block(cx, cy, w, h, "Linear", role="linear")          # shape= round|rect|pill|ellipse|octagon|hexagon
b = d.block(cx, cy - 40, w, h, "Multi-Head Attention", role="attn", stack=2)   # ghost copies behind
d.arrow(a.top(), b.bottom())                               # anchors: top/bottom/left/right(f), corner(), at(deg)
d.arrow(x.right(), y.left(), route="hvh", mid=200)        # orthogonal: hv | vh | hvh | vhv | via=[...]
d.curve(p, q, start="h", end="h")                          # smooth link
s = d.op(cx, cy, "+")                                      # "+", "x", "c", "σ", "α" ...
d.frame([a, b, s], pad=8, label="Encoder", label_pos="bottom")   # dashed/solid container
d.zoom(b, detail_frame)                                    # dotted zoom lines
d.trapezoid(cx, cy, w, h, "ENC", narrow="right")           # encoders/decoders, projections
d.plate(cx, cy, h, thick=5, label="C3")                    # feature map (thin 3D plate)
d.pyramid(...); d.cuboid(...); d.sheets(...)               # feature pyramids, tensors, stacked maps
d.tokens(cx, cy, n, labels=["$\\hat{R}$", "$s$", "$a$"], colors=["ffn", "attn", "linear"])
d.matrix(...); d.image(..., path=..., text="mask")         # masks/patch grids, photos/placeholder
d.series(x0, cy, w, h, seed=1)                             # time-series glyph (forecasting inputs)
d.chain(items, (x0, Y), axis="x", gap=10)                  # row of mixed widths, equal gaps
d.arrow(src.top(), add.toward(src.center))                 # fan-in onto a node's outline
d.text(x, y, "$S_{t+1}$", align="l"); d.label(point, "q", side="left")
d.legend(x, y, [("Shared Expert", {"role": "ffn"}), ("Concat", {"op": "c"})], frame=True)
d.save("out/figure.pptx")                                  # + .pdf + .png + WARN lines
```

Text markup: `**bold**`, `$x_t$`, `$x_{t+1}$`, `$W^{(i)}$`, `\n`. Inside `$...$` the common
LaTeX commands become Unicode: Greek, `\hat \tilde \bar \vec`, `\top \times \cdot \sum
\sqrt{} \frac{}{} \to \in \le \oplus \otimes`, `\mathcal{L} \mathbb{R}`, `\text{}`/`\mathrm{}`
(upright), spacing `\, \!`. Anything else is printed as typed and reported. Or segments
`[("Loss", {"color": "red", "bold": True}), (": Alignment", {})]` for mixed styles. Unicode works
(α β σ ⊕ ⇒ ℒ Ŝ). For anything archdraw lacks, use python-pptx on `d.slide.shapes`, then
`d._reg(shape, layer)` so it joins the z-ordering.

## Layout recipes

- **Vertical stack (transformer layers):** constants `CX, BW, BH, PITCH`; loop layers making block + add
  node; residual = `d.arrow((CX, y_split), add.left(), via=[(XL, y_split), (XL, add.cy)])`.
  Flow bottom→top. A "1 in every k layers differs" pattern = k−1 normal layers + 1 special
  layer in one bracket labelled `× N/k`.
- **Left→right pipeline:** one row constant `Y`; `d.chain(items, (x0, Y),
  step, axis="x")`; side branches on their own rows.
- **Grid network (FPN/PAN):** one constant per column and per row; nodes on intersections;
  feedback links `via=` a jog row between main rows; `d.dot()` at split points.
- **Repeated columns (time steps):** `column(t, x)` per step; shared wide block spans them.
- **Sub-figures (a)/(b):** `panel(ox, variant)` with panel-local x; "(a) …", "(b) …" captions.
- **Zoom-in detail:** summary block in the main flow, detail in a dashed frame, `d.zoom()`.
  If the dotted zoom lines cross other items, pick the corners: `d.zoom(src, dst,
  pairs=[("tr", "tl"), ("br", "bl")])`, or move the detail panel beside its source.
- **U-Net / encoder–decoder (segmentation):** encoder column going down on the left, decoder
  going up on the right, same row per resolution; skip links straight across each row
  (concat `op("c")` or attention gate before the decoder block); bottleneck centred below.
  Feature maps as `plate`s (h ∝ resolution, thick ∝ channels) in `office`, or blocks with
  `C×H×W` labels in `pastel`. Repeat counts per stage as "× n" next to the block.
- **Fan-in segmentation head (FPN → mask):** P2–P5 in one column, each through its own small
  conv/upsample row ending on one x, then arrows into one ⊕/© node using
  `node.toward(src_point)` so every arrow hits the circle's outline radially.
- **Interleaved token sequence (decision transformer, VLA):** `d.tokens(..., labels=[R̂, s, a,
  ...], colors=[role per kind])` under one wide shared block; per-token arrows up into it and
  predicted tokens above; group timesteps with thin brackets or alternating column spacing.
- **Time-series inputs (forecasting, TimeXer/PatchTST):** `d.series()` glyphs per variate (a
  different `seed` each), patching drawn as a short `tokens()` row, endogenous vs exogenous
  variables in two roles; draw the glyph, then `d.arrow(glyph.right(), ...)`.

## Before you hand it over

- Spec at the top of the script matches the code / description; assumptions listed.
- No WARN lines left except ones you understood and accepted (and said why).
- Frames padded so every residual loop, split dot and side input of the group is inside; no
  link drawn along a frame edge; stack ghosts ≥ 10 pt away from arrows that pass beside them.
- PNG checked at full view **and** zoomed on dense regions, compared with the example/reference.
- Every fill comes from the role table; no hand-picked hex colours, no `lw=` overrides
  without a reason; legend present if more than ~3 fills.
- Fonts ≥ 6.5 pt, nothing touching, no large empty bands, captions centred under panels.
- If LibreOffice is missing, the .pptx is still produced; say the preview step was skipped.
  Times New Roman previews with the metric-identical Liberation Serif, so layouts match
  PowerPoint; Calibri needs Carlito for the same guarantee.

Requirements: `python-pptx`, `Pillow`; LibreOffice (`soffice`) + `pdftoppm` for previews.
