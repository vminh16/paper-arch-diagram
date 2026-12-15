"""Example (style of reference Fig.4): one-stage detector - overview strip + two detail panels.
Patterns shown: 3D feature pyramids, thin 3D feature-map plates, smooth curved arrows,
solid green detail panels with captions, dashed legend box, grid-aligned FPN/PAN routing with
concat (c) / add (+) nodes, junction dots, side annotations (x3, 384 -> 96, /32).
Run:  python fig4_detector.py  -> fig4_detector.pptx/.pdf/.png
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from archdraw import Diagram  # noqa: E402

d = Diagram(510, 318, theme="office")
S = 8.5  # box text size

# ------------------------------------------------------------------ overview strip
img = d.image(36, 62, 46, 46)                                   # pass path="photo.jpg" for a real image
pyr1 = d.pyramid(108, 82, [58, 46, 34], h=5, depth=30, angle=22)
neck = d.block(196, 62, 58, 32, "CSP-PAN", role="neck", size=9)
pyr2 = d.pyramid(272, 90, [60, 50, 40, 30], h=5, depth=30, angle=22)
heads = [d.block(360, y, 54, 13, "Head", role="head", size=S) for y in (36, 54, 72, 90)]
d.curve(img.right(), pyr1.slabs[0].front.left(), k=0.6)
d.curve(pyr1.slabs[1].side_center, neck.left(), k=0.6)
d.curve(neck.right(), pyr2.slabs[0].front.left(), k=0.6)
for s, h in zip(reversed(pyr2.slabs), heads):                   # smallest slab -> top head
    d.curve(s.side_center, h.left(), k=0.5)

zf = d.frame(rect=(400, 24, 500, 104), line="panel", dash="dash", radius=10)
p1 = d.cuboid(414, 68, 5, 30, 9, angle=45, top="#FFFFFF", front="#FFFFFF", side="#CDCDCD")
p2 = d.cuboid(436, 68, 5, 30, 9, angle=45, top="#FFFFFF", front="#FFFFFF", side="#CDCDCD")
p3 = d.cuboid(460, 48, 5, 22, 8, angle=45, top="#FFFFFF", front="#FFFFFF", side="#CDCDCD")
p4 = d.cuboid(460, 88, 5, 22, 8, angle=45, top="#FFFFFF", front="#FFFFFF", side="#CDCDCD")
d.arrow(p1.side_center, (p2.front.x0, p1.side_center[1]))
d.curve(p2.side_center, p3.front.left(0.5), k=0.6)
d.curve(p2.side_center, p4.front.left(0.5), k=0.6)
d.text(474, 46, "Class", size=9, align="l")
d.text(474, 86, "Box", size=9, align="l")
d.zoom(heads[1], zf, pairs=(("tr", "tl"), ("br", "bl")), lw=0.5)

# ------------------------------------------------------------------ backbone panel
BX = 58
bb = [("Stem/3x3 Conv", "stem", "x1"), ("3x3 Max-Pool", "pool", None),
      ("ES Block", "block", "x3"), ("ES Block", "block", "x7"), ("ES Block", "block", "x3")]
ys = [140, 164, 192, 226, 260]
blk = [d.block(BX, y, 74, 15, t, role=r, size=S) for (t, r, _), y in zip(bb, ys)]
for (_, _, rep), b in zip(bb, blk):
    if rep:
        d.label(b.right(), rep, gap=5, size=S)
for a, b in zip(blk, blk[1:]):
    d.arrow(a.bottom(), b.top())
for name, y in (("C3", 209), ("C4", 243)):                     # taps leave the trunk between stages
    d.arrow((BX, y), (120, y), stub=True)
    d.label((120, y), name, gap=2, size=S)
d.arrow(blk[4].bottom(), (120, 282), route="vh", stub=True)
d.label((120, 282), "C5", gap=2, size=S)
backbone = d.frame(rect=(8, 122, 140, 310), label="Backbone", label_pos="bottom-inside", lw=1.0)
d.zoom(pyr1, backbone, pairs=(("bl", "tl"), ("br", "tr")))

# ------------------------------------------------------------------ CSP-PAN panel
X_C, X_CONV, X_C1, X_CSP1, X_J, X_C2, X_CSP2, X_ADD, X_OUT = 160, 194, 236, 266, 294, 312, 344, 412, 462
Y6, Y5, YU1, Y4, YU2, Y3 = 134, 166, 190, 214, 238, 262

d.frame(rect=(150, 128, 262, 154), dash="dash", line="#000000", lw=0.6)
d.op(160, 135, "+", r=4)
d.text(169, 135, "Elementwise Add", size=8, align="l")
d.op(160, 147, "c", r=4, size=6.5)
d.text(169, 147, "Channelwise Concat", size=8, align="l")

convs = {}
for name, y, note in (("C5", Y5, "384 → 96, /32"), ("C4", Y4, "192 → 96, /16"), ("C3", Y3, "96 → 96, /8")):
    d.text(X_C, y, name, size=S, align="r")
    convs[name] = d.block(X_CONV, y, 44, 13, "1x1 Conv", role="conv", size=S)
    d.arrow((X_C + 2, y), convs[name].left())
    d.text(X_CONV, y + 12, note, size=8)

# top-down path
up1 = d.block(X_J, YU1, 43, 12, "Upsample", role="conv", size=S)
up2 = d.block(X_J, YU2, 43, 12, "Upsample", role="conv", size=S)
c1 = d.op(X_C1, Y4, "c", size=6.5)
c3 = d.op(X_C1, Y3, "c", size=6.5)
csp4a = d.block(X_CSP1, Y4, 32, 12, "CSP", role="csp", shape="ellipse", size=S)
csp3 = d.block(X_CSP1, Y3, 32, 12, "CSP", role="csp", shape="ellipse", size=S)
d.line(convs["C5"].right(), (X_J, Y5))
d.dot((X_J, Y5))
d.arrow((X_J, Y5), up1.top())
d.arrow(up1.bottom(), c1.top(), via=[(X_J, YU1 + 12), (X_C1, YU1 + 12)])
d.arrow(convs["C4"].right(), c1.left())
d.arrow(c1.right(), csp4a.left())
d.line(csp4a.right(), (X_J, Y4))
d.dot((X_J, Y4))
d.arrow((X_J, Y4), up2.top())
d.arrow(up2.bottom(), c3.top(), via=[(X_J, YU2 + 12), (X_C1, YU2 + 12)])
d.arrow(convs["C3"].right(), c3.left())
d.arrow(c3.right(), csp3.left())

# bottom-up path
c2 = d.op(X_C2, Y4, "c", size=6.5)
c5 = d.op(X_C2, Y5, "c", size=6.5)
csp4b = d.block(X_CSP2, Y4, 32, 12, "CSP", role="csp", shape="ellipse", size=S)
csp5 = d.block(X_CSP2, Y5, 32, 12, "CSP", role="csp", shape="ellipse", size=S)
dp3 = d.block(X_CSP2, (Y4 + Y3) / 2 + 4, 26, 11, "DP", role="conv", size=S)
dp4 = d.block(X_ADD - 32, (Y5 + Y4) / 2 + 4, 26, 11, "DP", role="conv", size=S)
dp5 = d.block(X_ADD, (Y6 + Y5) / 2 + 2, 26, 11, "DP", role="conv", size=S)
dp6 = d.block(X_CSP2, Y6, 26, 11, "DP", role="conv", size=S)
add6 = d.op(X_ADD, Y6, "+")
d.arrow((X_J, Y4), c2.left())
d.arrow(c2.right(), csp4b.left())
d.arrow((X_J, Y5), c5.left())
d.arrow(c5.right(), csp5.left())
d.line((X_J, Y5), (X_J, Y6))
d.arrow((X_J, Y6), dp6.left())
d.arrow(dp6.right(), add6.left())
# outputs + feedback through DP blocks
for src, y, x_dp, dp, dst in ((csp3, Y3, X_CSP2, dp3, c2), (csp4b, Y4, X_ADD - 32, dp4, c5),
                               (csp5, Y5, X_ADD, dp5, add6)):
    d.arrow(src.right(), (X_OUT, y), stub=True)
    d.dot((x_dp, y))
    d.arrow((x_dp, y), dp.bottom())
    if dst is add6:
        d.arrow(dp.top(), add6.bottom())
    else:
        d.arrow(dp.top(), dst.bottom(), via=[(x_dp, dst.cy + 14), (dst.cx, dst.cy + 14)])
d.arrow(add6.right(), (X_OUT, Y6), stub=True)
for name, y, s in (("P6", Y6, "/64"), ("P5", Y5, "/32"), ("P4", Y4, "/16"), ("P3", Y3, "/8")):
    d.text(X_OUT + 3, y, f"{name}\n96, {s}", size=8.5, align="l", line_spacing=0.95)
pan = d.frame(rect=(146, 122, 502, 310), label="CSP-PAN", label_pos="bottom-inside", lw=1.0)
d.zoom(neck, pan, pairs=(("bl", "tl"), ("br", "tr")))

d.save(os.path.splitext(os.path.abspath(__file__))[0] + ".pptx")
