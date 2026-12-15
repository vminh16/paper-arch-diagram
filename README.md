<div align="center">

# paper-arch-diagram

### Your model code in. A paper-ready architecture figure out — as editable PowerPoint.

An agent skill that makes Claude Code, Codex, Cursor, Gemini CLI or opencode **read your
model's source**, then draw it in the style of top ML papers — native shapes you can still
drag around, plus a vector PDF for LaTeX.

<a href="https://github.com/vminh16/paper-arch-diagram/actions/workflows/ci.yml"><img src="https://github.com/vminh16/paper-arch-diagram/actions/workflows/ci.yml/badge.svg" alt="CI"></a>
<a href="#install"><img src="https://img.shields.io/badge/works_with-Claude_Code_·_Codex_·_Cursor_·_Gemini_·_opencode-6E56CF?style=flat-square" alt="agents"></a>
<a href="#styles-pick-one-or-bring-your-own"><img src="https://img.shields.io/badge/styles-5_built--in_+_yours-F0A63C?style=flat-square" alt="styles"></a>
<a href="LICENSE"><img src="https://img.shields.io/badge/license-MIT-green?style=flat-square" alt="MIT"></a>

**[Install](#install) · [Why](#the-problem) · [Styles](#styles-pick-one-or-bring-your-own) · [Gallery](#gallery) · [How it works](#how-it-works) · [FAQ](#faq)**

<img src="skills/paper-arch-diagram/examples/fig1_hybrid_transformer.png" width="820" alt="A hybrid transformer figure drawn by the skill">

<sub>Every block, arrow and label above is a separate PowerPoint shape. Drawn by
<a href="skills/paper-arch-diagram/examples/fig1_hybrid_transformer.py">a 180-line script</a> the agent writes for you.</sub>

</div>

---

## The problem

The architecture figure is the first thing reviewers look at and the last thing anyone has
time for. So it ends up:

| What usually happens | What this skill does instead |
|---|---|
| Drawn **from memory** of the model — the residual is in the wrong place, the 1-in-4 attention layer is missing, the paper says 6 experts and the config says 8 | The agent **reads the code first**: `__init__` for the parts, `forward` for the flow, the config for the counts. It lists every assumption and every place the code disagrees with the paper |
| **Five shades of blue**, thick black borders, a rainbow of fills nobody can decode | **One colour per kind of component**, chosen from palettes measured from real paper figures; legend when needed |
| Arrows that **almost** touch boxes, blocks a pixel off from their neighbours | Every position comes from anchors and a named grid, so arrows land exactly on edges; a **linter** catches overlaps, loose ends, links through labels |
| A **screenshot** or a TikZ file only one co-author can edit | A real **.pptx** — everyone can nudge it — plus **.pdf** (vector, for LaTeX) and **.png** |
| Figure 3 looks nothing like Figure 1 | Save the style once as a small JSON file; **every figure in the paper uses it** |
| "Make it look like the figure in *that* paper" — hours of colour-picking | Give the agent the image: **one command extracts the palette** into a theme file |

## What you get

- **Correct content.** Works from PyTorch, JAX/Flax, Keras, C/CUDA (tested on llm.c) or a
  config — not just a prose description. Tested on real repos with short prompts in English,
  Vietnamese and Chinese.
- **Paper look, by default.** Pastel blocks with thin outlines, 3D feature-map plates and
  pyramids, ⊕/⊗/© operator nodes, dashed zoom-in panels, stacked multi-head ghosts, token
  rows, braces, LaTeX-style math (`$\hat{y}_t$`, `$QK^\top/\sqrt{d_k}$`).
- **Editable.** Native PowerPoint shapes and groups — no images pasted in.
- **Self-checking.** The agent renders, reads the warnings, looks at the PNG, zooms into dense
  parts and fixes them before handing over.
- **Your style.** Five built-in styles, or one made from your reference figure, your lab's
  colours, or a one-line description.

## Install

**Every agent on this machine** (Claude Code, Codex, Cursor, Gemini CLI, opencode, `~/.agents`):

```bash
curl -fsSL https://raw.githubusercontent.com/vminh16/paper-arch-diagram/main/install.sh | bash
```

<sub>Prefer to read it first: <code>git clone https://github.com/vminh16/paper-arch-diagram && bash paper-arch-diagram/install.sh --dry-run</code>. Remove with <code>--uninstall</code>.</sub>

<details>
<summary><b>Per agent</b></summary>

| Agent | Command |
|---|---|
| Claude Code (plugin) | `claude plugin marketplace add vminh16/paper-arch-diagram && claude plugin install paper-arch-diagram@paper-arch-diagram` |
| Claude Code (skill only) | `bash install.sh --only claude` → `~/.claude/skills/paper-arch-diagram` |
| Claude.ai / desktop app | Zip the `skills/paper-arch-diagram` folder and upload it under *Settings → Capabilities → Skills* |
| Codex CLI | `bash install.sh --only codex` |
| Cursor | `bash install.sh --only cursor` |
| Gemini CLI | `gemini extensions install https://github.com/vminh16/paper-arch-diagram` |
| opencode | `bash install.sh --only opencode` |
| `skills` CLI agents | `npx skills add vminh16/paper-arch-diagram` |
| Anything else | Point it at [`AGENTS.md`](AGENTS.md), or copy `skills/paper-arch-diagram/` where it loads skills |

</details>

**Needs** Python 3.10+ and `pip install python-pptx Pillow`. For previews: LibreOffice
(`soffice`) + poppler (`pdftoppm`); without them you still get the `.pptx`.

## Use

Just ask, in your own words and language:

```text
draw the architecture of the model in src/model.py as a two-column paper figure
```
```text
vẽ hình kiến trúc mô hình trong repo này cho paper, màu nhẹ nhàng
```
```text
把这个仓库里的 FPN 画成论文风格的结构图
```
```text
redraw this figure (attached) for my paper, but with 6 experts and our colours
```

You get `figure.pptx`, `figure.pdf`, `figure.png`, and the build script — change a number,
re-run, done.

## Styles: pick one, or bring your own

You don't need to know any style names. The agent handles three situations:

**1 · "I don't know, make it look good."** It picks by content (LLM → soft pastel, CNN →
flat with 3D plates, pipeline → black & white with call-outs), tells you which, and can show
you all five:

<img src="docs/styles.png" width="760" alt="The five built-in styles">

<sub>Generate this yourself: <code>python skills/paper-arch-diagram/scripts/archdraw.py gallery styles.png</code></sub>

**2 · "Make it look like this figure."** Attach any figure — from a paper, a poster, your
advisor's slides. The agent extracts its palette into a theme file, names each colour after
the component that uses it, matches fonts, corners and line weights, and compares the result
side by side:

```bash
python archdraw.py theme their_figure.png pastel > our_style.json
```
```json
{
  "base": "pastel",
  "line": "#44474C", "text": "#44474C", "arrow": "#44474C",
  "roles": {
    "attn":   ["#C8DCF5", null, null],
    "ffn":    ["#CCE7D4", null, null],
    "linear": ["#F6D3CE", null, null]
  }
}
```

**3 · "Use our style."** Lab colours, venue rules (IEEE black & white, sans-serif slides,
dark mode) — describe them or write the JSON once. Every later figure uses
`theme="our_style.json"`, so the whole paper matches. Switching style is one line: figures are
drawn with component *roles*, not hard-coded colours.

## Gallery

| Transformer / MoE / SSM — `pastel` | CNN detector with 3D tensors — `office` |
|---|---|
| ![](skills/paper-arch-diagram/examples/fig1_hybrid_transformer.png) | ![](skills/paper-arch-diagram/examples/fig4_detector.png) |
| **Pre-training pipeline — `classic`** | **World model, unrolled — `vivid`** |
| ![](skills/paper-arch-diagram/examples/fig5_detr_pretrain.png) | ![](skills/paper-arch-diagram/examples/fig3_world_model.png) |

Each is built by a short script in [`examples/`](skills/paper-arch-diagram/examples/) — the
agent starts from the closest one.

## How it works

```text
 your repo ──► 1. read the code ──► 2. design ──► 3. draw ──► 4. check ──► .pptx .pdf .png
               __init__, forward,    style, one    archdraw.py   linter + look at
               config → spec +       colour per    native        the PNG, zoom,
               assumptions           kind, grid    shapes        fix, repeat
```

`SKILL.md` is the playbook the agent follows; `scripts/archdraw.py` is a small python-pptx
library that makes the playbook exact — anchors on every edge, orthogonal routing with rounded
corners, 3D plates/pyramids, a layout linter, render/zoom/palette/theme tools. You can use it
directly:

```python
import sys; sys.path.insert(0, "skills/paper-arch-diagram/scripts")
from archdraw import Diagram

d = Diagram(245, 140, theme="pastel")                    # pt; 245 = one column
x   = d.block(122, 120, 80, 14, "Embedding", role="norm")
att = d.block(122, 85, 80, 14, "Multi-Head Attention", role="attn", stack=2)
ffn = d.block(122, 40, 80, 14, "FFN", role="ffn")
d.arrow(x.top(), att.bottom()); d.arrow(att.top(), ffn.bottom())
d.text(180, 85, r"$\mathrm{softmax}(QK^\top/\sqrt{d_k})V$", align="l", size=7)
d.save("out/block.pptx")                                 # + .pdf + .png + warnings
```

Docs: [agent playbook](skills/paper-arch-diagram/SKILL.md) ·
[API](skills/paper-arch-diagram/references/api.md) ·
[styles & custom themes](skills/paper-arch-diagram/references/styles.md)

## FAQ

**Does it run my code?** It reads it. If PyTorch is installed it may build the model with a
tiny config and one dummy input to print tensor shapes — never training or anything with side
effects. It tells you what it assumed.

**Do I need PowerPoint?** No. The `.pptx` opens in PowerPoint, Keynote, LibreOffice and Google
Slides; the `.pdf` goes straight into LaTeX.

**Can it match my paper's other figures?** Yes — give it one as a reference (style 2 above),
or save your style as JSON once (style 3).

**What does it not do?** It is not a TikZ generator, and very large figures may take the
agent two or three look-and-fix rounds. Previews come from LibreOffice, which renders
Times/Calibri with metric-identical fonts, so layouts match PowerPoint.

## Repository layout

```
skills/paper-arch-diagram/
  SKILL.md              the playbook the agent follows
  scripts/archdraw.py   drawing library, linter, render / zoom / palette / theme / gallery CLI
  references/           API and style references, loaded on demand
  examples/             verified example figures (.py + .pptx / .pdf / .png)
  evals/                test prompts in the `claude plugin eval` layout
.claude-plugin/ .codex-plugin/ .cursor-plugin/ gemini-extension.json   agent manifests
AGENTS.md  CLAUDE.md  GEMINI.md        entry points for agents that read context files
install.sh                             multi-agent installer
tests/                                 library self-test + "examples build with 0 warnings"
```

## Contributing

Issues and PRs welcome — especially **new styles** measured from a real paper figure (add a
theme + an example), new layout recipes, and reports of figures that came out wrong (attach
the code and the PNG). Run `python tests/test_archdraw.py && python tests/check_examples.py`
before a PR.

## License

[MIT](LICENSE)
