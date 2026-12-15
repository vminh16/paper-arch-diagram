"""Example (style of reference Fig.5): DETR-style pre-training, two sub-figures (a) and (b).
Patterns shown: gradient stacked sheets (positional encoding), tilted trapezoid CNN, op circle,
framed token column with ellipsis, tall box with vertical text, coloured query tokens,
attention-mask matrix + fat block arrow, brace + loss formulas, red/blue call-outs, captions,
one function reused for both panels (keeps (a) and (b) aligned).
Run:  python fig5_detr_pretrain.py  -> fig5_detr_pretrain.pptx/.pdf/.png
Replace d.image(...) placeholders with path="your.jpg" to show real photos.
"""
import os
import sys

sys.path.insert(0, os.path.join(os.path.dirname(os.path.abspath(__file__)), "..", "scripts"))
from archdraw import Diagram  # noqa: E402

d = Diagram(600, 206, theme="classic")
Q = d.color("queries")
RED, BLUE = d.color("red"), d.color("blue")
N = dict(size=8, bold=False)           # normal (non-bold) annotation text


def panel(ox, multi):
    x = lambda v: ox + v  # noqa: E731  (panel-local x)
    # inputs
    d.text(x(40), 12, "positional encoding", **N)
    pe = d.sheets(x(44), 46, 34, 34, n=3, offset=(-4, -4), gradient=d.color("sheet"))
    img = d.image(x(36), 134, 36, 34)
    d.text(x(36), 158, "input image", valign="t", **N)
    cnn = d.trapezoid(x(44), 99, 24, 13, "CNN", narrow="right", taper=0.25, rotation=-40, size=7.5,
                      bold=True)
    d.text(x(20), 99, "frozen\nbackbone", size=8, color=RED, bold=True, align="r", line_spacing=0.9)
    add = d.op(x(72), 82, "+")
    d.line(img.top(), (x(38), 106))
    d.arrow((x(51), 92), add.at(215))
    d.curve(pe.front.bottom(0.35), add.left(), start="v", end="h", k=0.7)
    # encoder
    tok = d.tokens(x(92), 86, 7, size=7, gap=3.5, orient="v", frame=True, ellipsis=5, frame_radius=3)
    d.arrow(add.right(), tok.left(0.5 + 3.5 / tok.h))
    enc = d.block(x(116), 88, 20, 54, "Transformer\nEncoder", role="block", vert="vert270", size=8.5)
    d.arrow(tok.right(0.5 + 3.5 / tok.h), enc.left(0.5 + 2 / enc.h))
    dec = d.block(x(184), 80, 64, 21, "Transformer\nDecoder", role="block", size=9)
    d.arrow(enc.right(0.42), dec.left())
    # output + losses
    out = d.image(x(184), 32, 34, 32)
    d.block(out.x0 + 9, out.y0 + 12, 9, 10, role="block", fill="none", line=Q[0], lw=0.8)
    d.arrow(dec.top(), out.bottom())
    d.text(out.x0 - 3, 60, "bipartite\nmatch", align="r", **N)
    d.brace(x(205), 16, 50, w=3.5)
    loss = [d.text(x(210), 21 + i * 11.5, s, align="l", size=8, bold=False)
            for i, s in enumerate(["$ℒ_{cls}$ ⇒ 1 or 0", "$ℒ_{box}$ ⇒ $x, y, w, h$", "$ℒ_{rec}$ ⇒ $feature$"])]
    # queries
    n = 6 if multi else 3
    qs = d.tokens(x(184), 113, n, size=8, gap=4 if multi else 10, colors=Q[:n], line="#404040")
    if multi:
        qf = d.frame(items=[qs], pad=(3, 3, 3, 9), dash="dash", radius=4)
        d.text(qf.x0 - 3, qs.cy, "⇄", size=10, color=BLUE, align="r")
        d.text(qf.x0 - 2, qf.y1 + 1, "query\nshuffle", size=7.5, color=BLUE, bold=True, align="r", valign="t")
    else:
        d.text(qs.x0 - 3, qs.cy, "object\nqueries", align="r", **N)
    for i, c in enumerate(qs.cells):
        d.arrow(c.top(), (c.cx, dec.y1))
        plus_col = ([RED, RED, RED, "orange", "orange", "orange"] if multi else ["#000000"] * 3)[i]
        d.text(c.cx, c.y1 + 4.5, "+", size=7, color=plus_col, bold=False)
    rx = x(288) if multi else x(248)   # x of the 'feature reconstruct' riser
    # query patches -> CNN -> GAP, fanned into the queries; feature reconstruct goes to L_rec
    groups = [qs.cells[:3], qs.cells[3:]] if multi else [qs.cells]
    xs = [x(160), x(208)] if multi else [x(150)]
    for g, px in zip(groups, xs):
        patch = d.image(px, 166, 16, 16)
        if not multi:
            c2 = d.trapezoid(px + 27, 166, 23, 16, "CNN", narrow="right", taper=0.2, size=7.5, bold=True)
            d.arrow(patch.right(), c2.left())
            d.text(c2.x1 + 1, 171, "GAP", align="l", **N)
            j = (c2.x1 + 12, 166)
            d.line(c2.right(), j)
        else:
            j = (px, 150)
            d.line(patch.top(), j)
        for c in g:
            d.arrow(j, (c.cx, c.y1 + 9), head="end")
        if not multi:
            d.line(j, (rx, 166))
    if multi:
        d.line((xs[1] + 8, 166), (rx, 166))
    d.text(x(184) if multi else x(150), 176, "random query patch", valign="t", **N)
    if multi:   # riser turns left into the loss block
        d.arrow((rx, 166), (loss[1].x1 + 1, loss[1].cy), via=[(rx, loss[1].cy)])
    else:
        d.arrow((rx, 166), (rx, loss[2].y1 + 1))
    d.text(rx - 3, 163, "feature\nreconstruct", size=8, color=RED, bold=True, align="r", valign="b",
           line_spacing=0.9)
    if multi:  # attention mask beside the decoder
        mask = [[1, 1, 1, 0, 0, 0]] * 3 + [[0, 0, 0, 1, 1, 1]] * 3
        m = d.matrix(x(252), 96, mask, cell=6.5, fills={1: "#FFFFFF", 0: "#000000"},
                     colors=[[Q[c] if v else "#FFFFFF" for c, v in enumerate(r)] for r in mask],
                     size=5, line="#7F7F7F")
        d.block_arrow((m.x0 + dec.x1) / 2, dec.cy, m.x0 - dec.x1 - 4, 12, "left")
        d.text(m.cx, m.y1 + 4, "attention mask", size=8, color=BLUE, bold=True, valign="t")


panel(24, multi=False)
panel(300, multi=True)
d.text(150, 203, "(a) single-query patch (N=3, M=1)", size=10, bold=False, valign="b")
d.text(445, 203, "(b) multi-query patch (N=6, M=2)", size=10, bold=False, valign="b")
d.save(os.path.splitext(os.path.abspath(__file__))[0] + ".pptx")
