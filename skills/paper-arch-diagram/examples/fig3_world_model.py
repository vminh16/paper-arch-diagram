"""Example (style of reference Fig.3): world model unrolled over time, vivid theme.
Patterns shown: one function per time-step column, a wide shared block spanning all columns,
trapezoid ENC/DEC, concat node, accent-coloured (policy) links, framed legend panel in 2 cols.
Run:  python fig3_world_model.py  -> fig3_world_model.pptx/.pdf/.png
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from archdraw import Diagram  # noqa: E402

d = Diagram(470, 206, theme="vivid")
LINK = d.color("link")
S, Q = 13, 8.5                                   # token square size, font size
Y_R, Y_H, Y_TF, Y_A, Y_Z, Y_ENC, Y_O = 22, 46, 70, 92, 114, 144, 176
X = [40, 140, 240, 340]                          # column origins, pitch 100

tf = d.block((X[0] + X[-1] + 40) / 2, Y_TF, X[-1] + 52 - X[0] + 16, 14, "Transformer Blocks", role="net")
prev = {}
for t, x in enumerate(X, start=1):
    xz = x + 26                                  # second sub-column (z, c, h, Z-hat)
    a = d.block(x, Y_A, S + 2, S, f"$a_{t}$", role="env", size=Q)
    cat = d.op(xz, Y_A, "c", r=4.5, size=7)
    Zt = d.block(x, Y_Z, S, S, f"$𝒵_{t}$", role="inner", size=Q, shape="rect")
    zt = d.block(xz, Y_Z, S, S, f"$z_{t}$", role="sample", size=Q, shape="rect")
    h = d.block(xz, Y_H, S, S, f"$h_{t}$", role="inner", size=Q, shape="rect")
    c = d.block(x, Y_H, S + 2, S, f"$ĉ_{t}$", role="env", size=Q)
    r = d.block(x, Y_R, S + 2, S, f"$r̂_{t}$", role="env", size=Q)
    zh = d.block(xz, Y_R, S, S, f"$𝒵̂_{{{t + 1}}}$", role="inner", size=Q, shape="rect")
    d.arrow(Zt.right(), zt.left())
    d.arrow(zt.top(), cat.bottom())
    d.arrow(a.right(), cat.left())
    d.arrow(cat.top(), (xz, tf.y1))
    d.arrow((xz, tf.y0), h.bottom())
    d.arrow(h.left(), c.right())
    d.arrow(h.top(), zh.bottom())
    d.arrow(h.corner("tl"), r.corner("br"))
    if t <= 2:                                   # observed steps: encoder / decoder
        enc = d.trapezoid(x, Y_ENC, 22, 16, "ENC", narrow="top", role="net", size=7)
        dec = d.trapezoid(x + 52, Y_ENC, 22, 16, "DEC", narrow="bottom", role="net", size=7)
        o = d.block(x, Y_O, 16, 16, f"$o_{t}$", role="env", size=Q, shape="rect")
        oh = d.block(x + 52, Y_O, 16, 16, f"$ô_{t}$", role="env", size=Q, shape="rect")
        d.arrow(o.top(), enc.bottom())
        d.arrow(enc.top(), Zt.bottom())
        d.arrow(zt.right(), dec.top(), route="hv")
        d.arrow(dec.bottom(), oh.top())
    if prev:                                     # imagined steps: policy + prior from previous column
        ag = d.block(x - 28, Y_A, 27, 13, "Agent", role="policy", size=7.5)
        d.arrow(prev["h"].right(), ag.top(), route="hv", color=LINK, lw=1, behind=True)  # under the shared block
        d.arrow(prev["z"].right(0.3), ag.bottom(), route="hv", color=LINK, lw=1)
        d.arrow(ag.right(), a.left(), color=LINK, lw=1)
        if t >= 3:
            d.arrow(prev["zh"].top(), Zt.left(), via=[(prev["zh"].cx, Y_R - 12), (x - 44, Y_R - 12),
                                                     (x - 44, Y_Z)], color="#7D2F8D", lw=1, behind=True)
    prev = dict(h=h, z=zt, zh=zh)

d.legend(262, 146, [("Neural networks", {"role": "net"}), ("Inner output", {"role": "inner"}),
                    ("Policy", {"role": "policy"}), ("Environment data", {"role": "env"}),
                    ("Random sample", {"role": "sample"}), ("Concatenate", {"op": "c"})],
         cols=2, sw=(16, 9), size=7.5, frame=True, frame_fill="legend_bg", frame_line="#9E9E9F")
d.save(os.path.splitext(os.path.abspath(__file__))[0] + ".pptx")
