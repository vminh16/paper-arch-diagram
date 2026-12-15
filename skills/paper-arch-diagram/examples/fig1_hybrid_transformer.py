"""Example (style of reference Fig.1): hybrid linear-attention transformer with two zoom-in panels.
Patterns shown: bottom-up stack with residual loops + add nodes, accent-coloured side path
(alpha mixing + buses), dashed detail frames with zoom lines, N x repeat labels, legend,
stacked multi-head copies, trapezoids, octagons, op circles, tiny bar icon, image-grid input.
Run:  python fig1_hybrid_transformer.py  -> fig1_hybrid_transformer.pptx/.pdf/.png
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from archdraw import Diagram  # noqa: E402

d = Diagram(490, 410, theme="pastel")
RES = d.color("residual")
MATH = d.color("math")

# ------------------------------------------------------------------ right: main stack
CX, BW, BH = 350, 100, 14
XL = CX - BW / 2 - 10              # x of residual loops
XA = 420                           # x of alpha circles
BUS = [452, 462, 472]              # attention-residual buses (inner -> outer)

layers = [("KDA", "attn"), ("Stable LatentMoE", "ffn"), ("Gated MLA", "gate"), ("Stable LatentMoE", "ffn")]
y_block = [208, 164, 120, 76]      # pitch 44: block, then its add node 22 pt above
blocks, adds, alphas = [], [], []
for (name, role), yb in zip(layers, y_block):
    blocks.append(d.block(CX, yb, BW, BH, name, role=role))
    adds.append(d.op(CX, yb - 22, "+", shape="square"))

# trunk: dots -> KDA -> add -> block -> add ...
d.text(CX, 236, "⋮", size=9)
d.arrow((CX, 228), blocks[0].bottom())
for i, (b, a) in enumerate(zip(blocks, adds)):
    d.arrow(b.top(), a.bottom())
    if i:
        d.arrow(adds[i - 1].top(), b.bottom())
    # residual loop: leaves the trunk under the block, re-enters the add from the left
    yb = (b.y1 + (adds[i - 1].y0 if i else 228)) / 2
    d.arrow((CX, yb), a.left(), via=[(XL, yb), (XL, a.cy)])
    # alpha mixer beside the block
    al = d.op(XA, b.cy, "α", r=5, color=d.color("accent"))
    w = d.op(XA, b.cy - 13, "$w$", r=3.5, shape="square", size=6)
    d.line(w.bottom(), al.top())
    d.arrow(al.left(), b.right(), color=RES)
    if i:
        d.arrow(adds[i - 1].right(), al.bottom(), route="hv", color=RES)
    alphas.append(al)

# final mixer + output
top = d.op(CX, 26, "α", r=5, color=d.color("accent"))
wt = d.op(CX - 17, 26, "$w$", r=3.5, shape="square", size=6)
d.line(wt.right(), top.left())
d.arrow(adds[-1].top(), top.bottom())
d.arrow(top.top(), (CX, 12), stub=True)
d.text(CX, 7, "Output")
alphas.append(top)

frame_main = d.frame(blocks + adds + alphas[:-1], pad=(18, 8, 14, 34), dash="dash")
d.text(frame_main.x0 - 4, (blocks[2].cy + adds[3].cy) / 2, "1×", size=10, color="label", align="r")
d.text(frame_main.x0 - 4, (blocks[0].cy + adds[1].cy) / 2, "3×", size=10, color="label", align="r")

# below the frame: earlier blocks, embedding, vision encoder
bn1 = d.block(CX, 266, 80, 13, "Block $n-1$", role="norm", size=7)
bn2 = d.block(CX, 290, 80, 13, "Block $n-2$", role="norm", size=7)
d.text(CX, 308, "⋮", size=9)
emb = d.block(CX, 330, 80, 13, "Embedding", role="norm", size=7)
mlp = d.block(CX, 354, 56, 13, "MLP", role="linear", size=7)
vit = d.block(CX, 375, 56, 13, "MoonViT-V2", role="attn", size=7)
grid = d.matrix(CX, 396, [[None] * 3] * 3, cell=4.5, fills="#F3F3F4", line="#383B41", lw=0.5)
d.frame([mlp, vit, grid], pad=(8, 5, 8, 4), dash="dash", radius=4)
d.arrow(grid.top(), vit.bottom())
d.arrow(vit.top(), mlp.bottom())
d.arrow(mlp.top(), emb.bottom())
d.line(emb.top(), (CX, 313))
d.arrow((CX, 302), bn2.bottom())
d.arrow(bn2.top(), bn1.bottom())
d.arrow(bn1.top(), (CX, frame_main.y1))

# buses: each earlier output runs up the right side; every alpha taps all of them
ANG = [-28, 0, 28]                 # alpha tap angles, matched to BUS (no crossings at the joins)
for src, bx, ang in zip([bn1, bn2, emb], BUS, ANG):
    d.line(src.right(), (bx, top.at(ang)[1]), via=[(bx, src.cy)], color=RES)  # bus ends at top tap
for al in alphas:
    for ang, bx in zip(ANG, BUS):
        p = al.at(ang)
        d.line(p, (bx, p[1] + 6), via=[(bx, p[1])], color=RES, corner=3)

# ------------------------------------------------------------------ top-left: MoE detail
X_SH = [48, 78]
X_RT = [128, 150, 172, 214]
YE = 110
d.legend(26, 30, [("Shared Expert", {"role": "ffn"}), ("Routed Expert", {"role": "routed"})], size=7)
shared = [d.block(x, YE, 16, 12, str(i + 1), role="ffn", size=7) for i, x in enumerate(X_SH)]
routed = [d.block(x, YE, 16, 12, t, role="routed", size=7, faded=f)
          for x, t, f in zip(X_RT, ["1", "2", "3", "$N$"], [True, False, True, False])]
d.text(193, YE, "· · ·", size=8)
add_m = d.op(196, 86, "+", shape="square")
norm = d.block(196, 68, 32, 11, "Norm", role="norm", size=7)
lin_up = d.trapezoid(196, 50, 40, 11, "Linear", narrow="bottom", role="linear", size=7)
add_out = d.op(128, 34, "+", shape="square")
router = d.block(132, 150, 34, 12, "Router", role="norm", size=7)
icon = d.bars(152, 155, [0.35, 0.8, 0.55, 1.0])
lin_dn = d.trapezoid(196, 150, 40, 11, "Linear", narrow="bottom", role="linear", size=7)

d.line((X_SH[0], 166), (lin_dn.cx, 166))           # input distribution line
d.line((128, 180), (128, 166), stub=True)
for b in shared:
    d.arrow((b.cx, 166), b.bottom())
d.arrow((router.cx, 166), router.bottom())
d.arrow((lin_dn.cx, 166), lin_dn.bottom())
d.line(lin_dn.top(), (lin_dn.cx, 126))
d.line((X_RT[0], 126), (X_RT[-1], 126))
for b in routed:
    d.arrow((b.cx, 126), b.bottom())
for b in (routed[1], routed[3]):                   # router picks experts 2 and N (dotted)
    d.line(icon.top(), b.bottom(0.8), via=[(icon.cx, 132), (b.x0 + 0.8 * b.w, 132)], dash="dot",
           color="#555555", lw=0.6)
d.line((routed[1].cx, routed[1].y0), (routed[1].cx, 99))
d.line((routed[3].cx, routed[3].y0), (routed[3].cx, 99))
d.line((routed[1].cx, 99), (routed[3].cx, 99))
d.arrow((add_m.cx, 99), add_m.bottom())
d.arrow(add_m.top(), norm.bottom())
d.arrow(norm.top(), lin_up.bottom())
for b, f in zip(shared + [lin_up], [0.15, 0.4, 0.85]):
    d.line(b.top(), add_out.bottom(f))
d.arrow(add_out.top(), (128, 12), stub=True)
moe = d.frame(rect=(18, 22, 244, 172), dash="dash")
d.zoom(blocks[3], moe)

# ------------------------------------------------------------------ bottom-left: KDA detail
X = dict(qk=52, v=94, a=138, b=174, g=214)
Y_LIN, Y_CONV, Y_ACT, Y_L2, Y_LAB = 358, 338, 322, 305, 288
kda = d.block(128, 272, 160, 14, "Kimi Delta Attention", role="attn")  # gate line at x=214 stays outside
norm2 = d.block(128, 249, 56, 12, "Norm", role="norm")
mul = d.op(128, 232, "x")
lin_o = d.block(128, 214, 56, 12, "Linear", role="linear")
d.line((X["qk"], 374), (X["g"], 374))
d.line((128, 396), (128, 374), stub=True)
for k in ("qk", "v"):
    lin = d.block(X[k], Y_LIN, 32, 11, "Linear", role="linear", size=7, stack=1 if k == "qk" else 0)
    conv = d.block(X[k], Y_CONV, 30, 11, "Conv", role="conv", shape="octagon", size=7,
                   stack=1 if k == "qk" else 0, radius=3)
    act = d.op(X[k], Y_ACT, "", r=3.5)
    d.curve((X[k] - 2.2, Y_ACT + 1.2), (X[k] + 2.2, Y_ACT - 1.8), start="h", end="v", k=0.8,
            color="#2F55D4", lw=0.7, head="none", stub=True, layer=3)
    d.arrow((X[k], 374), lin.bottom())
    d.line(lin.top(), conv.bottom())
    d.line(conv.top(), act.bottom())
    if k == "qk":
        l2 = d.block(X[k], Y_L2, 26, 11, "L2", role="conv", shape="octagon", size=7, stack=1, radius=3)
        d.line(act.top(), l2.bottom())
        d.arrow(l2.top(), kda.bottom((X[k] - kda.x0) / kda.w))
    else:
        d.arrow(act.top(), kda.bottom((X[k] - kda.x0) / kda.w))
hg_lo = d.trapezoid(X["a"], Y_LIN + 2, 26, 6, narrow="top", role="ffn", taper=0.3)
hg_hi = d.trapezoid(X["a"], Y_LIN - 4, 26, 6, narrow="bottom", role="ffn", taper=0.3)
tri = d.trapezoid(X["b"], Y_LIN + 2, 26, 6, narrow="top", role="ffn", taper=0.42)
gate_lin = d.block(X["g"], Y_LIN, 32, 11, "Linear", role="linear", size=7)
for k, node in (("a", hg_lo), ("b", tri), ("g", gate_lin)):
    d.arrow((X[k], 374), node.bottom())
    s = d.op(X[k], Y_ACT, "σ", r=3.5, color=d.color("accent"), size=6)
    d.line((hg_hi if k == "a" else node).top(), s.bottom())
    if k == "g":
        d.arrow(s.top(), mul.right(), route="vh")
    else:
        d.arrow(s.top(), kda.bottom((X[k] - kda.x0) / kda.w))
for k, s, c in (("qk", "$q$", MATH), ("v", "$v$", MATH), ("a", "α", MATH), ("b", "β", "faded")):
    d.label((X[k] - 2, Y_LAB), s, side="left", bold=True, color=c, size=8)
d.label((X["qk"] + 2, Y_LAB), "$k$", side="right", bold=True, color=MATH, size=8)
d.arrow(kda.top(), norm2.bottom())
d.line(norm2.top(), mul.bottom())
d.line(mul.top(), lin_o.bottom())
d.arrow(lin_o.top(), (128, 192), stub=True)
kf = d.frame(rect=(18, 198, 244, 386), dash="dash")
d.zoom(blocks[0], kf)

d.save(os.path.splitext(os.path.abspath(__file__))[0] + ".pptx")
