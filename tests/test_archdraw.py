"""Self-check for archdraw: LaTeX markup, colours, helpers and check() rules. Run: python tests/test_archdraw.py"""
import os, sys; sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "skills", "paper-arch-diagram", "scripts"))
import archdraw as A
from archdraw import Diagram, _plain, _runs
# LaTeX -> unicode
assert _plain(r"$\hat{y}_t$") == "ŷt", _plain(r"$\hat{y}_t$")
assert _plain(r"$W_{te}^\top$") == "Wte⊤"
assert _plain(r"$q k^\top / \sqrt{d_k}$") == "q k⊤ / √dk", _plain(r"$q k^\top / \sqrt{d_k}$")
assert _plain(r"$\mathcal{L}_{\text{rec}} = \frac{1}{N}\sum_i$") == "ℒrec = 1/NΣi", _plain(r"$\mathcal{L}_{\text{rec}} = \frac{1}{N}\sum_i$")
assert _runs(r"$\mathrm{softmax}(x)$")[0] == ("softmax(", False, False, 0)  # upright
assert _plain(r"$a \times b \to c$") == "a × b → c"
d = Diagram(245, 120, theme="office")
# colours
assert d.color("conv") == d.t["roles"]["conv"][0] and d.color("line") == d.t["line"]
try: d.color("red"); raise SystemExit("no error for unknown colour")
except ValueError as e: assert "roles" in str(e)
# chain with gap: equal edge spacing for mixed widths
bs = d.chain(["A", {"text": "Longer block", "w": 60}, "C"], (20, 20), axis="x", gap=10, w=24, h=12)
assert abs((bs[1].x0 - bs[0].x1) - 10) < 1e-6 and abs((bs[2].x0 - bs[1].x1) - 10) < 1e-6
# toward: fan-in onto a circle
op = d.op(200, 80, "c")
p = op.toward((150, 40)); import math
assert abs(math.dist(p, op.center) - op.w / 2) < 1e-6
# tokens with labels and role colours
tk = d.tokens(80, 60, 4, size=12, labels=[r"$\hat{R}$", "$s$", "$a$"], colors=["conv", "csp"], ellipsis=3)
assert len(tk.cells) == 3
# rotated text footprint is swapped
t = d.text(10, 90, "vertical label", rotation=270)
assert t.h > t.w
# image placeholder text
d.image(40, 95, 24, 18, text="mask")
# crossing check catches a link through a block, behind=True silences it
b = d.block(120, 100, 40, 10, "Wide", role="block")
d.arrow((120, 85), (120, 118), stub=True)
assert any("runs through" in w for w in d.check())
d2 = Diagram(100, 100); b = d2.block(50, 50, 40, 10, "W"); d2.arrow((50, 35), (50, 68), stub=True, behind=True)
assert not any("runs through" in w for w in d2.check()), d2.check()
# frame-edge check
d3 = Diagram(100, 100); f = d3.frame(rect=(10, 10, 90, 90)); x = d3.block(50, 15, 20, 8, "T")
assert any("touches the edge" in w for w in d3.check())
d3.arrow((20, 90.5), (60, 90.5), stub=True)
assert any("along a frame edge" in w for w in d3.check())
# zoom CLI writes to the temp dir
print("all ok")
d4 = Diagram(120, 80); sb = d4.series(10, 20, 40, 12, seed=3); l = d4.block(90, 20, 30, 12, "Linear")
d4.arrow(sb.right(), l.left()); assert not d4.check(), d4.check()
print("series ok")
d5 = Diagram(200, 100, theme="classic"); q = d5.tokens(100, 50, 6, colors="queries"); assert len(q.cells) == 6
print("queries ok")
# custom themes: dict and .json file on top of a built-in base
import json, tempfile
spec = {"base": "office", "font": "Arial", "roles": {"memory": ["#FFF2CC", "#BF9000", None]},
        "colors": {"accent": "#B03A2E"}}
d6 = Diagram(200, 100, theme=spec)
assert d6.t["font"] == "Arial" and d6.color("memory") == "#FFF2CC" and d6.color("conv") == A.THEMES["office"]["roles"]["conv"][0]
jp = os.path.join(tempfile.mkdtemp(), "lab.json"); json.dump(spec, open(jp, "w"))
d7 = Diagram(200, 100, theme=jp); d7.block(100, 50, 40, 12, "Mem", role="memory")
assert d7.t["roles"]["memory"] == ("#FFF2CC", "#BF9000", None)
assert "memory" not in A.THEMES["office"]["roles"]          # built-in theme left untouched
try: Diagram(200, 100, theme="nope"); raise SystemExit("bad theme accepted")
except ValueError as e: assert "pastel" in str(e)
print("themes ok")
