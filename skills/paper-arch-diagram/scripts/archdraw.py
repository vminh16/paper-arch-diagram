#!/usr/bin/env python3
"""archdraw - paper-style architecture figures as native, editable PowerPoint shapes.

Units are points (1 pt = 1/72 in). Origin is the top-left corner, y grows downward.
Every drawing call returns a Box whose anchors (top/bottom/left/right/center/at)
give exact edge points, so arrows land on edges instead of on hand-typed numbers.

    import sys; sys.path.insert(0, "<skill>/scripts")
    from archdraw import Diagram
    d = Diagram(300, 200, theme="pastel")
    a = d.block(150, 160, 90, 14, "Linear", role="linear")
    b = d.block(150, 120, 90, 14, "Attention", role="attn")
    d.arrow(a.top(), b.bottom())
    d.save("fig.pptx")            # also writes fig.pdf + fig.png and prints layout warnings

CLI:
    python archdraw.py render fig.pptx [dpi]          -> fig.pdf, fig.png
    python archdraw.py zoom fig.png x0 y0 x1 y1 [dpi]  -> crop (in pt) upscaled, for checking joints
    python archdraw.py palette ref.png [n]             -> dominant colours of a reference figure
    python archdraw.py themes                          -> built-in styles, in words
    python archdraw.py gallery out.png                 -> one sample per built-in style
    python archdraw.py theme ref.png [base] > my.json  -> starter theme file from a reference
                                                          figure; use Diagram(..., theme="my.json")
"""
import math
import os
import shutil
import subprocess
import sys
import tempfile
import unicodedata
from functools import lru_cache

from lxml import etree
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.dml import MSO_LINE_DASH_STYLE
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, MSO_AUTO_SIZE, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Pt

A_NS = "http://schemas.openxmlformats.org/drawingml/2006/main"
FRAME, LINK, NODE, TEXT = 0, 1, 2, 3  # z-layers: frames at the back, text on top


def emu(v):
    return int(round(v * 12700))


# --------------------------------------------------------------------------- themes
# Colours were sampled from the reference figures (see references/styles.md).
# role -> (fill, line, text); line/text None = theme default, "none" = no outline.
THEMES = {
    # pastel (measured from a hybrid-transformer LLM figure): LaTeX/TikZ pastel, thin dark outline, soft shadow, serif.
    "pastel": dict(
        font="Times New Roman", size=8, text="#1E1E1E", bold=False,
        line="#383B41", lw=0.75, radius=2.5, shadow=True, shape="round",
        arrow="#262626", arrow_lw=0.75, head=("triangle", "sm", "sm"), corner=4,
        frame_line="#4D4D4D", frame_dash="dash", frame_lw=0.9, frame_radius=8,
        zoom_line="#8C8C8C", op_r=4.5, token="#F3F3F4",
        cube=("#F3F3F4", "#FFFFFF", "#E1E1E1", "#383B41"),
        roles={
            "attn": ("#C8DCF5", None, None),     # attention / mixer (blue)
            "ffn": ("#CBE7CF", None, None),      # FFN / MoE / expert (green)
            "linear": ("#F6D3CE", None, None),   # linear / projection (pink)
            "gate": ("#E6B3B2", None, None),     # stronger red for a highlighted block
            "norm": ("#F3F3F4", None, None),     # norm / embedding / generic grey
            "routed": ("#DCDFF0", None, None),   # lavender secondary
            "conv": ("#F3F3F4", None, None),
            "plain": ("#FFFFFF", None, None),
        },
        colors=dict(residual="#824B50", faded="#A6A6A6", math="#283048",
                    accent="#C0504D", label="#8B6A4F", zoom="#8C8C8C"),
    ),
    # office (measured from a CNN detector figure): Office-style flat boxes, square corners, green panels, 3D slabs.
    "office": dict(
        font="Times New Roman", size=9, text="#000000", bold=False,
        line="#262626", lw=0.6, radius=0, shadow=False, shape="rect",
        arrow="#262626", arrow_lw=0.5, head=("triangle", "sm", "sm"), corner=0,
        frame_line="#7EAB55", frame_dash="solid", frame_lw=1.0, frame_radius=0,
        zoom_line="#404040", op_r=5, token="#C2D6EC",
        cube=("#CDCDCD", "#FFFFFF", "#FFFFFF", "#385492"),
        roles={
            "conv": ("#C2D6EC", None, None),     # conv / DP / upsample (steel blue)
            "block": ("#DCE3F2", None, None),    # backbone stage (pale blue)
            "stem": ("#D7DCE4", None, None),     # stem (grey-blue)
            "pool": ("#F1CDB1", None, None),     # pooling (peach)
            "csp": ("#CADFB8", None, None),      # fused/CSP block (soft green, use shape="ellipse")
            "head": ("#EAB48A", "#7EAB55", None),  # heads (orange, green outline)
            "neck": ("#F9DA78", "#7EAB55", None),  # neck / highlighted module (yellow)
            "plain": ("#FFFFFF", None, None),
        },
        colors=dict(panel="#7EAB55", faded="#A6A6A6", accent="#C00000", zoom="#404040",
                    cube_line="#385492"),
    ),
    # classic (measured from a DETR pre-training figure): black & white boxes, bold serif titles, red/blue call-outs.
    "classic": dict(
        font="Times New Roman", size=9, text="#000000", bold=True,
        line="#000000", lw=0.75, radius=0, shadow=False, shape="rect",
        arrow="#000000", arrow_lw=0.6, head=("triangle", "sm", "sm"), corner=0,
        frame_line="#404040", frame_dash="dash", frame_lw=0.75, frame_radius=5,
        zoom_line="#808080", op_r=6, token="#BFBFBF",
        cube=("#DFDFDF", "#FFFFFF", "#BFBFBF", "#000000"),
        roles={
            "block": ("#FFFFFF", None, None),
            "token": ("#BFBFBF", "#404040", None),
            "dark": ("#404040", None, "#FFFFFF"),
            "plain": ("#FFFFFF", None, None),
        },
        colors=dict(red="#C00000", blue="#0432FF", orange="#C55A11", faded="#A6A6A6",
                    sheet=("#4D4D4D", "#FFFFFF"), arrow_fill="#BFBFBF", arrow_line="#7F7F7F",
                    queries=("#F25F78", "#6FC683", "#3A8FEC", "#F2C14E", "#E8833A", "#3FC1E8")),
    ),
    # vivid (measured from a world-model figure): saturated fills with darker same-hue outlines, legend panel.
    "vivid": dict(
        font="Times New Roman", size=9, text="#000000", bold=False,
        line="#404040", lw=1.0, radius=4, shadow=False, shape="round",
        arrow="#000000", arrow_lw=0.8, head=("triangle", "sm", "sm"), corner=5,
        frame_line="#9E9E9F", frame_dash="solid", frame_lw=1.0, frame_radius=8,
        zoom_line="#808080", op_r=5, token="#ACCAFF",
        cube=("#C9DFD4", "#7AB89B", "#519D78", "#006934"),
        roles={
            "net": ("#7AB89B", "#006934", None),     # neural networks (green)
            "env": ("#FF9900", "#EA5F00", None),     # environment data (orange)
            "inner": ("#D0BDF8", "#7D2F8D", None),   # inner outputs (purple)
            "sample": ("#ACCAFF", "#036DB7", None),  # random samples (blue)
            "policy": ("#E7767E", "#A30A5E", None),  # policy (pink-red)
            "plain": ("#FFFFFF", "#404040", None),
        },
        colors=dict(link="#A30A5E", legend_bg="#DBDCDC", faded="#A6A6A6"),
    ),
    # slate (measured from a two-stage training figure): borderless light-grey pills, one dark block, sans-serif.
    "slate": dict(
        font="Calibri", size=9, text="#404040", bold=False,
        line="none", lw=0, radius=4, shadow=False, shape="round",
        arrow="#8E8E8C", arrow_lw=1.0, head=("triangle", "sm", "sm"), corner=0,
        frame_line="#8E8E8C", frame_dash="dot", frame_lw=1.0, frame_radius=0,
        zoom_line="#8E8E8C", op_r=5, token="#1C499A",
        cube=("#EEEEED", "#D9D9D8", "#BCBCBC", "none"),
        roles={
            "soft": ("#EEEEED", "none", "#404040"),
            "dark": ("#686866", "none", "#FFFFFF"),
            "token": ("#1C499A", "none", "#FFFFFF"),
            "plain": ("#FFFFFF", "#8E8E8C", None),
        },
        colors=dict(title="#E00000", loss="#C00000", blue="#1C499A", purple="#7B2C6E",
                    faded="#A6A6A6"),
    ),
}

# What each built-in theme looks like and what it suits, in words a user might say.
THEME_INFO = {
    "pastel": ("soft pastel, rounded, thin grey outlines, light shadow",
               "transformers, LLMs, MoE, SSM/Mamba, attention blocks"),
    "office": ("flat fills, square corners, green panels, 3D feature-map plates",
               "CNNs, detectors, FPN/PAN, segmentation, backbones"),
    "classic": ("black & white, bold titles, red/blue call-outs, photos",
                "DETR/MAE, self-supervised pipelines, method overviews"),
    "vivid": ("saturated colours with same-hue outlines, legend panel",
              "RL, world models, agents, unrolled time steps"),
    "slate": ("borderless grey pills, one dark block, sans-serif",
              "training pipelines, multi-stage systems, slides"),
}


def _tuplify(v):
    return tuple(_tuplify(x) for x in v) if isinstance(v, list) else v


def load_theme(theme):
    """A built-in theme name, a dict, or a .json file: {"base": "pastel", ...overrides}.
    Overrides use the THEMES keys; roles/colors are merged into the base's."""
    if isinstance(theme, str) and theme in THEMES:
        return {**THEMES[theme], "roles": dict(THEMES[theme]["roles"]),
                "colors": dict(THEMES[theme]["colors"])}
    if isinstance(theme, str):
        if not os.path.exists(theme):
            raise ValueError(f"theme must be one of {list(THEMES)}, a dict or a .json file; "
                             f"got {theme!r}")
        import json
        with open(theme) as f:
            theme = json.load(f)
    spec = {k: _tuplify(v) for k, v in theme.items() if not k.startswith("_")}
    base = load_theme(spec.pop("base", "pastel"))
    roles = {k: _tuplify(v) for k, v in spec.pop("roles", {}).items()}
    colors = {k: _tuplify(v) for k, v in spec.pop("colors", {}).items()}
    base.update(spec)
    base["roles"].update(roles)
    base["colors"].update(colors)
    return base


_SHAPES = {
    "round": MSO_SHAPE.ROUNDED_RECTANGLE, "rect": MSO_SHAPE.RECTANGLE,
    "pill": MSO_SHAPE.ROUNDED_RECTANGLE, "ellipse": MSO_SHAPE.OVAL,
    "octagon": MSO_SHAPE.OCTAGON, "hexagon": MSO_SHAPE.HEXAGON,
    "diamond": MSO_SHAPE.DIAMOND, "snip": MSO_SHAPE.SNIP_2_SAME_RECTANGLE,
}
_DASH = {"dash": MSO_LINE_DASH_STYLE.DASH, "dot": MSO_LINE_DASH_STYLE.ROUND_DOT,
         "sysdot": MSO_LINE_DASH_STYLE.SQUARE_DOT, "longdash": MSO_LINE_DASH_STYLE.LONG_DASH,
         "dashdot": MSO_LINE_DASH_STYLE.DASH_DOT}


def _rgb(c):
    return RGBColor.from_string(c.lstrip("#").upper())


def _none(c):
    return c is None or c == "none"


# --------------------------------------------------------------------------- Box
class Box:
    """Axis-aligned bounds of something drawn, with anchor helpers (all in pt)."""

    def __init__(self, x0, y0, w, h, kind="node", shape=None, text=None, round_=False):
        self.x0, self.y0, self.w, self.h = x0, y0, w, h
        self.kind, self.shape, self.text, self.round = kind, shape, text, round_
        self.solid = False  # 3D/composite: links may end anywhere inside it

    x1 = property(lambda s: s.x0 + s.w)
    y1 = property(lambda s: s.y0 + s.h)
    cx = property(lambda s: s.x0 + s.w / 2)
    cy = property(lambda s: s.y0 + s.h / 2)
    center = property(lambda s: (s.cx, s.cy))

    # f = fraction along the edge (0 = left/top end, 1 = right/bottom end); d = push outward
    def top(self, f=0.5, d=0):
        return (self.x0 + f * self.w, self.y0 - d)

    def bottom(self, f=0.5, d=0):
        return (self.x0 + f * self.w, self.y1 + d)

    def left(self, f=0.5, d=0):
        return (self.x0 - d, self.y0 + f * self.h)

    def right(self, f=0.5, d=0):
        return (self.x1 + d, self.y0 + f * self.h)

    def corner(self, c):
        return {"tl": (self.x0, self.y0), "tr": (self.x1, self.y0),
                "bl": (self.x0, self.y1), "br": (self.x1, self.y1)}[c]

    def at(self, deg):
        """Point on the inscribed ellipse/circle at angle deg (0 = right, 90 = up)."""
        a = math.radians(deg)
        return (self.cx + self.w / 2 * math.cos(a), self.cy - self.h / 2 * math.sin(a))

    def toward(self, p, d=0):
        """Point on this box's outline in the direction of point p (circle/ellipse for round
        nodes), pushed d pt outward. Use for several links fanning into one op node."""
        dx, dy = p[0] - self.cx, p[1] - self.cy
        if dx == 0 and dy == 0:
            return self.center
        if self.round:
            a = math.atan2(-dy, dx)
            return (self.cx + (self.w / 2 + d) * math.cos(a), self.cy - (self.h / 2 + d) * math.sin(a))
        t = min((self.w / 2 + d) / abs(dx) if dx else 9e9, (self.h / 2 + d) / abs(dy) if dy else 9e9)
        return (self.cx + dx * t, self.cy + dy * t)

    def __repr__(self):
        return f"Box({self.x0:.1f},{self.y0:.1f},{self.w:.1f}x{self.h:.1f},{self.kind})"


def bbox(boxes, pad=0):
    """Union of Boxes (+pad, number or (l,t,r,b)) -> (x0, y0, x1, y1)."""
    l, t, r, b = (pad,) * 4 if isinstance(pad, (int, float)) else pad
    return (min(x.x0 for x in boxes) - l, min(x.y0 for x in boxes) - t,
            max(x.x1 for x in boxes) + r, max(x.y1 for x in boxes) + b)


# --------------------------------------------------------------------------- text helpers
_TEX = {  # LaTeX commands understood inside $...$ (anything else is left as typed + warned)
    "alpha": "α", "beta": "β", "gamma": "γ", "delta": "δ", "epsilon": "ε", "varepsilon": "ε",
    "zeta": "ζ", "eta": "η", "theta": "θ", "lambda": "λ", "mu": "μ", "nu": "ν", "xi": "ξ",
    "pi": "π", "rho": "ρ", "sigma": "σ", "tau": "τ", "phi": "ϕ", "varphi": "φ", "chi": "χ",
    "psi": "ψ", "omega": "ω", "Gamma": "Γ", "Delta": "Δ", "Theta": "Θ", "Lambda": "Λ",
    "Pi": "Π", "Sigma": "Σ", "Phi": "Φ", "Psi": "Ψ", "Omega": "Ω",
    "times": "×", "cdot": "·", "cdots": "⋯", "ldots": "…", "dots": "…", "pm": "±",
    "top": "⊤", "intercal": "⊤", "sum": "Σ", "prod": "Π", "int": "∫", "partial": "∂",
    "nabla": "∇", "infty": "∞", "sqrt": "√", "in": "∈", "notin": "∉", "subset": "⊂",
    "to": "→", "rightarrow": "→", "leftarrow": "←", "Rightarrow": "⇒", "mapsto": "↦",
    "leftrightarrow": "↔", "leq": "≤", "le": "≤", "geq": "≥", "ge": "≥", "neq": "≠",
    "ne": "≠", "approx": "≈", "sim": "∼", "propto": "∝", "equiv": "≡", "oplus": "⊕",
    "otimes": "⊗", "odot": "⊙", "circ": "∘", "ast": "∗", "star": "⋆", "prime": "′",
    "langle": "⟨", "rangle": "⟩", "lVert": "‖", "rVert": "‖", "|": "‖", "ell": "ℓ",
    ",": "\u2009", ";": " ", ":": " ", "quad": "\u2003", "qquad": "\u2003\u2003", "!": "",
    "left": "", "right": "", "big": "", "Big": "", "{": "{", "}": "}", "%": "%", "_": "_",
}
_ACCENT = {"hat": "\u0302", "widehat": "\u0302", "tilde": "\u0303", "widetilde": "\u0303",
           "bar": "\u0304", "overline": "\u0305", "dot": "\u0307", "ddot": "\u0308",
           "vec": "\u20d7"}
_CAL = {"L": "ℒ", "N": "𝒩", "D": "𝒟", "O": "𝒪", "H": "ℋ", "F": "ℱ", "E": "ℰ", "R": "ℛ",
        "B": "ℬ", "M": "ℳ", "I": "ℐ", "P": "𝒫", "S": "𝒮", "T": "𝒯", "X": "𝒳", "Z": "𝒵"}
_BB = {"R": "ℝ", "N": "ℕ", "Z": "ℤ", "Q": "ℚ", "C": "ℂ", "E": "𝔼", "P": "ℙ"}
UP0, UP1 = "\x01", "\x02"   # upright span markers inside math (\text, \mathrm, \operatorname)


def _grp(s, i):
    """Brace group or single char starting at s[i] -> (content, next index)."""
    while i < len(s) and s[i] == " ":
        i += 1
    if i < len(s) and s[i] == "{":
        depth, j = 0, i
        while j < len(s):
            depth += {"{": 1, "}": -1}.get(s[j], 0)
            if depth == 0:
                return s[i + 1:j], j + 1
            j += 1
        return s[i + 1:], len(s)
    return (s[i], i + 1) if i < len(s) else ("", i)


def _tex(s, unknown=None):
    """Translate the LaTeX commands used in figures to Unicode, keeping _ ^ { } for _runs."""
    out, i = [], 0
    while i < len(s):
        if s[i] != "\\":
            out.append(s[i]); i += 1; continue
        j = i + 1
        if j < len(s) and not s[j].isalpha():
            name, j = s[j], j + 1
        else:
            while j < len(s) and s[j].isalpha():
                j += 1
            name = s[i + 1:j]
        if name in _ACCENT:
            g, j = _grp(s, j)
            g = _tex(g, unknown)
            # NFC: ŷ as one glyph where Unicode has it (combining marks render poorly in some fonts)
            out.append(unicodedata.normalize("NFC", g[:1] + _ACCENT[name]) + g[1:] if g else "")
        elif name in ("mathcal", "mathscr"):
            g, j = _grp(s, j); out.append("".join(_CAL.get(c, c) for c in g))
        elif name == "mathbb":
            g, j = _grp(s, j); out.append("".join(_BB.get(c, c) for c in g))
        elif name in ("text", "mathrm", "operatorname", "textrm", "mbox"):
            g, j = _grp(s, j); out.append(UP0 + _tex(g, unknown) + UP1)
        elif name in ("mathbf", "boldsymbol", "bm", "mathit", "textit"):
            g, j = _grp(s, j); out.append(_tex(g, unknown))
        elif name in ("frac", "dfrac", "tfrac"):
            a, j = _grp(s, j); b, j = _grp(s, j)
            a, b = _tex(a, unknown), _tex(b, unknown)
            wrap = lambda t: t if _atom(t) else f"({t})"
            out.append(f"{wrap(a)}/{wrap(b)}")
        elif name == "sqrt":
            g, j = _grp(s, j) if j < len(s) and s[j] == "{" else ("", j)
            g = _tex(g, unknown)
            out.append("√" + (g if _atom(g) else f"({g})"))
        elif name in _TEX:
            out.append(_TEX[name])
        else:
            if unknown is not None:
                unknown.add("\\" + name)
            out.append("\\" + name)
        i = j
    return "".join(out)


_UNKNOWN_TEX = set()


def _atom(t):
    """One symbol, possibly with sub/superscripts (d_k, x^2): needs no parentheses."""
    core = t.split("_")[0].split("^")[0].strip("{}")
    return len(core) <= 1


def _runs(s):
    """Tiny markup -> [(text, bold, italic, baseline)].
    **bold**   $math$ (letters italic, digits upright)   inside math: x_t, x_{t+1}, x^2, x^{(i)}"""
    out = []
    for i, seg in enumerate(s.split("$")):
        if i % 2 == 0:  # plain text, may contain **bold**
            for j, part in enumerate(seg.split("**")):
                if part:
                    out.append((part, j % 2 == 1, False, 0))
            continue
        seg, k, up = _tex(seg, _UNKNOWN_TEX).replace("-", "−"), 0, False  # true minus in math
        while k < len(seg):
            ch = seg[k]
            if ch in (UP0, UP1):
                up, k = ch == UP0, k + 1
                continue
            if ch in "_^" and k + 1 < len(seg):
                base = -25000 if ch == "_" else 30000
                if seg[k + 1] == "{":
                    end = seg.find("}", k + 2)
                    end = len(seg) if end < 0 else end
                    grp, k = seg[k + 2:end], end + 1
                else:
                    grp, k = seg[k + 1], k + 2
                gup = up
                for c in grp:
                    if c in (UP0, UP1):
                        gup = c == UP0
                        continue
                    out.append((c, False, _ital(c, out) and not gup, base))
                continue
            out.append((ch, False, _ital(ch, out) and not up, 0))
            k += 1
    merged = []
    for r in out:  # merge neighbours with the same style
        if merged and merged[-1][1:] == r[1:]:
            merged[-1] = (merged[-1][0] + r[0],) + r[1:]
        else:
            merged.append(r)
    return merged


def _ital(c, out):
    """Math letters are italic; combining marks (r̂, x̃) follow the letter they sit on."""
    if unicodedata.combining(c):
        return bool(out) and out[-1][2]
    return c.isalpha()


def _plain(s):
    return "".join(r[0] for r in _runs(s))


@lru_cache(maxsize=None)
def _font_file(family, bold, italic):
    style = ":bold" if bold else ""
    style += ":italic" if italic else ""
    try:
        f = subprocess.run(["fc-match", "-f", "%{file}", family + style],
                           capture_output=True, text=True, timeout=5).stdout.strip()
        return f or None
    except (OSError, subprocess.SubprocessError):
        return None


def measure(s, size, font="Times New Roman", bold=False):
    """Approximate rendered width (pt) of the longest line of s."""
    lines = [_runs(x) for x in str(s).split("\n")]
    k = lambda base: 0.65 if base else 1.0  # noqa: E731  sub/superscripts render smaller
    try:
        from PIL import ImageFont
        f = ImageFont.truetype(_font_file(font, bold, False), int(size * 10))
        return max(sum(f.getlength(r[0]) * k(r[3]) for r in ln) for ln in lines) / 10
    except Exception:  # shortcut: no PIL/font -> 0.5 em per char estimate
        return max(sum(len(r[0]) * k(r[3]) for r in ln) for ln in lines) * size * 0.5


def _segments(text):
    """str or [(str, {color,bold,italic,size}), ...] -> list of (str, opts)."""
    if isinstance(text, str):
        return [(text, {})]
    return [(t, o) if isinstance(t, str) and isinstance(o, dict) else (str(t), {}) for t, o in
            [(x if isinstance(x, tuple) else (x, {})) for x in text]]


def _seg_text(text):
    return "".join(t for t, _ in _segments(text))


# --------------------------------------------------------------------------- Diagram
class Diagram:
    def __init__(self, width, height, theme="pastel", **overrides):
        """width/height in pt: 504 = 7 in (two-column figure), 245 = 3.4 in (one column)."""
        """theme: built-in name (see THEME_INFO), a dict or a .json theme file (load_theme)."""
        if not (72 <= width <= 4032 and 72 <= height <= 4032):
            raise ValueError(f"canvas {width}x{height} pt: PowerPoint slides must be 72-4032 pt "
                             "(1-56 in) on each side; draw small figures on a 72 pt+ canvas")
        base = load_theme(theme)
        self.t = {**base, **overrides}
        self.t["roles"] = {**base["roles"], **overrides.get("roles", {})}
        self.t["colors"] = {**base["colors"], **overrides.get("colors", {})}
        self.W, self.H = width, height
        self.prs = Presentation()
        self.prs.slide_width, self.prs.slide_height = emu(width), emu(height)
        self.slide = self.prs.slides.add_slide(self.prs.slide_layouts[6])
        self._z = []        # (layer, xml element) of top-level shapes
        self.boxes = []     # registered Boxes, for check()
        self.paths = []     # polylines/curves as point lists, for check()
        self.behind = set() # id() of paths allowed to pass behind blocks (behind=True)

    # ---- colours -------------------------------------------------------------------
    def color(self, name):
        """'#RRGGBB' passes through; otherwise a theme colour name (colors dict), a role name
        (its fill) or a theme key such as 'line', 'arrow', 'text', 'token', 'frame_line'."""
        if name is None or name.startswith("#") or name == "none":
            return name
        if name in self.t["colors"]:
            return self.t["colors"][name]
        if name in self.t["roles"]:
            return self.t["roles"][name][0]
        if isinstance(self.t.get(name), str) and self.t[name].startswith("#"):
            return self.t[name]
        raise ValueError(f"unknown colour {name!r}. This theme has colours {sorted(self.t['colors'])}, "
                         f"roles {sorted(self.t['roles'])}, keys line/arrow/text/token/frame_line/zoom_line")

    def role(self, role):
        if role not in self.t["roles"]:
            raise ValueError(f"unknown role {role!r}; theme roles: {list(self.t['roles'])}")
        f, l, tx = self.t["roles"][role]
        return f, (self.t["line"] if l is None else l), (self.t["text"] if tx is None else tx)

    # ---- low level -----------------------------------------------------------------
    def _reg(self, shape, layer):
        self._z.append((layer, shape._element))
        return shape

    def _group(self, layer):
        return self._reg(self.slide.shapes.add_group_shape(), layer)

    @staticmethod
    def _strip_style(shape):
        st = shape._element.find(qn("p:style"))
        if st is not None:
            shape._element.remove(st)

    @staticmethod
    def _alpha(parent, a):
        clr = parent.find(qn("a:solidFill"))
        clr = clr.find(qn("a:srgbClr")) if clr is not None else None
        if clr is not None and a is not None and a < 1:
            etree.SubElement(clr, qn("a:alpha"), val=str(int(a * 100000)))

    def _paint(self, shape, fill=None, line=None, lw=None, dash=None, alpha=None,
               gradient=None, grad_angle=45, shadow=False):
        self._strip_style(shape)
        fill, line = self.color(fill), self.color(line)  # theme colour names allowed everywhere
        if gradient:
            shape.fill.gradient()
            shape.fill.gradient_angle = grad_angle
            stops = shape.fill.gradient_stops
            stops[0].color.rgb, stops[0].position = _rgb(self.color(gradient[0])), 0.0
            stops[1].color.rgb, stops[1].position = _rgb(self.color(gradient[1])), 1.0
        elif _none(fill):
            if hasattr(shape, "fill"):  # connectors have no fill
                shape.fill.background()
        else:
            shape.fill.solid()
            shape.fill.fore_color.rgb = _rgb(fill)
            self._alpha(shape._element.spPr, alpha)
        lw = self.t["lw"] if lw is None else lw
        if _none(line) or lw <= 0:
            shape.line.fill.background()
        else:
            shape.line.color.rgb = _rgb(line)
            shape.line.width = Pt(lw)
            if dash and dash != "solid":
                shape.line.dash_style = _DASH[dash]
            self._alpha(shape.line._get_or_add_ln(), alpha)
        if shadow:
            eff = etree.SubElement(shape._element.spPr, qn("a:effectLst"))
            sh = etree.SubElement(eff, qn("a:outerShdw"), blurRad=str(emu(1.2)), dist=str(emu(0.8)),
                                  dir="2700000", algn="tl", rotWithShape="0")
            c = etree.SubElement(sh, qn("a:srgbClr"), val="000000")
            etree.SubElement(c, qn("a:alpha"), val="28000")
        return shape

    def _heads(self, shape, head):
        name, w, ln_ = self.t["head"]
        ln = shape.line._get_or_add_ln()
        if head in ("start", "both"):
            etree.SubElement(ln, qn("a:headEnd"), type=name, w=w, len=ln_)
        if head in ("end", "both"):
            etree.SubElement(ln, qn("a:tailEnd"), type=name, w=w, len=ln_)

    def _fill_text(self, tf, text, size=None, color=None, bold=None, italic=False, font=None,
                   align="c", anchor="m", wrap=True, margin=1.0, vert=None, line_spacing=None):
        size = size or self.t["size"]
        color = self.color(color or self.t["text"])
        bold = self.t["bold"] if bold is None else bold
        font = font or self.t["font"]
        tf.word_wrap = wrap
        tf.auto_size = MSO_AUTO_SIZE.NONE
        tf.margin_left = tf.margin_right = Pt(margin)
        tf.margin_top = tf.margin_bottom = Pt(0)
        tf.vertical_anchor = {"t": MSO_ANCHOR.TOP, "m": MSO_ANCHOR.MIDDLE, "b": MSO_ANCHOR.BOTTOM}[anchor]
        if vert:
            tf._bodyPr.set("vert", vert)
        al = {"c": PP_ALIGN.CENTER, "l": PP_ALIGN.LEFT, "r": PP_ALIGN.RIGHT}[align]
        p = tf.paragraphs[0]
        p.alignment = al
        if line_spacing:
            p.line_spacing = line_spacing
        for seg, opt in _segments(text):
            for i, part in enumerate(seg.split("\n")):
                if i:
                    p = tf.add_paragraph()
                    p.alignment = al
                    if line_spacing:
                        p.line_spacing = line_spacing
                for t, b, it, base in _runs(part):
                    r = p.add_run()
                    r.text = t
                    f = r.font
                    f.size = Pt(opt.get("size", size))
                    f.name = opt.get("font", font)
                    f.bold = opt.get("bold", bold) or b
                    f.italic = opt.get("italic", italic) or it
                    f.color.rgb = _rgb(self.color(opt.get("color", color)))
                    if base:
                        r._r.get_or_add_rPr().set("baseline", str(base))

    def _path(self, tgt, cmds, closed=False, fill=None, line=None, lw=None, dash=None,
              alpha=None, head="none", shadow=False):
        """cmds: [('M',p), ('L',p), ('Q',c,p), ('C',c0,c1,p)] in pt -> custom-geometry shape."""
        pts = [p for c in cmds for p in c[1:]]
        x0, y0 = min(p[0] for p in pts), min(p[1] for p in pts)
        x1, y1 = max(p[0] for p in pts), max(p[1] for p in pts)
        x1, y1 = max(x1, x0 + 0.5), max(y1, y0 + 0.5)
        sh = tgt.add_shape(MSO_SHAPE.RECTANGLE, emu(x0), emu(y0), emu(x1 - x0), emu(y1 - y0))
        W, H = emu(x1 - x0), emu(y1 - y0)
        tag = {"M": "moveTo", "L": "lnTo", "Q": "quadBezTo", "C": "cubicBezTo"}
        body = "".join(
            f"<a:{tag[c[0]]}>" + "".join(f'<a:pt x="{emu(p[0] - x0)}" y="{emu(p[1] - y0)}"/>' for p in c[1:])
            + f"</a:{tag[c[0]]}>" for c in cmds)
        if closed:
            body += "<a:close/>"
        nofill = "" if closed else ' fill="none"'
        cust = etree.fromstring(
            f'<a:custGeom xmlns:a="{A_NS}"><a:avLst/><a:gdLst/><a:ahLst/><a:cxnLst/>'
            f'<a:rect l="0" t="0" r="r" b="b"/><a:pathLst><a:path w="{W}" h="{H}"'
            f'{nofill}>{body}</a:path></a:pathLst></a:custGeom>')
        spPr = sh._element.spPr
        prst = spPr.find(qn("a:prstGeom"))
        prst.addprevious(cust)
        spPr.remove(prst)
        self._paint(sh, fill if closed else None, line, lw, dash, alpha, shadow=shadow)
        if head != "none":
            self._heads(sh, head)
        return sh

    def _poly(self, tgt, pts, closed=True, **kw):
        return self._path(tgt, [("M", pts[0])] + [("L", p) for p in pts[1:]], closed=closed, **kw)

    def _line(self, tgt, p0, p1, color, lw, dash=None, head="none", alpha=None):
        c = tgt.add_connector(MSO_CONNECTOR.STRAIGHT, emu(p0[0]), emu(p0[1]), emu(p1[0]), emu(p1[1]))
        self._paint(c, None, color, lw, dash, alpha)
        if head != "none":
            self._heads(c, head)
        return c

    def _tb(self, tgt, x0, y0, w, h):
        return tgt.add_textbox(emu(x0), emu(y0), emu(w), emu(h))

    # ---- nodes ---------------------------------------------------------------------
    def block(self, cx, cy, w, h, text="", role="plain", fill=None, line=None, text_color=None,
              shape=None, lw=None, dash=None, radius=None, size=None, bold=None, italic=False,
              shadow=None, stack=0, stack_offset=(2.5, -2.5), alpha=None, faded=False,
              vert=None, gradient=None, align="c", layer=NODE):
        """Rounded/rect/ellipse/octagon/pill block centred at (cx, cy).
        stack=n draws n faded copies behind (multi-head / multi-layer look).
        vert='vert270' writes the text bottom-to-top (tall boxes); faded=True greys it out."""
        f0, l0, t0 = self.role(role)
        fill = f0 if fill is None else fill
        line = l0 if line is None else line
        text_color = t0 if text_color is None else text_color
        if faded:
            alpha = 0.45 if alpha is None else alpha
            text_color = self.t["colors"].get("faded", "#A6A6A6")
        shape = shape or self.t["shape"]
        shadow = self.t["shadow"] if shadow is None else shadow
        x0, y0 = cx - w / 2, cy - h / 2
        tgt = self.slide.shapes
        if stack:
            g = self._group(layer)
            tgt = g.shapes
            for k in range(stack, 0, -1):
                ghost = tgt.add_shape(_SHAPES[shape], emu(x0 + k * stack_offset[0]),
                                      emu(y0 + k * stack_offset[1]), emu(w), emu(h))
                self._shape_adj(ghost, shape, w, h, radius)
                self._paint(ghost, fill, line, lw, dash, alpha=0.45)
        sp = tgt.add_shape(_SHAPES[shape], emu(x0), emu(y0), emu(w), emu(h))
        if not stack:
            self._reg(sp, layer)
        self._shape_adj(sp, shape, w, h, radius)
        self._paint(sp, fill, line, lw, dash, alpha, gradient, shadow=shadow and not faded)
        if text:
            self._fill_text(sp.text_frame, text, size, text_color, bold, italic, align=align, vert=vert)
        b = Box(x0, y0, w, h, "node", sp, _seg_text(text) if text else None, round_=shape == "ellipse")
        b.size, b.bold = size or self.t["size"], self.t["bold"] if bold is None else bold
        b.vert = vert
        self.boxes.append(b)
        return b

    def _shape_adj(self, sp, shape, w, h, radius):
        ss = min(w, h)
        if shape == "round":
            r = self.t["radius"] if radius is None else radius
            sp.adjustments[0] = min(0.5, r / ss) if r else 0.0
        elif shape == "pill":
            sp.adjustments[0] = 0.5
        elif shape == "octagon":
            sp.adjustments[0] = min(0.5, (radius or ss * 0.3) / ss)
        elif shape == "snip":
            sp.adjustments[0] = min(0.5, (radius or ss * 0.25) / ss)

    def trapezoid(self, cx, cy, w, h, text="", narrow="top", taper=0.22, role="plain", fill=None,
                  line=None, text_color=None, lw=None, size=None, bold=None, rotation=0,
                  shadow=None, layer=NODE):
        """Trapezoid (encoder/decoder/projection). narrow = side that is short:
        'top' (widening downward), 'bottom', 'left' (ENC->), 'right'.
        taper = inset of each slanted side as a fraction of the long side.
        rotation tilts the whole thing (text included), e.g. a tilted CNN."""
        f0, l0, t0 = self.role(role)
        fill = f0 if fill is None else fill
        line = l0 if line is None else line
        text_color = t0 if text_color is None else text_color
        shadow = self.t["shadow"] if shadow is None else shadow
        g = self._group(layer)
        x0, y0 = cx - w / 2, cy - h / 2
        if narrow in ("top", "bottom"):
            pts = [(x0, y0 + h), (x0 + w * taper, y0), (x0 + w * (1 - taper), y0), (x0 + w, y0 + h)]
            if narrow == "bottom":
                pts = [(x, 2 * cy - y) for x, y in pts]
        else:
            pts = [(x0 + w, y0), (x0, y0 + h * taper), (x0, y0 + h * (1 - taper)), (x0 + w, y0 + h)]
            if narrow == "right":
                pts = [(2 * cx - x, y) for x, y in pts]
        self._poly(g.shapes, pts, fill=fill, line=line, lw=lw, shadow=shadow)
        if text:
            tb = self._tb(g.shapes, x0, y0, w, h)
            self._fill_text(tb.text_frame, text, size, text_color, bold, wrap=False)
        if rotation:
            g.rotation = rotation
        b = Box(x0, y0, w, h, "node", g, _seg_text(text) if text else None)
        b.size, b.bold = size or self.t["size"], self.t["bold"] if bold is None else bold
        b.vert = None
        self.boxes.append(b)
        return b

    def op(self, cx, cy, sym="+", r=None, shape="circle", fill="#FFFFFF", line=None, lw=None,
           color=None, size=None, italic=None, layer=NODE):
        """Operator node: '+' (add), 'x' (multiply) are drawn with strokes so they sit exactly
        centred; any other symbol ('c', 'σ', 'α', 'w', ...) is typeset. shape: circle|square."""
        r = r or self.t["op_r"]
        line = line or self.t["line"]
        if _none(line):
            line = self.t["arrow"]
        lw = lw or max(self.t["lw"], 0.6)
        g = self._group(layer)
        kind = MSO_SHAPE.OVAL if shape == "circle" else MSO_SHAPE.ROUNDED_RECTANGLE
        sp = g.shapes.add_shape(kind, emu(cx - r), emu(cy - r), emu(2 * r), emu(2 * r))
        if shape != "circle":
            sp.adjustments[0] = 0.2
        self._paint(sp, fill, line, lw)
        k = 0.58 * r
        stroke = color or self.t["text"]
        if sym == "+":
            self._line(g.shapes, (cx - k, cy), (cx + k, cy), stroke, lw)
            self._line(g.shapes, (cx, cy - k), (cx, cy + k), stroke, lw)
        elif sym in ("x", "×", "*"):
            k *= 0.75
            self._line(g.shapes, (cx - k, cy - k), (cx + k, cy + k), stroke, lw)
            self._line(g.shapes, (cx - k, cy + k), (cx + k, cy - k), stroke, lw)
        elif sym:
            tb = self._tb(g.shapes, cx - r * 1.5, cy - r, r * 3, r * 2)
            it = sym.isalpha() and len(sym) == 1 if italic is None else italic
            self._fill_text(tb.text_frame, sym, size or r * 1.45, stroke, False, it, wrap=False, margin=0)
        b = Box(cx - r, cy - r, 2 * r, 2 * r, "op", g, round_=shape == "circle")
        self.boxes.append(b)
        return b

    def text(self, x, y, s, size=None, color=None, bold=False, italic=False, align="c",
             valign="m", rotation=0, font=None, w=None, line_spacing=None, layer=TEXT):
        """Free text. (x, y) is the anchor: align l/c/r = x is left/centre/right edge,
        valign t/m/b = y is top/middle/bottom. s may use markup or be [(str, {opts}), ...]."""
        size = size or self.t["size"]
        lines = _seg_text(s).split("\n")
        tw = w or (measure(_seg_text(s), size, font or self.t["font"], bold) + 3)
        th = len(lines) * size * 1.22 + 1
        x0 = {"l": x, "c": x - tw / 2, "r": x - tw}[align]
        y0 = {"t": y, "m": y - th / 2, "b": y - th}[valign]
        tb = self._reg(self._tb(self.slide.shapes, x0, y0, tw, th), layer)
        self._fill_text(tb.text_frame, s, size, color, bold, italic, font, align=align,
                        anchor=valign, wrap=False, margin=0.5, line_spacing=line_spacing)
        if rotation:
            tb.rotation = rotation
        b = Box(x0, y0, tw, th, "text", tb, _seg_text(s))
        if rotation % 180 == 90:  # PowerPoint rotates about the centre: swap the footprint
            b = Box(b.cx - th / 2, b.cy - tw / 2, th, tw, "text", tb, _seg_text(s))
        self.boxes.append(b)
        return b

    def label(self, p, s, side="right", gap=2, **kw):
        """Text placed next to point p (e.g. q, k beside an arrow, 'x3' beside a block)."""
        x, y = p
        if side == "right":
            return self.text(x + gap, y, s, align="l", **kw)
        if side == "left":
            return self.text(x - gap, y, s, align="r", **kw)
        if side == "above":
            return self.text(x, y - gap, s, valign="b", **kw)
        return self.text(x, y + gap, s, valign="t", **kw)

    # ---- links ---------------------------------------------------------------------
    @staticmethod
    def _route(p0, p1, route, via, mid):
        pts = [tuple(p0)]
        if via:
            pts += [tuple(v) for v in via]
        elif route == "hv":
            pts.append((p1[0], p0[1]))
        elif route == "vh":
            pts.append((p0[0], p1[1]))
        elif route == "hvh":
            m = (p0[0] + p1[0]) / 2 if mid is None else mid
            pts += [(m, p0[1]), (m, p1[1])]
        elif route == "vhv":
            m = (p0[1] + p1[1]) / 2 if mid is None else mid
            pts += [(p0[0], m), (p1[0], m)]
        elif route != "straight":
            raise ValueError("route must be straight|hv|vh|hvh|vhv (or give via=[...])")
        pts.append(tuple(p1))
        clean = []
        for p in pts:  # drop duplicates and collinear middle points
            if clean and abs(p[0] - clean[-1][0]) < 1e-6 and abs(p[1] - clean[-1][1]) < 1e-6:
                continue
            if len(clean) >= 2:
                a, b = clean[-2], clean[-1]
                if abs((b[0] - a[0]) * (p[1] - b[1]) - (b[1] - a[1]) * (p[0] - b[0])) < 1e-6:
                    clean[-1] = p
                    continue
            clean.append(p)
        return clean

    def arrow(self, p0, p1, route="straight", via=None, mid=None, color=None, lw=None,
              head="end", dash=None, corner=None, alpha=None, stub=False, behind=False, layer=LINK):
        """Arrow p0 -> p1. route: straight | hv | vh | hvh | vhv (orthogonal, rounded corners),
        or via=[(x,y),...] for an explicit orthogonal path. mid = x (hvh) or y (vhv) of the jog.
        head: end | start | both | none. stub=True: an end is deliberately free (figure input or
        output), so check() does not report it. behind=True: the link deliberately passes behind
        a block (e.g. under a wide shared block, Fig.3), so check() allows the crossing."""
        color = self.color(color) or self.t["arrow"]
        lw = lw or self.t["arrow_lw"]
        corner = self.t["corner"] if corner is None else corner
        pts = self._route(p0, p1, route, via, mid)
        self.paths.append((pts, not stub))
        if behind:
            self.behind.add(id(pts))
        if len(pts) == 2:
            return self._reg(self._line(self.slide.shapes, pts[0], pts[1], color, lw, dash, head, alpha),
                             layer)
        cmds = [("M", pts[0])]
        for i in range(1, len(pts) - 1):
            a, b, c = pts[i - 1], pts[i], pts[i + 1]
            lab, lbc = math.dist(a, b), math.dist(b, c)
            r = min(corner, lab / 2, lbc / 2)
            if r <= 0.05:
                cmds.append(("L", b))
                continue
            pin = (b[0] + (a[0] - b[0]) * r / lab, b[1] + (a[1] - b[1]) * r / lab)
            pout = (b[0] + (c[0] - b[0]) * r / lbc, b[1] + (c[1] - b[1]) * r / lbc)
            cmds += [("L", pin), ("Q", b, pout)]
        cmds.append(("L", pts[-1]))
        return self._reg(self._path(self.slide.shapes, cmds, False, None, color, lw, dash, alpha, head),
                         layer)

    def line(self, p0, p1, **kw):
        kw.setdefault("head", "none")
        return self.arrow(p0, p1, **kw)

    def curve(self, p0, p1, start="h", end="h", k=0.5, ctrl=None, color=None, lw=None,
              head="end", dash=None, alpha=None, stub=False, behind=False, layer=LINK):
        """Smooth cubic link. start/end = 'h' or 'v': direction the curve leaves p0 / enters p1.
        k = how far control points reach (0..1). ctrl=(c0, c1) overrides."""
        color = self.color(color) or self.t["arrow"]
        lw = lw or self.t["arrow_lw"]
        if ctrl:
            c0, c1 = ctrl
        else:
            dx, dy = p1[0] - p0[0], p1[1] - p0[1]
            c0 = (p0[0] + k * dx, p0[1]) if start == "h" else (p0[0], p0[1] + k * dy)
            c1 = (p1[0] - k * dx, p1[1]) if end == "h" else (p1[0], p1[1] - k * dy)
        bez = lambda t: tuple((1 - t) ** 3 * a + 3 * (1 - t) ** 2 * t * b + 3 * (1 - t) * t * t * c + t ** 3 * e
                              for a, b, c, e in zip(p0, c0, c1, p1))
        self.paths.append(([tuple(p0)] + [bez(i / 12) for i in range(1, 12)] + [tuple(p1)], not stub))
        if behind:
            self.behind.add(id(self.paths[-1][0]))
        return self._reg(self._path(self.slide.shapes, [("M", p0), ("C", c0, c1, p1)], False, None,
                                    color, lw, dash, alpha, head), layer)

    def series(self, x0, cy, w, h, seed=0, n=24, color=None, lw=None, layer=LINK):
        """Small wiggly time-series glyph (forecasting / signal inputs), left end at x0, centred
        on cy, amplitude h/2. Different seeds give different but repeatable curves.
        Returns a Box (link to .left()/.right())."""
        rnd = __import__("random").Random(seed)
        f1, f2, ph = rnd.uniform(1.5, 3), rnd.uniform(4, 7), rnd.uniform(0, 6.3)
        ys = [math.sin(f1 * 6.28 * i / n + ph) * 0.6 + math.sin(f2 * 6.28 * i / n) * 0.3 +
              rnd.uniform(-0.15, 0.15) for i in range(n + 1)]
        ys = [y - ys[0] - (ys[-1] - ys[0]) * i / n for i, y in enumerate(ys)]  # ends on the centre line
        k = max(abs(y) for y in ys) or 1
        pts = [(x0 + w * i / n, cy - h / 2 * y / k) for i, y in enumerate(ys)]
        color = self.color(color) or self.t["arrow"]
        self._reg(self._path(self.slide.shapes, [("M", pts[0])] + [("L", q) for q in pts[1:]], False,
                             None, color, lw or self.t["arrow_lw"]), layer)
        b = Box(x0, cy - h / 2, w, h, "node")
        b.solid = True  # links may start anywhere on it
        self.boxes.append(b)
        return b

    def dot(self, p, r=1.3, color=None, layer=NODE):
        """Junction dot where a line splits."""
        color = self.color(color) or self.t["arrow"]
        sp = self.slide.shapes.add_shape(MSO_SHAPE.OVAL, emu(p[0] - r), emu(p[1] - r), emu(2 * r), emu(2 * r))
        self._paint(sp, color, "none")
        return self._reg(sp, layer)

    # ---- containers ----------------------------------------------------------------
    def frame(self, items=None, rect=None, pad=6, line=None, lw=None, dash=None, radius=None,
              fill=None, alpha=None, label=None, label_pos="bottom", label_size=None,
              label_color=None, label_bold=False, layer=FRAME):
        """Container around Boxes (items + pad) or an explicit rect=(x0,y0,x1,y1).
        label_pos: bottom | top | top-left (inside) | left (outside, e.g. '3x')."""
        x0, y0, x1, y1 = rect if rect else bbox(items, pad)
        line = self.color(line) or self.t["frame_line"]
        lw = self.t["frame_lw"] if lw is None else lw
        dash = self.t["frame_dash"] if dash is None else dash
        radius = self.t["frame_radius"] if radius is None else radius
        w, h = x1 - x0, y1 - y0
        kind = MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE
        sp = self._reg(self.slide.shapes.add_shape(kind, emu(x0), emu(y0), emu(w), emu(h)), layer)
        if radius:
            sp.adjustments[0] = min(0.5, radius / min(w, h))
        self._paint(sp, fill, line, lw, dash, alpha)
        b = Box(x0, y0, w, h, "frame", sp)
        if label:
            ls = label_size or self.t["size"] + 1
            kw = dict(size=ls, color=label_color, bold=label_bold)
            if label_pos == "bottom":
                self.text(b.cx, y1 + 2, label, valign="t", **kw)
            elif label_pos == "top":
                self.text(b.cx, y0 - 2, label, valign="b", **kw)
            elif label_pos == "top-left":
                self.text(x0 + 4, y0 + 3, label, align="l", valign="t", **kw)
            elif label_pos == "bottom-inside":
                self.text(b.cx, y1 - 3, label, valign="b", **kw)
            elif label_pos == "left":
                self.text(x0 - 4, b.cy, label, align="r", **kw)
        self.boxes.append(b)
        return b

    def zoom(self, src, dst, pairs=None, color=None, lw=0.5, dash="dot"):
        """Dotted 'zoom-in' lines from a small Box to the frame that details it."""
        if pairs is None:
            if dst.x0 >= src.x1:
                pairs = (("tr", "tl"), ("br", "bl"))
            elif dst.x1 <= src.x0:
                pairs = (("tl", "tr"), ("bl", "br"))
            elif dst.y0 >= src.y1:
                pairs = (("bl", "tl"), ("br", "tr"))
            else:
                pairs = (("tl", "bl"), ("tr", "br"))
        color = self.color(color) or self.t["zoom_line"]
        for a, b in pairs:
            self._reg(self._line(self.slide.shapes, src.corner(a), dst.corner(b), color, lw, dash), FRAME)

    def legend(self, x, y, items, cols=1, sw=(10, 7), row_h=None, col_gap=10, size=None,
               frame=False, frame_fill=None, frame_line=None, pad=5):
        """Legend from (x, y) = top-left. items: [(label, spec)], spec one of
        {'role': r} / {'fill':..,'line':..,'shape':..} swatch, {'op': 'c'} symbol,
        {'link': color, 'dash': ..} line sample."""
        size = size or self.t["size"] - 0.5
        row_h = row_h or max(sw[1], size) + 4
        rows = math.ceil(len(items) / cols)
        lab_w = max(measure(l, size, self.t["font"]) for l, _ in items) + 3
        col_w = sw[0] + 4 + lab_w + col_gap
        if frame:
            fb = self.frame(rect=(x, y, x + cols * col_w - col_gap + 2 * pad, y + rows * row_h + 2 * pad - 4),
                            fill=frame_fill, line=frame_line or self.t["line"], lw=0.6,
                            dash="solid" if frame_fill else "dash")  # Fig.4: thin dashed box
            x, y = x + pad, y + pad
        for i, (lab, spec) in enumerate(items):
            c, r = divmod(i, rows)
            sx, sy = x + c * col_w + sw[0] / 2, y + r * row_h + row_h / 2 - 2
            if "op" in spec:
                self.op(sx, sy, spec["op"], r=sw[1] / 2 + 0.5)
            elif "link" in spec:
                self.line((sx - sw[0] / 2, sy), (sx + sw[0] / 2, sy), color=spec["link"],
                          dash=spec.get("dash"), lw=spec.get("lw"))
            else:
                self.block(sx, sy, sw[0], sw[1], role=spec.get("role", "plain"), fill=spec.get("fill"),
                           line=spec.get("line"), shape=spec.get("shape"), shadow=False)
            self.text(sx + sw[0] / 2 + 4, sy, lab, size=size, align="l")
        return fb if frame else Box(x, y, cols * col_w, rows * row_h, "legend")

    # ---- 3D and repeated elements --------------------------------------------------
    def cuboid(self, cx, cy, w, h, depth, angle=45, top=None, front=None, side=None, line=None,
               lw=None, text=None, text_color=None, size=None, layer=NODE):
        """Oblique 3D block. (cx, cy, w, h) = FRONT face; depth = receding edge length drawn at
        `angle` deg (45 up-right; 135 up-left). Colours default to the theme 'cube' tuple
        (top, front, side, line). Returns Box of the whole solid with .front, .top_center and
        .side_center (attach links there, not to the hidden front edge)."""
        t0, f0, s0, l0 = self.t["cube"]
        top, front, side, line = top or t0, front or f0, side or s0, line or l0
        a = math.radians(angle)
        ox, oy = depth * math.cos(a), -depth * math.sin(a)
        x0, y0, x1, y1 = cx - w / 2, cy - h / 2, cx + w / 2, cy + h / 2
        g = self._group(layer)
        ex = x1 if ox >= 0 else x0
        self._poly(g.shapes, [(ex, y0), (ex + ox, y0 + oy), (ex + ox, y1 + oy), (ex, y1)],
                   fill=side, line=line, lw=lw)
        self._poly(g.shapes, [(x0, y0), (x1, y0), (x1 + ox, y0 + oy), (x0 + ox, y0 + oy)],
                   fill=top, line=line, lw=lw)
        fr = g.shapes.add_shape(MSO_SHAPE.RECTANGLE, emu(x0), emu(y0), emu(w), emu(h))
        self._paint(fr, front, line, lw)
        if text:
            self._fill_text(fr.text_frame, text, size, text_color, wrap=False)
        bx0, bx1 = min(x0, x0 + ox), max(x1, x1 + ox)
        b = Box(bx0, y0 + min(0, oy), bx1 - bx0, h + abs(oy), "node", g)
        b.front = Box(x0, y0, w, h, "node")
        b.top_center = (cx + ox / 2, y0 + oy / 2)
        b.side_center = (ex + ox / 2, cy + oy / 2)  # where links should leave/enter a 3D block
        b.offset = (ox, oy)
        b.solid = True
        self.boxes.append(b)
        return b

    def plate(self, cx, cy, h, thick=5, depth=None, label=None, label_size=None, **kw):
        """Feature-map plate (Fig.4 head zoom): a thin slab seen edge-on — narrow white front
        `thick` wide, grey receding face of length depth (default 0.3*h). Scale h with spatial
        size and thick with channels so a backbone reads as tensors, not boxes. Optional label
        sits under the plate. Returns the cuboid Box (link to .side_center / .front edges)."""
        kw.setdefault("top", "#FFFFFF"); kw.setdefault("front", "#FFFFFF")
        kw.setdefault("side", self.t["cube"][0])
        b = self.cuboid(cx, cy, thick, h, depth or 0.3 * h, 45, **kw)
        if label:
            self.text(cx + b.offset[0] / 2, b.y1 + 2, label, valign="t",
                      size=label_size or self.t["size"] - 1)
        return b

    def pyramid(self, cx, cy, widths, h=5, depth=None, angle=30, **kw):
        """Multi-scale feature stack (Fig.4): slabs of decreasing width, each resting on the
        previous one's top face. (cx, cy) = centre of the bottom slab's FRONT face."""
        depth = depth or widths[0] * 0.45
        slabs, tc = [], None
        a = math.radians(angle)
        for w in widths:
            d = depth * w / widths[0]
            ox, oy = d * math.cos(a), -d * math.sin(a)
            if tc is None:
                fcx, fcy = cx, cy
            else:  # put this slab's bottom-face centre on the previous top-face centre
                fcx, fcy = tc[0] - ox / 2, tc[1] - h / 2 - oy / 2
            s = self.cuboid(fcx, fcy, w, h, d, angle, **kw)
            self.boxes.remove(s)
            slabs.append(s)
            tc = s.top_center
        x0, y0, x1, y1 = bbox(slabs)
        b = Box(x0, y0, x1 - x0, y1 - y0, "node")
        b.slabs = slabs
        b.solid = True
        self.boxes.append(b)
        return b

    def sheets(self, cx, cy, w, h, n=3, offset=(-5, -5), fill=None, gradient=None, grad_angle=315,
               line=None, lw=None, layer=NODE):
        """Stacked sheets (channels, positional encodings, feature maps). The FRONT sheet is
        centred at (cx, cy); the others step back by `offset`. gradient=('#dark', '#light')."""
        line = line or self.t["line"]
        if _none(line):
            line = "#404040"
        g = self._group(layer)
        for k in range(n - 1, -1, -1):
            sp = g.shapes.add_shape(MSO_SHAPE.RECTANGLE, emu(cx - w / 2 + k * offset[0]),
                                    emu(cy - h / 2 + k * offset[1]), emu(w), emu(h))
            self._paint(sp, fill or "#FFFFFF", line, lw, gradient=gradient, grad_angle=grad_angle)
        xs = [cx - w / 2, cx - w / 2 + (n - 1) * offset[0]]
        ys = [cy - h / 2, cy - h / 2 + (n - 1) * offset[1]]
        b = Box(min(xs), min(ys), w + abs(offset[0]) * (n - 1), h + abs(offset[1]) * (n - 1), "node", g)
        b.front = Box(cx - w / 2, cy - h / 2, w, h)
        self.boxes.append(b)
        return b

    def tokens(self, cx, cy, n, size=7, gap=3, orient="h", colors=None, line=None, lw=None,
               radius=0, frame=False, frame_pad=3, frame_radius=4, ellipsis=None, labels=None,
               label_size=None, layer=NODE):
        """Row/column of token squares centred at (cx, cy). colors: one colour/role name or a list
        (cycled over the real cells — the ellipsis slot takes none); labels: list of texts, one per
        real cell (markup ok, e.g. ["$\\hat{R}$", "$s$", "$a$"]), None/"" for empty.
        ellipsis=i puts '...' in slot i. Returns Box (the frame if frame=True) with .cells."""
        colors = colors or self.t["token"]
        if isinstance(colors, str):  # a name may itself hold a list (classic "queries")
            colors = self.color(colors)
        colors = [self.color(c) for c in ([colors] if isinstance(colors, str) else list(colors))]
        line = line or self.t["line"]
        if _none(line):
            line = "#404040"
        span = n * size + (n - 1) * gap
        g = self._group(layer)
        cells, ci = [], 0
        for i in range(n):
            off = -span / 2 + i * (size + gap) + size / 2
            x, y = (cx + off, cy) if orient == "h" else (cx, cy + off)
            if i == ellipsis:
                for j in (-1, 0, 1):
                    p = (x + j * size / 3.2, y) if orient == "h" else (x, y + j * size / 3.2)
                    d = g.shapes.add_shape(MSO_SHAPE.OVAL, emu(p[0] - 0.7), emu(p[1] - 0.7), emu(1.4), emu(1.4))
                    self._paint(d, "#000000", "none")
                continue
            sp = g.shapes.add_shape(MSO_SHAPE.ROUNDED_RECTANGLE if radius else MSO_SHAPE.RECTANGLE,
                                    emu(x - size / 2), emu(y - size / 2), emu(size), emu(size))
            if radius:
                sp.adjustments[0] = min(0.5, radius / size)
            self._paint(sp, colors[ci % len(colors)], line, lw)
            if labels and ci < len(labels) and labels[ci]:
                self._fill_text(sp.text_frame, labels[ci], label_size or size * 0.62, None, False,
                                wrap=False, margin=0)
            ci += 1
            cells.append(Box(x - size / 2, y - size / 2, size, size))
        if orient == "h":
            b = Box(cx - span / 2, cy - size / 2, span, size, "node", g)
        else:
            b = Box(cx - size / 2, cy - span / 2, size, span, "node", g)
        if frame:
            b = self.frame(items=[b], pad=frame_pad, radius=frame_radius, dash="solid", layer=NODE)
            self.boxes.remove(b)
            b.kind = "node"
        b.cells = cells
        self.boxes.append(b)
        return b

    def matrix(self, cx, cy, values, cell=7, fills=None, colors=None, line=None, lw=0.4, size=None,
               bold=False, layer=NODE):
        """Grid of cells (attention mask, image patches, tensor). values: 2-D list (None = empty).
        fills/colors: one colour, a dict value->colour, or a 2-D list."""
        rows, cols = len(values), len(values[0])
        line = line or "#404040"
        x0, y0 = cx - cols * cell / 2, cy - rows * cell / 2
        g = self._group(layer)

        def pick(spec, v, r, c, default):
            if spec is None:
                return default
            if isinstance(spec, str):
                return spec
            if isinstance(spec, dict):
                return spec.get(v, default)
            return spec[r][c]

        for r in range(rows):
            for c in range(cols):
                v = values[r][c]
                sp = g.shapes.add_shape(MSO_SHAPE.RECTANGLE, emu(x0 + c * cell), emu(y0 + r * cell),
                                        emu(cell), emu(cell))
                self._paint(sp, pick(fills, v, r, c, "#FFFFFF"), line, lw)
                if v is not None and v != "":
                    self._fill_text(sp.text_frame, str(v), size or cell * 0.75,
                                    pick(colors, v, r, c, self.t["text"]), bold, wrap=False, margin=0)
        b = Box(x0, y0, cols * cell, rows * cell, "node", g)
        self.boxes.append(b)
        return b

    def image(self, cx, cy, w, h, path=None, line=None, lw=None, text="image", layer=NODE):
        """Picture (stretched to w x h - give a matching aspect) or a grey placeholder showing
        `text` (e.g. "mask", "depth map")."""
        x0, y0 = cx - w / 2, cy - h / 2
        if path:
            sp = self.slide.shapes.add_picture(path, emu(x0), emu(y0), emu(w), emu(h))
            if line:
                sp.line.color.rgb = _rgb(line)
                sp.line.width = Pt(lw or self.t["lw"])
        else:
            sp = self.slide.shapes.add_shape(MSO_SHAPE.RECTANGLE, emu(x0), emu(y0), emu(w), emu(h))
            self._paint(sp, "#E7E6E6", line or "#7F7F7F", lw)
            self._fill_text(sp.text_frame, text, min(w, h) / 5, "#7F7F7F", False, True, wrap=False)
        self._reg(sp, layer)
        b = Box(x0, y0, w, h, "node", sp)
        self.boxes.append(b)
        return b

    def block_arrow(self, cx, cy, w, h, direction="right", fill=None, line=None, lw=None, layer=NODE):
        """Fat hollow/filled arrow (e.g. 'mask is fed into' in Fig.5)."""
        kind = {"right": MSO_SHAPE.RIGHT_ARROW, "left": MSO_SHAPE.LEFT_ARROW,
                "up": MSO_SHAPE.UP_ARROW, "down": MSO_SHAPE.DOWN_ARROW}[direction]
        sp = self._reg(self.slide.shapes.add_shape(kind, emu(cx - w / 2), emu(cy - h / 2), emu(w), emu(h)), layer)
        self._paint(sp, fill or self.t["colors"].get("arrow_fill", "#BFBFBF"),
                    line or self.t["colors"].get("arrow_line", "#7F7F7F"), lw)
        return Box(cx - w / 2, cy - h / 2, w, h, "node", sp)

    def brace(self, x, y0, y1, side="left", w=4, color=None, lw=None, layer=NODE):
        """Curly brace spanning y0..y1 with its tip at x (side='left' opens to the right)."""
        kind = MSO_SHAPE.LEFT_BRACE if side == "left" else MSO_SHAPE.RIGHT_BRACE
        x0 = x if side == "left" else x - w
        sp = self._reg(self.slide.shapes.add_shape(kind, emu(x0), emu(y0), emu(w), emu(y1 - y0)), layer)
        self._paint(sp, None, self.color(color) or self.t["arrow"], lw or self.t["arrow_lw"])
        return Box(x0, y0, w, y1 - y0, "deco", sp)

    def bars(self, x0, y1, values, bar_w=1.8, gap=0.8, h=9, fill=None, line=None, layer=NODE):
        """Tiny bar-chart icon (router scores, histograms). (x0, y1) = bottom-left."""
        g = self._group(layer)
        for i, v in enumerate(values):
            sp = g.shapes.add_shape(MSO_SHAPE.RECTANGLE, emu(x0 + i * (bar_w + gap)), emu(y1 - v * h),
                                    emu(bar_w), emu(v * h))
            self._paint(sp, fill or "#F9DA78", line or "#383B41", 0.4)
        return Box(x0, y1 - h, len(values) * (bar_w + gap) - gap, h, "deco", g)

    def chain(self, items, start, step=None, axis="y", arrows=True, w=None, h=None, gap=None,
              **common):
        """Blocks along axis ('y' or 'x') from start=(cx, cy) of the first block, joined by arrows.
        step = centre-to-centre pitch (negative = up/left); or gap = constant edge-to-edge space,
        for blocks of different sizes (sign of gap gives the direction).
        items: str or dict(text=, role=, w=, h=, ...)."""
        boxes, pos, prev = [], start[0] if axis == "x" else start[1], None
        for i, it in enumerate(items):
            it = {"text": it} if isinstance(it, str) else dict(it)
            kw = {**common, **it}
            bw, bh = kw.pop("w", w), kw.pop("h", h)
            ext = bw if axis == "x" else bh
            if gap is not None and prev is not None:
                pos += (prev / 2 + abs(gap) + ext / 2) * (1 if gap >= 0 else -1)
            elif i:
                pos += step
            prev = ext
            cx, cy = (pos, start[1]) if axis == "x" else (start[0], pos)
            boxes.append(self.block(cx, cy, bw, bh, **kw))
        step = step if step is not None else (gap or 1)
        if arrows:
            for a, b in zip(boxes, boxes[1:]):
                if axis == "y":
                    self.arrow(a.top() if step < 0 else a.bottom(), b.bottom() if step < 0 else b.top())
                else:
                    self.arrow(a.right() if step > 0 else a.left(), b.left() if step > 0 else b.right())
        return boxes

    # ---- checking & output ---------------------------------------------------------
    def check(self, tol=0.6):
        """Layout lint: text overflowing its block, overlapping nodes, items off the canvas,
        and arrow ends that touch nothing (the usual causes of a figure looking 'off')."""
        warn = []
        nodes = [b for b in self.boxes if b.kind in ("node", "op")]
        for b in nodes:
            if b.text and b.kind == "node":
                # padding per side: 3 pt (less for tiny token squares); tighter text looks
                # cramped and may wrap when PowerPoint uses a slightly wider font
                span = b.h if getattr(b, "vert", None) else b.w
                pad = min(3, 0.12 * span)
                tw = measure(b.text, b.size, self.t["font"], b.bold)
                if tw > span - 2 * pad:
                    warn.append(f"text too tight: {b.text!r} needs ~{tw:.0f}pt + {2 * pad:.0f}pt "
                                f"padding, block is {span:.0f}pt")
        for b in self.boxes:
            if b.x0 < -0.5 or b.y0 < -0.5 or b.x1 > self.W + 0.5 or b.y1 > self.H + 0.5:
                warn.append(f"off canvas: {b!r} {b.text or ''}")
        solid = nodes + [b for b in self.boxes if b.kind == "text"]
        for i, a in enumerate(solid):
            for b in solid[i + 1:]:
                ix = min(a.x1, b.x1) - max(a.x0, b.x0)
                iy = min(a.y1, b.y1) - max(a.y0, b.y0)
                shrink = 1.5 if "text" in (a.kind, b.kind) else 0.3
                if ix > shrink and iy > shrink:
                    inside = (a.x0 <= b.x0 and a.y0 <= b.y0 and a.x1 >= b.x1 and a.y1 >= b.y1) or \
                             (b.x0 <= a.x0 and b.y0 <= a.y0 and b.x1 >= a.x1 and b.y1 >= a.y1)
                    if not inside:
                        warn.append(f"overlap: {a!r} {a.text or ''} <-> {b!r} {b.text or ''}")

        def d_box(p, b):
            x, y = p
            if b.round:
                rx, ry = b.w / 2, b.h / 2
                return abs(math.hypot((x - b.cx) / rx, (y - b.cy) / ry) - 1) * min(rx, ry)
            dx, dy = max(b.x0 - x, 0, x - b.x1), max(b.y0 - y, 0, y - b.y1)
            if dx == 0 and dy == 0:
                return 0 if b.solid else min(x - b.x0, b.x1 - x, y - b.y0, b.y1 - y)
            return math.hypot(dx, dy)

        def d_seg(p, a, b):
            (x, y), (x0, y0), (x1, y1) = p, a, b
            L = (x1 - x0) ** 2 + (y1 - y0) ** 2
            t = 0 if L == 0 else max(0, min(1, ((x - x0) * (x1 - x0) + (y - y0) * (y1 - y0)) / L))
            return math.hypot(x - x0 - t * (x1 - x0), y - y0 - t * (y1 - y0))

        targets = [b for b in self.boxes if b.kind in ("node", "op", "frame")]
        for i, (pts, checked) in enumerate(self.paths):
            if not checked:
                continue
            for p in (pts[0], pts[-1]):
                best = min([d_box(p, b) for b in targets] + [9e9])
                for j, (q, _) in enumerate(self.paths):
                    if j != i:
                        best = min([best] + [d_seg(p, a, b) for a, b in zip(q, q[1:])])
                texts = [b for b in self.boxes if b.kind == "text"]
                if best > tol and min([d_box(p, b) for b in texts] + [9e9]) > 3:
                    warn.append(f"loose arrow end at ({p[0]:.1f},{p[1]:.1f}): {best:.1f}pt from any edge")

        def crosses(a, b, r, m=1.0):
            """Does segment a-b pass through rect r shrunk by m (Liang-Barsky clip)?"""
            x0, y0, x1, y1 = r.x0 + m, r.y0 + m, r.x1 - m, r.y1 - m
            if x0 >= x1 or y0 >= y1:
                return False
            t0, t1, dx, dy = 0.0, 1.0, b[0] - a[0], b[1] - a[1]
            for pp, q in ((-dx, a[0] - x0), (dx, x1 - a[0]), (-dy, a[1] - y0), (dy, y1 - a[1])):
                if pp == 0:
                    if q < 0:
                        return False
                elif pp < 0:
                    t0 = max(t0, q / pp)
                else:
                    t1 = min(t1, q / pp)
                if t0 > t1:
                    return False
            return t1 - t0 > 1e-6

        # links running through a label or a block they don't connect to
        frames = [b for b in self.boxes if b.kind == "frame"]
        obstacles = [b for b in self.boxes if b.kind in ("node", "op", "text") and not b.solid]
        for pts, _ in self.paths:  # stub links too: a free end may still cross a label
            ends = [b for b in obstacles if min(d_box(pts[0], b), d_box(pts[-1], b)) <= 1.5
                    or (b.x0 <= pts[0][0] <= b.x1 and b.y0 <= pts[0][1] <= b.y1)
                    or (b.x0 <= pts[-1][0] <= b.x1 and b.y0 <= pts[-1][1] <= b.y1)]
            for b in obstacles:
                if id(pts) in self.behind and b.kind != "text":
                    continue
                if b in ends or not any(crosses(p, q, b) for p, q in zip(pts, pts[1:])):
                    continue
                what = f"label {b.text!r}" if b.kind == "text" else f"{b!r} {b.text or ''}"
                warn.append(f"link from ({pts[0][0]:.0f},{pts[0][1]:.0f}) to ({pts[-1][0]:.0f},"
                            f"{pts[-1][1]:.0f}) runs through {what}")
            # a link sliding along a frame edge reads as part of the frame
            for p, q in zip(pts, pts[1:]):
                for f in frames:
                    for horiz, c, lo, hi in ((True, f.y0, f.x0, f.x1), (True, f.y1, f.x0, f.x1),
                                             (False, f.x0, f.y0, f.y1), (False, f.x1, f.y0, f.y1)):
                        u, v = (0, 1) if horiz else (1, 0)  # u: along the edge, v: across
                        if abs(p[v] - q[v]) > 0.3 or abs(p[v] - c) > 2:
                            continue
                        run = min(max(p[u], q[u]), hi) - max(min(p[u], q[u]), lo)
                        if run > 6:
                            warn.append(f"link runs along a frame edge for {run:.0f}pt at "
                                        f"{'y' if horiz else 'x'}={c:.0f}: move it ≥4pt inside or outside")
        # blocks touching or straddling a frame edge
        for f in frames:
            for b in nodes:
                ix = min(b.x1, f.x1) - max(b.x0, f.x0)
                iy = min(b.y1, f.y1) - max(b.y0, f.y0)
                if ix <= 0 or iy <= 0 or (b.x0 <= f.x0 and b.y0 <= f.y0 and b.x1 >= f.x1 and b.y1 >= f.y1):
                    continue  # disjoint, or the frame sits inside the block (e.g. a token frame)
                inside = b.x0 >= f.x0 and b.y0 >= f.y0 and b.x1 <= f.x1 and b.y1 <= f.y1
                gap = min(b.x0 - f.x0, b.y0 - f.y0, f.x1 - b.x1, f.y1 - b.y1) if inside else -1
                if gap < 2:
                    warn.append(f"{b!r} {b.text or ''} {'touches' if inside else 'straddles'} the edge "
                                f"of frame {f!r}")
        if _UNKNOWN_TEX:
            warn.append(f"unknown LaTeX in $...$: {sorted(_UNKNOWN_TEX)} (printed as typed; use Unicode)")
        return warn

    def save(self, path, preview=True, dpi=300):
        tree = self.slide.shapes._spTree
        for _, el in sorted(self._z, key=lambda t: t[0]):
            tree.remove(el)
            tree.append(el)
        self.prs.save(path)
        print(f"saved {path}")
        for w in self.check():
            print("WARN", w)
        if preview:
            return render(path, dpi)
        return None


# --------------------------------------------------------------------------- CLI helpers
def render(pptx, dpi=300):
    """pptx -> pdf (next to it, usable in LaTeX) -> png preview. Needs LibreOffice + poppler."""
    soffice = shutil.which("soffice") or shutil.which("libreoffice")
    if not soffice:
        print("LibreOffice not found: skip preview (open the .pptx in PowerPoint instead)")
        return None
    out = os.path.dirname(os.path.abspath(pptx))
    stem = os.path.splitext(os.path.basename(pptx))[0]
    with tempfile.TemporaryDirectory() as prof:
        subprocess.run([soffice, f"-env:UserInstallation=file://{prof}", "--headless",
                        "--convert-to", "pdf", "--outdir", out, pptx],
                       check=True, capture_output=True, timeout=180)
    pdf = os.path.join(out, stem + ".pdf")
    png = os.path.join(out, stem)
    if shutil.which("pdftoppm"):
        subprocess.run(["pdftoppm", "-r", str(dpi), "-png", "-singlefile", pdf, png], check=True)
        print(f"preview {png}.png  (pdf {pdf})")
        return png + ".png"
    print(f"pdf {pdf} (pdftoppm missing: no png)")
    return pdf


def zoom(png, x0, y0, x1, y1, dpi=300, scale=2):
    """Crop a region given in pt from a rendered png and upscale it, to inspect joints."""
    from PIL import Image
    k = dpi / 72
    im = Image.open(png).crop((int(x0 * k), int(y0 * k), int(x1 * k), int(y1 * k)))
    im = im.resize((im.width * scale, im.height * scale), Image.LANCZOS)
    # crops go to the temp dir, never next to the deliverables
    d = os.path.join(tempfile.gettempdir(), "archdraw_zoom")
    os.makedirs(d, exist_ok=True)
    out = os.path.join(d, os.path.basename(png).replace(".png", f"_zoom_{int(x0)}_{int(y0)}.png"))
    im.save(out)
    print(out)
    return out


def palette(img, n=24):
    """Dominant non-white/non-black colours of a reference figure (to build a custom theme)."""
    from collections import Counter
    from PIL import Image
    im = Image.open(img).convert("RGB").quantize(64).convert("RGB")
    c = Counter(im.getdata())
    shown = 0
    for (r, g, b), k in c.most_common():
        if max(r, g, b) - min(r, g, b) < 10 and (r > 240 or r < 25):
            continue
        print(f"#{r:02X}{g:02X}{b:02X}  {k}")
        shown += 1
        if shown >= n:
            break


def theme_from_image(img, base="pastel", n_fills=6):
    """Starter theme from a reference figure: the large light colours become roles
    (role1..roleN, biggest area first), the most common dark colour the outline/text, the
    most saturated remaining colour the accent. Rename the roles after looking at the image."""
    import colorsys
    from collections import Counter
    from PIL import Image
    im = Image.open(img).convert("RGB")
    im.thumbnail((800, 800))
    cnt = Counter(im.quantize(48).convert("RGB").getdata())
    hexc = lambda c: "#%02X%02X%02X" % c
    hls = lambda c: colorsys.rgb_to_hls(*(v / 255 for v in c))
    close = lambda a, b: sum((x - y) ** 2 for x, y in zip(a, b)) < 28 ** 2
    fills, darks, accents = [], [], []
    for c, k in cnt.most_common():
        h, l, s_ = hls(c)
        if l > 0.96 or k < 30:                     # background, specks
            continue
        if s_ < 0.15 and 0.35 <= l < 0.78:         # grey anti-aliasing along edges and text
            continue
        if l < 0.35:
            darks.append(c)
        elif l > 0.62 and not any(close(c, f) for f in fills):
            if len(fills) < n_fills:
                fills.append(c)
        elif s_ > 0.45 and 0.3 < l < 0.62:
            accents.append(c)
    theme = {"base": base, "_source": os.path.basename(img),
             "roles": {f"role{i + 1}": [hexc(c), None, None] for i, c in enumerate(fills)}}
    if darks:
        theme.update(line=hexc(darks[0]), text=hexc(darks[0]), arrow=hexc(darks[0]))
    if accents:
        theme["colors"] = {"accent": hexc(accents[0])}
    return theme


def gallery(out_png, dpi=200):
    """One small sample figure per built-in theme, stacked into one PNG (needs LibreOffice)."""
    import tempfile
    from PIL import Image
    tiles, tmp = [], tempfile.mkdtemp(prefix="archdraw_gallery_")
    for name, (look, use) in THEME_INFO.items():
        d = Diagram(504, 92, theme=name)
        roles = [r for r in d.t["roles"] if r != "plain"][:4]
        d.text(8, 12, f"**{name}**", align="l", size=11)
        d.text(8, 28, look, align="l", size=7.5, color="#595959")
        d.text(8, 41, "good for: " + use, align="l", size=7.5, color="#595959")
        x, prev = 262, None
        for i, r in enumerate(roles):
            b = d.block(x, 50, 42, 16, r, role=r, size=8, stack=1 if i == 1 else 0)
            if prev:
                d.arrow(prev.right(), b.left())
            prev, x = b, x + 56
        add = d.op(x - 18, 50, "+")
        d.arrow(prev.right(), add.left())
        pl = d.plate(add.x1 + 18, 50, 30, thick=6, label="feat")
        d.arrow(add.right(), pl.front.left())
        tiles.append(d.save(os.path.join(tmp, f"{name}.pptx"), dpi=dpi))
    ims = [Image.open(t).convert("RGB") for t in tiles if t]
    if not ims:
        raise RuntimeError("no previews rendered (LibreOffice + pdftoppm needed)")
    out = Image.new("RGB", (max(i.width for i in ims), sum(i.height for i in ims)), "white")
    y = 0
    for i in ims:
        out.paste(i, (0, y)); y += i.height
    out.save(out_png)
    print("gallery", out_png)
    return out_png


if __name__ == "__main__":
    cmd, args = (sys.argv[1], sys.argv[2:]) if len(sys.argv) > 1 else ("", [])
    if cmd == "render":
        render(args[0], int(args[1]) if len(args) > 1 else 300)
    elif cmd == "zoom":
        zoom(args[0], *map(float, args[1:5]), dpi=int(args[5]) if len(args) > 5 else 300)
    elif cmd == "palette":
        palette(args[0], int(args[1]) if len(args) > 1 else 24)
    elif cmd == "theme":      # theme ref.png [base] > my_style.json
        import json
        th = theme_from_image(args[0], args[1] if len(args) > 1 else "pastel")
        roles = ",\n".join(f'    "{k}": {json.dumps(v)}' for k, v in th.pop("roles").items())
        body = ",\n".join(f'  "{k}": {json.dumps(v)}' for k, v in th.items())
        print("{\n" + body + ',\n  "roles": {\n' + roles + "\n  }\n}")
    elif cmd == "gallery":    # gallery out.png
        gallery(args[0] if args else os.path.join(tempfile.gettempdir(), "archdraw_gallery.png"))
    elif cmd == "themes":
        for k, (look, use) in THEME_INFO.items():
            print(f"{k:8s} {look}\n         good for: {use}")
    else:
        print(__doc__)
