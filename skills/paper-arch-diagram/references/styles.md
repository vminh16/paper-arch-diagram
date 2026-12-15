# Style analysis of the reference figures

Colours below were sampled from the reference images the user supplied; they are the theme
values in `scripts/archdraw.py`. Use this file to (a) understand *why* each style works so you
can apply it to new architectures, and (b) build a custom theme from a new reference.

## Contents
- `pastel` — the default for transformer-style figures
- `office` — CNN / detector figures with 3D tensors
- `classic` — black & white with photos and call-outs
- `vivid` and `slate`
- Names you can pass per theme
- Colour harmony rules
- Building a theme from a reference image

## pastel — soft LLM-paper look (example: examples/fig1_hybrid_transformer)

Composition: main stack on the right (flow bottom→top), two dashed detail panels on the left
(MoE on top, attention block below), dotted zoom lines linking each panel to the block it
details. A maroon side system (α mixers + vertical buses) carries a second idea without
cluttering the main flow.

| role | fill | use |
|---|---|---|
| attn | `#C8DCF5` | attention / token mixer (KDA, MoonViT) |
| ffn | `#CBE7CF` | FFN, MoE, experts (shared) |
| linear | `#F6D3CE` | linear / projection / MLP |
| gate | `#E6B3B2` | a highlighted variant (Gated MLA) — same hue, deeper |
| norm | `#F3F3F4` | norm, embedding, earlier blocks, conv, L2 |
| routed | `#DCDFF0` | secondary group (routed experts) |

Outline `#383B41` 0.75 pt, corner radius 2.5 pt, soft drop shadow (gives the slight 3D lift).
Arrows `#262626` 0.75 pt, small triangle heads, rounded corners (4 pt).
Accent colours: residual `#824B50` (maroon lines), α symbol `#C0504D`, math labels `#283048`
(bold italic q, k, v), repeat labels `1×`/`3×` `#8B6A4F`, faded `#A6A6A6`.
Details worth copying: add nodes are rounded squares with +; residual loops run on the left at
a fixed x; side mixers sit at a fixed x on the right with a tiny `w` box above; inactive
experts are faded; multi-head paths are shown by 1–2 translucent ghost copies (`stack`);
Conv/L2 are octagons; gates σ are tiny circles with red σ; bottleneck = hourglass trapezoids.
Block height 14 pt at 8 pt text; pitch 44 pt between layers (block + add node).

## office — flat PowerPoint look (example: examples/fig4_detector)

Composition: overview strip on top (image → backbone pyramid → neck → pyramid → heads →
zoomed head), two solid green panels below that open up the backbone and the neck, linked by
dotted zoom lines. Panels have their caption centred at the bottom inside.

| role | fill | outline | use |
|---|---|---|---|
| conv | `#C2D6EC` | `#262626` | 1×1 conv, DP, upsample |
| block | `#DCE3F2` | `#262626` | backbone stages |
| stem | `#D7DCE4` | `#262626` | stem |
| pool | `#F1CDB1` | `#262626` | pooling |
| csp | `#CADFB8` | `#262626` | fused blocks — **ellipse** shape |
| head | `#EAB48A` | `#7EAB55` | heads |
| neck | `#F9DA78` | `#7EAB55` | highlighted module |

Panel frame `#7EAB55` solid 1 pt, square corners; zoomed sub-panel = same green, dashed,
rounded. 3D slabs/plates: top `#CDCDCD`, other faces white, outline `#385492`. Square corners
everywhere, no shadow, Times 8.5–9 pt, dark-grey 0.5 pt links with small arrowheads. Side annotations (`x3`,
`384 → 96, /32`) in 8 pt plain text right of / under boxes. FPN/PAN is a strict grid: one x per
column, one y per pyramid level, upsample/DP boxes on in-between rows, junction dots at splits,
outputs leave to the right with two-line labels (`P4` / `96, /16`). Curved arrows only in the
overview strip.

## classic — black & white with call-outs (example: examples/fig5_detr_pretrain)

White boxes, black 0.75 pt outline, thin arrows with small heads, **bold** serif titles (Transformer Decoder), tall encoder
with vertical text. Colour only where it carries meaning: query tokens
(`#F25F78 #6FC683 #3A8FEC #F2C14E #E8833A #3FC1E8`), red bold call-outs `#C00000`
("frozen backbone", "feature reconstruct"), blue bold `#0432FF` for the new mechanism
("query shuffle", "attention mask"). Gradient sheets (`#4D4D4D` → white) for positional
encodings; grey `#BFBFBF` token squares in a rounded frame with ⋮; fat grey block arrow
(`#BFBFBF` fill, `#7F7F7F` line) to show "is applied to". Photos as real images. Loss
formulas with a left brace. Sub-figure captions "(a) …", "(b) …" 10 pt, centred under each
panel, both panels drawn by the same function so they align.

## vivid — colourful (example: examples/fig3_world_model), and slate — modern grey

vivid: saturated fill + darker same-hue outline (green `#7AB89B`/`#006934`, orange
`#FF9900`/`#EA5F00`, purple `#D0BDF8`/`#7D2F8D`, blue `#ACCAFF`/`#036DB7`, policy
`#E7767E`/`#A30A5E`), magenta accent links `#A30A5E`, legend in a grey rounded panel
`#DBDCDC`. Works for many small tokens where colour is the main code.

slate: borderless light-grey pills `#EEEEED` with grey text `#404040`, one dark block
`#686866` with white text for the central model, thick blue `#1C499A` pills for embeddings,
grey arrows `#8E8E8C`, red section titles `#E00000`, coloured input labels (human blue
`#1C499A`, robot purple `#7B2C6E`), dotted separator between stages. Sans-serif (Calibri).

## Names you can pass per theme

Generated from `THEMES` in archdraw.py. Any of these works wherever a colour is accepted
(`color=`, `fill=`, `line=`, `colors=`); role names give that role's fill. A name missing
from a theme (e.g. `red` in `pastel`) raises an error listing the valid ones.

| theme | roles | colours |
|---|---|---|
| pastel | `attn`, `ffn`, `linear`, `gate`, `norm`, `routed`, `conv`, `plain` | `residual`, `faded`, `math`, `accent`, `label`, `zoom` |
| office | `conv`, `block`, `stem`, `pool`, `csp`, `head`, `neck`, `plain` | `panel`, `faded`, `accent`, `zoom`, `cube_line` |
| classic | `block`, `token`, `dark`, `plain` | `red`, `blue`, `orange`, `faded`, `sheet`, `arrow_fill`, `arrow_line`, `queries` |
| vivid | `net`, `env`, `inner`, `sample`, `policy`, `plain` | `link`, `legend_bg`, `faded` |
| slate | `soft`, `dark`, `token`, `plain` | `title`, `loss`, `blue`, `purple`, `faded` |

## Colour harmony rules

- Pick fills from one lightness band (HSL L ≈ 85–93 % for pastel) and vary hue; outlines
  either one neutral dark grey or each fill's own hue at L ≈ 25–35 %.
- Related modules: same hue, different lightness (ffn vs gate in pastel). Unrelated: different
  hue, same lightness.
- At most one strong accent; use it for lines or small text, not big fills.
- Greys carry "infrastructure" (norm, embedding, earlier layers); colour carries the paper's
  contribution — highlight the novel block with the most distinctive fill.
- Text on pastel: near-black. Text on a dark fill: white.
- Check in greyscale mentally: neighbouring fills should still differ in lightness slightly or
  be separated by outlines.

## Building a theme from a reference image

1. `python scripts/archdraw.py theme ref.png <closest built-in> > style.json` writes a starter
   theme file:
   ```json
   {
     "base": "pastel",
     "line": "#44474C", "text": "#44474C", "arrow": "#44474C",
     "roles": {
       "role1": ["#F3F3F4", null, null],
       "role2": ["#C8DCF5", null, null],
       "role3": ["#F6D3CE", null, null]
     }
   }
   ```
   Roles are `[fill, outline, text colour]`; `null` = the theme's default. Large light colours
   become roles (largest area first), the commonest dark colour the outline/text, a saturated
   mid colour the `accent`. Grey anti-aliasing is filtered out, but check each role: drop
   one that is only a shadow or a photo.
2. Look at the reference and rename each role after the component kind that uses it
   (`"role2"` → `"attn"`). Keep the built-in role names where they fit, so examples written
   for that base keep working.
3. Add what colour can't tell: `font`, `size`, `radius` (0 square, 2–4 rounded), `lw`
   (outline pt), `shadow`, `bold` titles, `shape` ("rect"/"round"), `frame_line`,
   `frame_dash`, `arrow_lw`, `head` (`["triangle", "sm", "sm"]`). Any key of a built-in theme
   in `scripts/archdraw.py` (`THEMES`) can be set.
4. `Diagram(504, 300, theme="style.json")`; render and compare with the reference side by
   side; adjust the file, not the drawing calls. `python scripts/archdraw.py palette ref.png 30`
   prints raw colour counts if you need to dig further.

Without a reference image, the same file format makes a house style or a variant
("IEEE black & white", "dark slides"): `{"base": "classic", "font": "Arial", ...}`.
