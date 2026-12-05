#!/usr/bin/env python3
"""Diagrams for the Math for ML & DL pages (Math-for-ML/), as inline SVG.

Math pictures are mostly coordinate planes: arrows for vectors, shaded
shapes, plotted curves and short labels. This file has a small Figure/Axes
helper for those, plus the box-and-arrow Diagram from scripts/diagram_core.py
for flow pictures. Before anything is written, every figure is checked:

  - every shape, arrow, curve and label stays inside the canvas
  - no two labels overlap
  - no label sits on top of a vector, a segment or a plotted curve

Colors come from CSS variables (figure.diagram and the dg-* classes in
styles.css), so each figure works in the light and the dark theme.

Usage:
  python3 scripts/diagrams_math.py           # check layouts and write pages
  python3 scripts/diagrams_math.py --check   # CI: fail on a bad layout or a stale page
"""
import html
import math
import sys

from diagram_core import ROOT, Diagram, figure, place, text_w

LA = "Math-for-ML/learn/Linear-Algebra/"
FO = "Math-for-ML/learn/Foundations/"


def fmt(v):
    return (f"{v:.1f}").rstrip("0").rstrip(".")


class Figure:
    """A canvas in pixels. Axes objects map math coordinates onto part of it."""

    def __init__(self, name, W, H, title, desc):
        self.name, self.W, self.H, self.title, self.desc = name, W, H, title, desc
        self.items = []      # (z, svg) drawn in z order
        self.labels = []     # (rect, text)
        self.segs = []       # pixel segments a label must not cover
        self.ticks = []      # (rect, text) of axis tick numbers; labels must not cover them
        self.axis_segs = []  # axis lines; labels must not sit on them either
        self.points = []     # pixel points that must be inside the canvas
        self.errors = []

    # ---- pixel primitives ----
    def add(self, z, svg, pts=()):
        self.items.append((z, svg))
        self.points.extend(pts)

    def line(self, p, q, cls="dg-v0", dash=False, guard=True, z=2):
        extra = ' stroke-dasharray="5 4"' if dash else ""
        self.add(z, f'<line class="{cls}" x1="{fmt(p[0])}" y1="{fmt(p[1])}" x2="{fmt(q[0])}" y2="{fmt(q[1])}"{extra}/>', [p, q])
        if guard:
            self.segs.append((p, q))

    def arrow(self, p, q, c=0, dash=False, guard=True, width=None):
        extra = ' stroke-dasharray="6 4"' if dash else ""
        sw = f' stroke-width="{width}"' if width else ""
        self.add(4, f'<line class="dg-v{c}" x1="{fmt(p[0])}" y1="{fmt(p[1])}" x2="{fmt(q[0])}" y2="{fmt(q[1])}"{extra}{sw} '
                    f'marker-end="url(#dg-{self.name}-h{c})"/>', [p, q])
        if guard:
            self.segs.append((p, q))

    def polyline(self, pts, cls="dg-plot", guard=True):
        self.add(3, f'<polyline class="{cls}" points="' + " ".join(f"{fmt(x)},{fmt(y)}" for x, y in pts) + '"/>', pts)
        if guard:
            self.segs.extend(zip(pts, pts[1:]))

    def polygon(self, pts, cls="dg-fill-1"):
        self.add(1, f'<polygon class="{cls}" points="' + " ".join(f"{fmt(x)},{fmt(y)}" for x, y in pts) + '"/>', pts)

    def rect(self, x, y, w, h, cls="dg-fill-0", rx=4):
        self.add(1, f'<rect class="{cls}" x="{fmt(x)}" y="{fmt(y)}" width="{fmt(w)}" height="{fmt(h)}" rx="{rx}"/>',
                 [(x, y), (x + w, y + h)])

    def ellipse(self, cx, cy, rx, ry, cls="dg-fill-1"):
        self.add(1, f'<ellipse class="{cls}" cx="{fmt(cx)}" cy="{fmt(cy)}" rx="{fmt(rx)}" ry="{fmt(ry)}"/>',
                 [(cx - rx, cy - ry), (cx + rx, cy + ry)])

    def dot(self, p, cls="dg-dot", r=4):
        self.add(5, f'<circle class="{cls}" cx="{fmt(p[0])}" cy="{fmt(p[1])}" r="{r}"/>',
                 [(p[0] - r, p[1] - r), (p[0] + r, p[1] + r)])

    def text(self, x, y, s, cls="dg-n", anchor="middle", px=None, check=True, tick=False):
        """One line of text. y is the baseline."""
        size = px or {"dg-t": 14, "dg-c1": 13, "dg-c2": 13, "dg-c3": 13, "dg-tick": 11}.get(cls, 12)
        bold = cls in ("dg-t", "dg-n", "dg-g", "dg-c1", "dg-c2", "dg-c3")
        w = text_w(s, bold, size)
        x0 = x - w / 2 if anchor == "middle" else x - w if anchor == "end" else x
        r = (x0, y - size * 0.82, x0 + w, y + size * 0.25)
        self.add(6, f'<text class="{cls}" x="{fmt(x)}" y="{fmt(y)}" text-anchor="{anchor}">{html.escape(s)}</text>',
                 [(r[0], r[1]), (r[2], r[3])])
        if check:
            self.labels.append((r, s))
        if tick:
            self.ticks.append((r, s))

    def axes(self, box, xr, yr):
        return Axes(self, box, xr, yr)

    # ---- checking and output ----
    def check(self):
        E = self.errors
        for (x, y) in self.points:
            if x < -0.5 or y < -0.5 or x > self.W + 0.5 or y > self.H + 0.5:
                E.append(f"something at ({x:.0f}, {y:.0f}) is outside the {self.W}x{self.H} canvas")
                break

        def overlap(a, b, gap=1):
            return a[0] < b[2] + gap and b[0] < a[2] + gap and a[1] < b[3] + gap and b[1] < a[3] + gap

        for i, (r1, t1) in enumerate(self.labels):
            for r2, t2 in self.labels[i + 1:]:
                if overlap(r1, r2):
                    E.append(f"labels {t1!r} and {t2!r} overlap")
        for r, t in self.labels:
            for r2, t2 in self.ticks:
                if overlap(r, r2):
                    E.append(f"label {t!r} covers the tick number {t2!r}")
            for p, q in self.axis_segs:
                if seg_rect(p, q, r, 0.5):
                    E.append(f"label {t!r} sits on an axis line")
                    break
            for p, q in self.segs:
                if seg_rect(p, q, r, 1.5):
                    E.append(f"label {t!r} sits on a line")
                    break
        return E

    def svg(self):
        n = self.name
        o = [f'<svg viewBox="0 0 {self.W} {self.H}" width="{self.W}" height="{self.H}" role="img" '
             f'aria-labelledby="dg-{n}-t dg-{n}-d" xmlns="http://www.w3.org/2000/svg">',
             f'<title id="dg-{n}-t">{html.escape(self.title)}</title>',
             f'<desc id="dg-{n}-d">{html.escape(self.desc)}</desc>', '<defs>']
        for c in range(4):
            o.append(f'<marker id="dg-{n}-h{c}" viewBox="0 0 10 10" refX="9" refY="5" markerWidth="10" markerHeight="10" '
                     f'markerUnits="userSpaceOnUse" orient="auto-start-reverse"><path class="dg-head-{c}" d="M0,0 L10,5 L0,10 z"/></marker>')
        o.append('</defs>')
        o += [s for _, s in sorted(self.items, key=lambda t: t[0])]
        o.append('</svg>')
        return "\n".join(o)


def seg_rect(p, q, r, pad=0):
    """True if segment p-q passes through rectangle r (x0, y0, x1, y1) grown by pad."""
    x0, y0, x1, y1 = r[0] - pad, r[1] - pad, r[2] + pad, r[3] + pad
    # Liang-Barsky clipping
    dx, dy = q[0] - p[0], q[1] - p[1]
    t0, t1 = 0.0, 1.0
    for pp, qq in ((-dx, p[0] - x0), (dx, x1 - p[0]), (-dy, p[1] - y0), (dy, y1 - p[1])):
        if pp == 0:
            if qq < 0:
                return False
        else:
            t = qq / pp
            if pp < 0:
                t0 = max(t0, t)
            else:
                t1 = min(t1, t)
            if t0 > t1:
                return False
    return True


class Axes:
    def __init__(self, fig, box, xr, yr):
        self.f, (self.X, self.Y, self.Wd, self.Ht), self.xr, self.yr = fig, box, xr, yr

    def px(self, x, y):
        return (self.X + (x - self.xr[0]) / (self.xr[1] - self.xr[0]) * self.Wd,
                self.Y + (self.yr[1] - y) / (self.yr[1] - self.yr[0]) * self.Ht)

    def grid(self, step=1, ticks=True, tick_every=1):
        f = self.f
        x = math.ceil(self.xr[0] / step) * step
        while x <= self.xr[1] + 1e-9:
            f.line(self.px(x, self.yr[0]), self.px(x, self.yr[1]), "dg-grid", guard=False, z=0)
            x += step
        y = math.ceil(self.yr[0] / step) * step
        while y <= self.yr[1] + 1e-9:
            f.line(self.px(self.xr[0], y), self.px(self.xr[1], y), "dg-grid", guard=False, z=0)
            y += step
        if self.yr[0] <= 0 <= self.yr[1]:
            f.line(self.px(self.xr[0], 0), self.px(self.xr[1], 0), "dg-axis", guard=False, z=0)
            f.axis_segs.append((self.px(self.xr[0], 0), self.px(self.xr[1], 0)))
        if self.xr[0] <= 0 <= self.xr[1]:
            f.line(self.px(0, self.yr[0]), self.px(0, self.yr[1]), "dg-axis", guard=False, z=0)
            f.axis_segs.append((self.px(0, self.yr[0]), self.px(0, self.yr[1])))
        if ticks:
            k = math.ceil(self.xr[0] / tick_every) * tick_every
            while k <= self.xr[1] + 1e-9:
                if abs(k) > 1e-9 and self.yr[0] <= 0 <= self.yr[1]:
                    X, Y = self.px(k, 0)
                    f.text(X, Y + 14, fmt(k), "dg-tick", check=False, tick=True)
                k += tick_every
            k = math.ceil(self.yr[0] / tick_every) * tick_every
            while k <= self.yr[1] + 1e-9:
                if abs(k) > 1e-9 and self.xr[0] <= 0 <= self.xr[1]:
                    X, Y = self.px(0, k)
                    f.text(X - 6, Y + 4, fmt(k), "dg-tick", anchor="end", check=False, tick=True)
                k += tick_every

    def vec(self, a, b, c=1, dash=False, guard=True):
        self.f.arrow(self.px(*a), self.px(*b), c, dash, guard)

    def seg(self, a, b, cls="dg-v0", dash=True, guard=True):
        self.f.line(self.px(*a), self.px(*b), cls, dash, guard)

    def label(self, at, s, cls="dg-n", anchor="middle", dx=0, dy=0):
        X, Y = self.px(*at)
        self.f.text(X + dx, Y + dy, s, cls, anchor)

    def polygon(self, pts, cls="dg-fill-1"):
        self.f.polygon([self.px(*p) for p in pts], cls)

    def curve(self, fn, x0, x1, cls="dg-plot", n=120, clip=True, guard=True):
        pts = []
        for i in range(n + 1):
            x = x0 + (x1 - x0) * i / n
            y = fn(x)
            if clip and not (self.yr[0] <= y <= self.yr[1]):
                if pts:
                    self.f.polyline(pts, cls, guard)
                    pts = []
                continue
            pts.append(self.px(x, y))
        if len(pts) > 1:
            self.f.polyline(pts, cls, guard)

    def dot(self, p, cls="dg-dot", r=4):
        self.f.dot(self.px(*p), cls, r)


# ───────────────────────── Foundations: notation, sets, functions ─────────────────────────

def venn():
    f = Figure("m-venn", 640, 300, "Two sets, their union and their intersection",
               "Set A holds the words of sentence 1: the, cat, sat, on, mat. Set B holds the words of sentence 2: the, dog, sat, down. "
               "The overlap, A intersect B, is the, sat. The union A union B is all seven different words.")
    f.ellipse(250, 150, 150, 110, "dg-fill-1")
    f.ellipse(390, 150, 150, 110, "dg-fill-2")
    f.text(170, 32, "A = words in sentence 1", "dg-c1")
    f.text(470, 32, "B = words in sentence 2", "dg-c2")
    for i, w in enumerate(("cat", "on", "mat")):
        f.text(185, 120 + i * 30, w, "dg-n")
    for i, w in enumerate(("the", "sat")):
        f.text(320, 135 + i * 30, w, "dg-n")
    for i, w in enumerate(("dog", "down")):
        f.text(455, 135 + i * 30, w, "dg-n")
    f.text(320, 95, "A ∩ B", "dg-c3")
    f.text(320, 290, "A ∪ B = everything inside either circle (7 words)", "dg-s")
    return f, FO + "math-notation-sets-functions.html", \
        "The overlap holds words in both sentences. The union holds every word that appears in at least one."


def fmap():
    f = Figure("m-function-map", 700, 300, "A function maps every input to exactly one output",
               "Domain on the left holds -2, -1, 0, 1, 2. The function f of x equals x squared sends -2 and 2 to 4, -1 and 1 to 1, and 0 to 0. "
               "The codomain on the right holds 0, 1, 2, 3, 4. The range is only 0, 1 and 4: nothing maps to 2 or 3.")
    f.ellipse(150, 160, 85, 120, "dg-fill-1")
    f.ellipse(550, 160, 85, 120, "dg-fill-2")
    f.text(150, 24, "domain A", "dg-c1")
    f.text(550, 24, "codomain B", "dg-c2")
    f.text(350, 24, "f(x) = x²", "dg-t")
    xs = [-2, -1, 0, 1, 2]
    ys = [0, 1, 2, 3, 4]
    pa = {x: (150, 80 + i * 40) for i, x in enumerate(xs)}
    pb = {y: (550, 80 + i * 40) for i, y in enumerate(ys)}
    for x in xs:
        f.dot(pa[x], "dg-dot-1")
        f.text(pa[x][0] - 14, pa[x][1] + 4, str(x).replace("-", "−"), "dg-n", anchor="end")
    for y in ys:
        f.dot(pb[y], "dg-dot-2" if y in (0, 1, 4) else "dg-dot")
        f.text(pb[y][0] + 14, pb[y][1] + 4, str(y) + ("" if y in (0, 1, 4) else "  (not hit)"), "dg-n", anchor="start")
    for x in xs:
        a, b = pa[x], pb[x * x]
        f.arrow((a[0] + 8, a[1]), (b[0] - 9, b[1]), 0)
    return f, FO + "math-notation-sets-functions.html", \
        "Two inputs may share an output (−1 and 1 both give 1), but one input never has two outputs. The range {0, 1, 4} is smaller than the codomain."


def plots_explog():
    f = Figure("m-exp-log", 700, 330, "The exponential and the logarithm",
               "Left: e to the x grows fast for positive x and gets close to 0 for negative x, but never below 0. It passes through (0, 1). "
               "Right: the natural log is only defined for x greater than 0. It passes through (1, 0), is negative between 0 and 1, and grows slowly.")
    a = f.axes((40, 30, 280, 260), (-3, 2.5), (-1, 7))
    a.grid(1)
    a.curve(math.exp, -3, 2.5, "dg-plot")
    a.dot((0, 1), "dg-dot")
    a.label((0, 1), "(0, 1)", "dg-n", "start", dx=8, dy=16)
    a.label((-2.2, 5.6), "y = eˣ", "dg-c1", "start")
    b = f.axes((390, 30, 280, 260), (-0.5, 6), (-3, 2.5))
    b.grid(1)
    b.curve(lambda x: math.log(x) if x > 0 else -99, 0.04, 6, "dg-plot-2")
    b.dot((1, 0), "dg-dot")
    b.label((1, 0), "(1, 0)", "dg-n", "start", dx=6, dy=32)
    b.label((3.0, 2.0), "y = ln x", "dg-c2", "start")
    f.text(180, 322, "eˣ is always above 0", "dg-s")
    f.text(530, 322, "ln x exists only for x > 0", "dg-s")
    return f, FO + "math-notation-sets-functions.html", \
        "The two curves are mirror images across the line y = x, because ln undoes exp."


def plots_act():
    f = Figure("m-activations", 700, 330, "Sigmoid, tanh and ReLU",
               "Three activation functions on x from -4 to 4. Sigmoid rises from 0 to 1 and equals 0.5 at x = 0. "
               "Tanh rises from -1 to 1 and equals 0 at x = 0. ReLU is 0 for negative x and equals x for positive x.")
    a = f.axes((60, 20, 580, 270), (-4, 4), (-1.5, 3))
    a.grid(1)
    a.curve(lambda x: 1 / (1 + math.exp(-x)), -4, 4, "dg-plot")
    a.curve(math.tanh, -4, 4, "dg-plot-2")
    a.curve(lambda x: max(0.0, x), -4, 3, "dg-plot-3")
    a.label((-3.9, 0.35), "sigmoid: 0 to 1", "dg-c1", "start")
    a.label((-3.9, -1.25), "tanh: −1 to 1", "dg-c2", "start")
    a.label((0, 2.6), "ReLU = max(0, x)", "dg-c3", "start", dx=8)
    f.text(350, 322, "All three are applied to each number on its own (element-wise).", "dg-s")
    return f, FO + "math-notation-sets-functions.html", \
        "Sigmoid squashes any number into (0, 1), tanh into (−1, 1). ReLU keeps positive numbers and zeroes the rest."


def compose():
    d = Diagram("m-compose", 760, 150, "A neural network is a composition of functions",
                "The input x goes into layer 1, f1. Its output goes into layer 2, f2. Its output goes into the loss function L, "
                "together with the true label y. The whole chain is L of f2 of f1 of x.")
    d.box("x", 20, 40, 110, 60, "input x", "a vector")
    d.box("f1", 180, 40, 140, 60, "layer 1: f₁", "h = f₁(x)", cls="dg-hl")
    d.box("f2", 370, 40, 140, 60, "layer 2: f₂", "ŷ = f₂(h)", cls="dg-hl")
    d.box("L", 560, 40, 180, 60, "loss L(ŷ, y)", "one number", cls="dg-hl-2")
    d.arrow("x", "f1")
    d.arrow("f1", "f2")
    d.arrow("f2", "L")
    d.note(380, 136, "Whole model: ŷ = (f₂ ∘ f₁)(x) = f₂(f₁(x)). Read ∘ as \"after\".")
    return d, FO + "math-notation-sets-functions.html", \
        "Each box is a function. Feeding one function's output into the next is composition."


# ───────────────────────── Vectors, norms, dot product ─────────────────────────

V = LA + "math-vectors-norms-dot-product.html"


def vec_arrow():
    f = Figure("m-vector", 640, 330, "A vector as an arrow and as a list of numbers",
               "The vector a = (3, 2) drawn from the origin to the point (3, 2). A dashed line shows 3 steps along x, "
               "then 2 steps up along y. The same arrow moved to start at (-3, -1) is the same vector.")
    a = f.axes((40, 20, 560, 280), (-4, 4), (-2, 3))
    a.grid(1)
    a.vec((0, 0), (3, 2), 1)
    a.seg((0, 0), (3, 0), "dg-v0", True)
    a.seg((3, 0), (3, 2), "dg-v0", True)
    a.label((1.5, 0), "3 along x", "dg-s", dy=-8)
    a.label((3, 1), "2 up", "dg-s", "start", dx=8)
    a.label((1.45, 1.35), "a = (3, 2)", "dg-c1", "end", dx=-10)
    a.vec((-3, -1), (0, 1), 2, dash=True)
    a.label((-3, -1), "same vector, moved", "dg-c2", "start", dx=6, dy=18)
    f.text(320, 322, "A vector is a direction and a length. Where it starts does not change it.", "dg-s")
    return f, V, "The numbers in a vector are its steps along each axis."


def vec_add():
    f = Figure("m-vector-add", 640, 330, "Adding vectors tip to tail",
               "a = (3, 1) and b = (1, 2). Put b's tail on a's tip; the sum a + b = (4, 3) runs from the origin to b's new tip. "
               "Doing b first then a gives the same point, which makes a parallelogram.")
    a = f.axes((40, 20, 560, 280), (-1, 5), (-0.5, 3.5))
    a.grid(1)
    a.polygon([(0, 0), (3, 1), (4, 3), (1, 2)], "dg-fill-0")
    a.vec((0, 0), (3, 1), 1)
    a.vec((3, 1), (4, 3), 2, dash=True)
    a.vec((0, 0), (1, 2), 2)
    a.vec((1, 2), (4, 3), 1, dash=True)
    a.vec((0, 0), (4, 3), 3)
    a.label((1.9, 0.3), "a = (3, 1)", "dg-c1", "start")
    a.label((0, 1.5), "b = (1, 2)", "dg-c2", "end", dx=-8)
    a.label((4, 3), "a + b = (4, 3)", "dg-c3", "start", dx=8, dy=4)
    f.text(320, 322, "Add the matching numbers: (3 + 1, 1 + 2) = (4, 3).", "dg-s")
    return f, V, "Tip to tail in either order lands on the same point, so a + b = b + a."


def norm_balls():
    f = Figure("m-norm-balls", 640, 360, "Unit balls of the L1, L2 and L-infinity norms",
               "All points with norm exactly 1. For the L1 norm this is a diamond with corners on the axes. "
               "For the L2 norm it is the unit circle. For the L-infinity norm it is a square with corners at (1, 1) and (-1, -1).")
    a = f.axes((150, 20, 340, 300), (-1.4, 1.4), (-1.25, 1.25))
    a.grid(0.5, ticks=False)
    a.polygon([(1, 1), (-1, 1), (-1, -1), (1, -1)], "dg-fill-3")
    pts = [(math.cos(t * math.pi / 60), math.sin(t * math.pi / 60)) for t in range(121)]
    f.polyline([a.px(*p) for p in pts], "dg-plot-2", guard=False)
    a.polygon([(1, 0), (0, 1), (-1, 0), (0, -1)], "dg-fill-1")
    a.label((0.25, 0.4), "L1", "dg-c1")
    a.label((0.5, 0.97), "L2", "dg-c2", dy=-7)
    a.label((1.04, 1.1), "L∞", "dg-c3", "start")
    a.label((1, 0), "1", "dg-tick", "start", dx=4, dy=14)
    a.label((0, 1), "1", "dg-tick", "end", dx=-6, dy=-4)
    f.text(320, 340, "Each shape is every point at distance 1 from the origin, measured a different way.", "dg-s")
    return f, V, "L1 has sharp corners on the axes, which is why an L1 penalty pushes weights to exactly zero."


def dot_proj():
    f = Figure("m-dot-projection", 640, 340, "Angle between two vectors and the projection of a onto b",
               "a = (2, 3) and b = (4, 0). The angle between them is theta. Dropping a perpendicular from a's tip onto b "
               "meets b at (2, 0). The projection of a onto b is the vector (2, 0), of length 2, which equals a dot b divided by the length of b.")
    a = f.axes((40, 20, 560, 280), (-0.5, 5), (-0.7, 3.5))
    a.grid(1)
    a.vec((0, 0), (2, 3), 1)
    a.vec((0, 0), (4, 0), 2)
    a.seg((2, 3), (2, 0), "dg-v0", True)
    a.vec((0, 0), (2, 0), 3)
    arc = [a.px(0.7 * math.cos(t), 0.7 * math.sin(t)) for t in [i * math.atan2(3, 2) / 20 for i in range(21)]]
    f.polyline(arc, "dg-plot-3", guard=False)
    a.label((0.9, 0.35), "θ", "dg-n", "start")
    a.label((0.9, 1.9), "a = (2, 3)", "dg-c1", "end", dx=-4)
    a.label((4, 0), "b = (4, 0)", "dg-c2", "end", dx=-14, dy=-10)
    a.label((1.0, 0), "proj = (2, 0)", "dg-c3", dy=34)
    a.label((2, 1.5), "right angle", "dg-s", "start", dx=8)
    f.text(320, 330, "a · b = 2·4 + 3·0 = 8,  ‖b‖ = 4,  so the shadow of a on b has length 8 / 4 = 2.", "dg-s")
    return f, V, "The dot product measures how much of a lies along b. Here the shadow of a on b has length 2."


def cos_cases():
    f = Figure("m-cosine-cases", 720, 250, "Three angles, three signs of the dot product",
               "Left: two vectors pointing almost the same way, cosine near 1, dot product positive. "
               "Middle: two vectors at a right angle, cosine 0, dot product 0. Right: two vectors pointing opposite ways, cosine -1, dot product negative.")
    cases = [("same way: a · b > 0", (2, 1), (2, 2), "cos θ ≈ 0.95"),
             ("right angle: a · b = 0", (2, 1), (-1, 2), "cos θ = 0"),
             ("opposite: a · b < 0", (2, 1), (-2, -1), "cos θ = −1")]
    for i, (t, va, vb, c) in enumerate(cases):
        x0 = 20 + i * 235
        a = f.axes((x0, 40, 210, 160), (-2.6, 2.6), (-2.2, 2.4))
        a.grid(1, ticks=False)
        a.vec((0, 0), va, 1)
        a.vec((0, 0), vb, 2)
        f.text(x0 + 105, 26, t, "dg-n")
        f.text(x0 + 105, 226, c, "dg-s")
    return f, V, "The sign of a · b tells you whether two vectors agree, are unrelated, or disagree."


# ───────────────────────── Matrices and linear maps ─────────────────────────

M = LA + "math-matrices-linear-maps.html"


def matmul_shapes():
    f = Figure("m-matmul-shapes", 720, 290, "Shapes in matrix multiplication",
               "A is 3 by 4, B is 4 by 2, and the product C = AB is 3 by 2. The inner sizes, 4 and 4, must match and disappear. "
               "Entry C at row 2, column 1 is the dot product of row 2 of A with column 1 of B.")
    cell = 34
    ax, ay = 30, 70
    f.rect(ax, ay, 4 * cell, 3 * cell, "dg-fill-0")
    f.rect(ax, ay + cell, 4 * cell, cell, "dg-fill-1", rx=2)
    bx, by = 250, 36
    f.rect(bx, by, 2 * cell, 4 * cell, "dg-fill-0")
    f.rect(bx, by, cell, 4 * cell, "dg-fill-2", rx=2)
    cx, cy = 470, 70
    f.rect(cx, cy, 2 * cell, 3 * cell, "dg-fill-0")
    f.rect(cx, cy + cell, cell, cell, "dg-fill-3", rx=2)
    f.text(ax + 2 * cell, ay - 14, "A: 3 × 4", "dg-t")
    f.text(bx + cell, by + 4 * cell + 22, "B: 4 × 2", "dg-t")
    f.text(cx + cell, cy - 14, "C = AB: 3 × 2", "dg-t")
    f.text(210, ay + 1.5 * cell + 6, "×", "dg-t", px=18)
    f.text(400, ay + 1.5 * cell + 6, "=", "dg-t", px=18)
    f.text(ax + 2 * cell, ay + 3 * cell + 24, "row 2 of A", "dg-c1")
    f.text(bx + 0.5 * cell, by + 4 * cell + 44, "column 1 of B", "dg-c2")
    f.text(cx + 0.5 * cell, cy + 3 * cell + 24, "entry C₂₁", "dg-c3", anchor="start")
    f.text(360, 250, "(3 × 4) times (4 × 2): the inner 4s must match and vanish, the outer 3 and 2 stay.", "dg-s")
    f.text(360, 274, "C₂₁ = (row 2 of A) · (column 1 of B), a dot product of two length-4 vectors.", "dg-s")
    return f, M, "Each entry of the product is one dot product: a row of the left matrix with a column of the right one."


def lin_map():
    f = Figure("m-linear-map", 720, 330, "A matrix moves the whole grid",
               "Left: the unit square with basis vectors e1 = (1, 0) and e2 = (0, 1). Right: after the matrix A with columns (2, 0) and (1, 1), "
               "e1 goes to (2, 0), e2 goes to (1, 1), and the square becomes a parallelogram of area 2.")
    a = f.axes((30, 40, 300, 240), (-1, 3.2), (-0.8, 2.4))
    a.grid(1)
    a.polygon([(0, 0), (1, 0), (1, 1), (0, 1)], "dg-fill-0")
    a.vec((0, 0), (1, 0), 1)
    a.vec((0, 0), (0, 1), 2)
    a.label((1, 0), "e₁ = (1, 0)", "dg-c1", "start", dx=4, dy=-8)
    a.label((0, 1), "e₂ = (0, 1)", "dg-c2", "start", dx=6, dy=-8)
    f.text(180, 26, "before", "dg-t")
    b = f.axes((390, 40, 300, 240), (-1, 3.2), (-0.8, 2.4))
    b.grid(1)
    b.polygon([(0, 0), (2, 0), (3, 1), (1, 1)], "dg-fill-3")
    b.vec((0, 0), (2, 0), 1)
    b.vec((0, 0), (1, 1), 2)
    b.label((2, 0), "Ae₁ = (2, 0)", "dg-c1", "middle", dy=36)
    b.label((1, 1), "Ae₂ = (1, 1)", "dg-c2", "start", dx=4, dy=-10)
    f.text(540, 26, "after A = [2 1; 0 1]", "dg-t")
    f.text(360, 318, "The columns of A are where e₁ and e₂ land. Area 1 becomes area 2 = det A.", "dg-s")
    return f, M, "A linear map is fully decided by where it sends the basis vectors, and those images are the columns of its matrix."


def rotation():
    f = Figure("m-rotation", 640, 340, "Rotating the basis vectors by an angle theta",
               "e1 = (1, 0) rotates to (cos theta, sin theta). e2 = (0, 1) rotates to (-sin theta, cos theta). "
               "These two images are the columns of the rotation matrix. The picture uses theta = 30 degrees.")
    a = f.axes((140, 20, 360, 300), (-1.3, 1.5), (-0.4, 1.4))
    a.grid(0.5, ticks=False)
    th = math.radians(30)
    c, s = math.cos(th), math.sin(th)
    a.vec((0, 0), (1, 0), 0, dash=True)
    a.vec((0, 0), (0, 1), 0, dash=True)
    a.vec((0, 0), (c, s), 1)
    a.vec((0, 0), (-s, c), 2)
    a.label((1, 0), "e₁", "dg-n", "start", dx=6, dy=14)
    a.label((0, 1), "e₂", "dg-n", "start", dx=6, dy=-6)
    a.label((c, s), "(cos θ, sin θ)", "dg-c1", "start", dx=6, dy=-2)
    a.label((-s, c), "(−sin θ, cos θ)", "dg-c2", "end", dx=-4, dy=-6)
    arc = [a.px(0.35 * math.cos(t), 0.35 * math.sin(t)) for t in [i * th / 12 for i in range(13)]]
    f.polyline(arc, "dg-plot-3", guard=False)
    a.label((0.42, 0.1), "θ", "dg-n", "start")
    f.text(320, 332, "θ = 30°: cos θ ≈ 0.866, sin θ = 0.5", "dg-s")
    return f, M, "Each basis vector turns by θ. Their new positions are the two columns of the rotation matrix."


def order_matters():
    f = Figure("m-order", 720, 330, "Order matters: rotate then shear is not shear then rotate",
               "The unit square under two compositions. Left: first rotate by 90 degrees, then shear; the square lands on the parallelogram with corners (0,0), (1,1), (0,1), (-1,0). "
               "Right: first shear, then rotate by 90 degrees; it lands on the parallelogram with corners (0,0), (0,1), (-1,2), (-1,1). Different shapes, so SR is not RS.")
    R = ((0, -1), (1, 0))
    S = ((1, 1), (0, 1))

    def mul(A, B):
        return tuple(tuple(sum(A[i][k] * B[k][j] for k in range(2)) for j in range(2)) for i in range(2))

    def app(A, p):
        return (A[0][0] * p[0] + A[0][1] * p[1], A[1][0] * p[0] + A[1][1] * p[1])
    sq = [(0, 0), (1, 0), (1, 1), (0, 1)]
    for i, (Mx, title, cls) in enumerate(((mul(S, R), "rotate, then shear: S R", "dg-fill-1"),
                                           (mul(R, S), "shear, then rotate: R S", "dg-fill-2"))):
        a = f.axes((30 + i * 360, 40, 300, 240), (-1.8, 1.8), (-0.6, 2.4))
        a.grid(1)
        a.polygon(sq, "dg-fill-0")
        a.polygon([app(Mx, p) for p in sq], cls)
        f.text(180 + i * 360, 26, title, "dg-t")
    f.text(360, 318, "Grey: the unit square before. Color: after both steps. Matrix products are not commutative.", "dg-s")
    return f, M, "Applying the same two maps in a different order gives a different result, so SR and RS are different matrices."


# ───────────────────────── Linear algebra: span, basis and rank ─────────────────────────
SB = LA + "math-span-basis-rank.html"


def span_cases():
    f = Figure("m-span", 720, 330, "The span of one vector, two independent vectors, and two dependent vectors",
               "Left: the span of v = (2, 1) is the whole line through the origin along v; 2v and -1v lie on it. "
               "Middle: u = (1, 2) and v = (3, 1) point in different directions, so their span is the whole plane; "
               "for example w = (5, 5) = 2u + 1v. Right: u = (1, 2) and 2u = (2, 4) point along the same line, so together they still span only that line.")
    # left: one vector
    a = f.axes((20, 50, 210, 220), (-2.5, 2.5), (-1.5, 2.5))
    a.grid(1, ticks=False)
    a.seg((-2.5, -1.25), (2.5, 1.25), "dg-v0", True)
    a.vec((0, 0), (2, 1), 1)
    a.dot((-1, -0.5), "dg-dot-1")
    a.label((2, 1), "v", "dg-c1", "end", dx=-6, dy=-8)
    a.label((-1, -0.5), "−1·v", "dg-n", "start", dx=6, dy=16)
    f.text(125, 30, "span{v}: a line", "dg-t")
    # middle: two independent vectors reach (5, 5)
    b = f.axes((255, 50, 210, 220), (-0.5, 6), (-0.5, 6))
    b.grid(1, ticks=False)
    b.polygon([(0, 0), (2, 4), (5, 5), (3, 1)], "dg-fill-0")
    b.vec((0, 0), (1, 2), 1)
    b.vec((1, 2), (2, 4), 1, dash=True)
    b.vec((2, 4), (5, 5), 2, dash=True)
    b.vec((0, 0), (3, 1), 2)
    b.vec((0, 0), (5, 5), 3)
    b.label((1, 2), "u", "dg-c1", "end", dx=-6)
    b.label((3, 1), "v", "dg-c2", "start", dx=6, dy=4)
    b.label((5, 5), "w = 2u + v", "dg-c3", "end", dx=-4, dy=-10)
    f.text(360, 30, "span{u, v}: the plane", "dg-t")
    # right: two dependent vectors
    c = f.axes((490, 50, 210, 220), (-2.5, 2.5), (-1.5, 4.5))
    c.grid(1, ticks=False)
    c.seg((-0.75, -1.5), (2.25, 4.5), "dg-v0", True)
    c.vec((0, 0), (2, 4), 2, guard=True)
    c.vec((0, 0), (1, 2), 1)
    c.label((1, 2), "u", "dg-c1", "start", dx=8, dy=6)
    c.label((2, 4), "2u", "dg-c2", "start", dx=8, dy=6)
    f.text(595, 30, "span{u, 2u}: still a line", "dg-t")
    f.text(360, 300, "Dashed line: every multiple of the vector. Two vectors that point different ways reach every point.", "dg-s")
    f.text(360, 322, "A second vector that is a multiple of the first adds nothing new: the span stays a line.", "dg-s")
    return f, SB, "One vector spans a line. Two independent vectors span the plane. A dependent second vector adds no new direction."


def col_null():
    f = Figure("m-col-null", 720, 340, "Column space and null space of a rank-1 matrix",
               "The matrix A with rows (1, 2) and (2, 4) has rank 1. Left, the input plane: the null space is the line through (-2, 1); "
               "every input on it is sent to (0, 0). The inputs p = (1, 0) and q = (-1, 1) differ by (-2, 1). "
               "Right, the output plane: every output lies on the column space, the line through (1, 2). Both p and q land on the same point (1, 2).")
    a = f.axes((30, 50, 300, 240), (-2.5, 2.5), (-1.5, 2.5))
    a.grid(1)
    a.seg((-2.5, 1.25), (2.5, -1.25), "dg-v0", True)
    a.vec((0, 0), (-2, 1), 3)
    a.dot((1, 0), "dg-dot-1")
    a.dot((-1, 1), "dg-dot-1")
    a.label((-2, 1), "(−2, 1)", "dg-c3", "middle", dy=28)
    a.label((1, 0), "p = (1, 0)", "dg-c1", "start", dx=6, dy=-8)
    a.label((-1, 1), "q = (−1, 1)", "dg-c1", "middle", dy=-12)
    a.label((0.2, -1.15), "null space", "dg-c3", "start")
    f.text(180, 30, "input: A sends this line to 0", "dg-t")
    b = f.axes((390, 50, 300, 240), (-1.2, 2.6), (-0.6, 2.6))
    b.grid(1)
    b.seg((-0.3, -0.6), (1.3, 2.6), "dg-v0", True)
    b.vec((0, 0), (1, 2), 1)
    b.dot((1, 2), "dg-dot-2")
    b.label((1, 2), "Ap = Aq = (1, 2)", "dg-c1", "start", dx=10, dy=4)
    b.label((0.8, 0.5), "column space", "dg-c2", "start")
    f.text(540, 30, "output: everything lands on a line", "dg-t")
    f.text(360, 318, "A = [1 2; 2 4]. Rank 1: outputs fill a line. Null space: a line. 1 + 1 = 2 input dimensions.", "dg-s")
    return f, SB, "A rank-1 matrix squashes the plane onto a line. Inputs that differ by a null-space vector land on the same output."


# ───────────────────────── Linear algebra: linear systems ─────────────────────────
LS = LA + "math-linear-systems.html"


def row_col():
    f = Figure("m-row-column", 720, 340, "The row picture and the column picture of one system",
               "The system x + 2y = 5 and 3x - y = 1. Left, the row picture: each equation is a line, and the two lines cross at (1, 2), the solution. "
               "Right, the column picture: the columns (1, 3) and (2, -1) are combined with weights x = 1 and y = 2, and 1 times (1, 3) plus 2 times (2, -1) lands exactly on b = (5, 1).")
    a = f.axes((30, 50, 300, 240), (-0.5, 4), (-0.8, 4))
    a.grid(1)
    a.curve(lambda x: (5 - x) / 2, -0.5, 4, "dg-plot")
    a.curve(lambda x: 3 * x - 1, -0.5, 4, "dg-plot-2")
    a.dot((1, 2), "dg-dot")
    a.label((1, 2), "(1, 2)", "dg-n", "start", dx=12, dy=-4)
    a.label((3.3, 1.55), "x + 2y = 5", "dg-c1", "middle")
    a.label((1.62, 3.6), "3x − y = 1", "dg-c2", "start", dx=10)
    f.text(180, 30, "rows: two lines meet", "dg-t")
    b = f.axes((390, 50, 300, 240), (-0.5, 5.5), (-1.5, 3.5))
    b.grid(1)
    b.vec((0, 0), (1, 3), 1)
    b.vec((1, 3), (3, 2), 2, dash=True)
    b.vec((3, 2), (5, 1), 2, dash=True)
    b.vec((0, 0), (2, -1), 2)
    b.vec((0, 0), (5, 1), 3)
    b.label((1, 3), "col 1 = (1, 3)", "dg-c1", "start", dx=8, dy=-4)
    b.label((2, -1), "col 2 = (2, −1)", "dg-c2", "start", dx=8, dy=6)
    b.label((5, 1), "b = (5, 1)", "dg-c3", "end", dx=-2, dy=34)
    f.text(540, 30, "columns: 1·col 1 + 2·col 2 = b", "dg-t")
    f.text(360, 318, "Same answer, two views: x = 1, y = 2 is where the lines cross and the mix of columns that makes b.", "dg-s")
    return f, LS, "Rows: each equation is a line and the solution is where they cross. Columns: the solution is the recipe that mixes the columns into b."


def three_cases():
    f = Figure("m-three-cases", 720, 320, "A linear system has one solution, no solution, or infinitely many",
               "Left: x + y = 2 and x - y = 0 cross at one point, (1, 1). Middle: x + y = 2 and x + y = 4 are parallel and never meet: no solution. "
               "Right: x + y = 2 and 2x + 2y = 4 are the same line: every point on it is a solution.")
    panels = [
        ("one solution", [(lambda x: 2 - x, "dg-plot"), (lambda x: x, "dg-plot-2")], (1, 1)),
        ("no solution", [(lambda x: 2 - x, "dg-plot"), (lambda x: 4 - x, "dg-plot-2")], None),
        ("infinitely many", [(lambda x: 2 - x, "dg-plot-2")], None),
    ]
    for i, (title, lines, pt) in enumerate(panels):
        x0 = 20 + i * 235
        a = f.axes((x0, 50, 210, 210), (-1, 4.5), (-1, 4.5))
        a.grid(1, ticks=False)
        for fn, cls in lines:
            a.curve(fn, -1, 4.5, cls)
        if pt:
            a.dot(pt, "dg-dot")
            a.label(pt, "(1, 1)", "dg-n", "start", dx=14, dy=4)
        f.text(x0 + 105, 30, title, "dg-t")
    f.text(125, 284, "x + y = 2,  x − y = 0", "dg-s")
    f.text(360, 284, "x + y = 2,  x + y = 4", "dg-s")
    f.text(595, 284, "x + y = 2,  2x + 2y = 4", "dg-s")
    f.text(360, 310, "Lines cross once, never, or lie on top of each other. Elimination tells you which, in any number of dimensions.", "dg-s")
    return f, LS, "Two lines in a plane meet once, never (parallel), or everywhere (the same line). The same three cases hold for any linear system."


# ───────────────────────── Linear algebra: inverse and determinant ─────────────────────────
ID = LA + "math-inverse-determinant.html"


def det_area():
    f = Figure("m-det-area", 720, 340, "The determinant is the area of the parallelogram made by the columns",
               "Left: the columns (3, 1) and (1, 2) span a parallelogram. Right: the same parallelogram inside its 4 by 3 bounding box. "
               "The box has area 12. Removing two triangles of area 1.5, two triangles of area 1 and two rectangles of area 1 leaves 12 - 3 - 2 - 2 = 5, "
               "which equals ad - bc = 3 times 2 minus 1 times 1.")
    a = f.axes((30, 50, 300, 240), (-0.5, 4.5), (-0.5, 3.5))
    a.grid(1)
    a.polygon([(0, 0), (3, 1), (4, 3), (1, 2)], "dg-fill-3")
    a.vec((0, 0), (3, 1), 1)
    a.vec((0, 0), (1, 2), 2)
    a.label((3, 1), "(3, 1)", "dg-c1", "start", dx=6, dy=10)
    a.label((1, 2), "(1, 2)", "dg-c2", "end", dx=-6, dy=-4)
    a.label((2, 1.5), "area 5", "dg-n")
    f.text(180, 30, "columns (3, 1) and (1, 2)", "dg-t")
    b = f.axes((390, 50, 300, 240), (-0.5, 4.5), (-0.5, 3.5))
    b.grid(1)
    b.polygon([(0, 0), (4, 0), (4, 3), (0, 3)], "dg-fill-0")
    b.polygon([(0, 0), (3, 1), (4, 3), (1, 2)], "dg-fill-3")
    b.seg((0, 0), (3, 1), "dg-v1", False)
    b.seg((3, 1), (4, 3), "dg-v2", False)
    b.seg((4, 3), (1, 2), "dg-v1", False)
    b.seg((1, 2), (0, 0), "dg-v2", False)
    b.label((2, 0.3), "1.5", "dg-n")
    b.label((2, 2.7), "1.5", "dg-n")
    b.label((0.3, 1.2), "1", "dg-n")
    b.label((3.7, 1.8), "1", "dg-n")
    b.label((3.5, 0.45), "1", "dg-n")
    b.label((0.5, 2.55), "1", "dg-n")
    f.text(540, 30, "box 4 × 3 = 12, minus the corners", "dg-t")
    f.text(360, 318, "12 − 2(1.5) − 2(1) − 2(1) = 5 = 3·2 − 1·1 = ad − bc", "dg-s")
    return f, ID, "Cut the corner pieces off the bounding box and the area left is exactly ad − bc."


def det_cases():
    f = Figure("m-det-cases", 720, 330, "What the determinant says: scale, flip or squash",
               "Three images of the unit square. Left: A = [2 0; 0 1.5] stretches it into a 2 by 1.5 rectangle, determinant 3. "
               "Middle: the mirror [0 1; 1 0] swaps the axes; area stays 1 but the order of the two edges flips, determinant -1. "
               "Right: [1 2; 0.5 1] squashes the square onto a line segment, determinant 0, so no inverse exists.")
    sq = [(0, 0), (1, 0), (1, 1), (0, 1)]
    cases = [
        ("det = 3: areas × 3", ((2, 0), (0, 1.5)), "dg-fill-1"),
        ("det = −1: flipped", ((0, 1), (1, 0)), "dg-fill-2"),
        ("det = 0: squashed", ((1, 2), (0.5, 1)), "dg-fill-3"),
    ]
    for i, (title, A, cls) in enumerate(cases):
        x0 = 20 + i * 235
        a = f.axes((x0, 50, 210, 210), (-0.6, 3.2), (-0.6, 3.2))
        a.grid(1, ticks=False)
        a.polygon(sq, "dg-fill-0")
        img = [(A[0][0] * x + A[0][1] * y, A[1][0] * x + A[1][1] * y) for x, y in sq]
        c1 = (A[0][0], A[1][0])
        c2 = (A[0][1], A[1][1])
        if i < 2:
            a.polygon(img, cls)
            a.vec((0, 0), c1, 1)
            a.vec((0, 0), c2, 2)
        else:
            a.seg((0, 0), (3, 1.5), "dg-v3", False)
            a.vec((0, 0), c2, 2)
            a.vec((0, 0), c1, 1)
        f.text(x0 + 105, 30, title, "dg-t")
    f.text(125, 284, "columns (2, 0) and (0, 1.5)", "dg-s")
    f.text(360, 284, "columns (0, 1) and (1, 0)", "dg-s")
    f.text(595, 284, "columns (1, 0.5) and (2, 1)", "dg-s")
    f.text(360, 312, "Grey: the unit square. Color: where it goes. Arrow 1 is column 1, arrow 2 is column 2.", "dg-s")
    return f, ID, "The size of the determinant is the area scale. A negative sign means the plane was flipped. Zero means it was squashed flat."


# ───────────────────────── Orthogonality, projections and least squares ─────────────────────────
OP = LA + "math-orthogonality-projections.html"


def right_angle(f, corner, u, v, size=12):
    """Draw a small right-angle mark at pixel point corner, between pixel directions u and v."""
    def unit(d):
        n = math.hypot(*d)
        return (d[0] / n, d[1] / n)
    u, v = unit(u), unit(v)
    p1 = (corner[0] + u[0] * size, corner[1] + u[1] * size)
    p2 = (p1[0] + v[0] * size, p1[1] + v[1] * size)
    p3 = (corner[0] + v[0] * size, corner[1] + v[1] * size)
    f.polyline([p1, p2, p3], "dg-plot-3", guard=False)


def proj_line():
    f = Figure("m-proj-line", 640, 360, "Projecting b onto the line through a",
               "a = (2, 1) sets the direction of a dashed line through the origin. b = (1, 3). The closest point of the line to b is "
               "p = (2, 1). The error e = b - p = (-1, 2) is drawn dashed from p to b and meets the line at a right angle.")
    a = f.axes((127, 20, 386, 290), (-1.3, 4.3), (-0.6, 3.6))
    a.grid(1)
    a.seg((-1.2, -0.6), (4.3, 2.15), "dg-v0", True)
    a.vec((0, 0), (1, 3), 1)
    a.vec((0, 0), (2, 1), 3)
    a.seg((2, 1), (1, 3), "dg-v2", True)
    right_angle(f, a.px(2, 1), (a.px(1.5, 0.75)[0] - a.px(2, 1)[0], a.px(1.5, 0.75)[1] - a.px(2, 1)[1]),
                (a.px(1.8, 1.4)[0] - a.px(2, 1)[0], a.px(1.8, 1.4)[1] - a.px(2, 1)[1]), 16)
    a.label((1, 3), "b = (1, 3)", "dg-c1", "start", dx=10, dy=-6)
    a.label((2, 1), "p = (2, 1)", "dg-c3", "start", dx=10, dy=18)
    a.label((1.5, 2), "e = (−1, 2)", "dg-c2", "start", dx=10)
    a.label((3.0, 1.5), "line through a", "dg-s", "start", dx=6, dy=22)
    f.text(320, 350, "a · b = 5 and a · a = 5, so p = (5 / 5) a = (2, 1). Check: e · a = −2 + 2 = 0.", "dg-s")
    return f, OP, "The closest point is where the error meets the line at a right angle."


def ls_geometry():
    f = Figure("m-ls-geometry", 680, 340, "Least squares projects y onto the column space of X",
               "A tilted plane stands for the column space of X: every possible prediction Xw. The target y sticks out of the plane. "
               "Its projection p = Xw-hat lies in the plane, directly below y. The residual e = y - p goes straight up from the plane "
               "at a right angle, so it is perpendicular to both columns x1 and x2.")
    plane = [(60, 270), (430, 270), (620, 170), (250, 170)]
    f.polygon(plane, "dg-fill-1")
    O = (170, 245)
    x1 = (330, 255)
    x2 = (212, 182)
    P = (420, 215)
    Y = (420, 60)
    f.arrow(O, x1, 1)
    f.arrow(O, x2, 1)
    f.arrow(O, Y, 2)
    f.arrow(O, P, 3)
    f.line(P, Y, "dg-v0", dash=True)
    right_angle(f, P, (O[0] - P[0], O[1] - P[1]), (0, -1), 11)
    f.dot(O, "dg-dot", 3)
    f.text(160, 236, "0", "dg-n", "end")
    f.text(338, 262, "x₁", "dg-c1", "start")
    f.text(204, 180, "x₂", "dg-c1", "end")
    f.text(432, 64, "y (the targets)", "dg-c2", "start")
    f.text(432, 140, "e = y − p", "dg-n", "start")
    f.text(432, 214, "p = Xŵ", "dg-c3", "start")
    f.text(520, 258, "column space of X", "dg-s")
    f.text(340, 318, "Every prediction Xw lies in the plane. The closest one to y is straight below it.", "dg-s")
    return f, OP, "Least squares drops a perpendicular from y to the plane of possible predictions."


def ls_fit():
    f = Figure("m-ls-fit", 640, 340, "The least-squares line through three points",
               "Points (0, 1), (1, 3) and (2, 4) with the fitted line y = 7/6 + 1.5x. Vertical dashed segments show the residuals: "
               "-1/6 at x = 0, +1/3 at x = 1 and -1/6 at x = 2. They add up to zero.")
    a = f.axes((60, 20, 520, 270), (-0.5, 2.6), (-0.4, 5))
    a.grid(1, ticks=False)
    for k in (1, 2):
        X, Y = a.px(k, 0)
        f.text(X, Y + 14, str(k), "dg-tick", check=False, tick=True)
    for k in (2, 3, 4, 5):
        X, Y = a.px(0, k)
        f.text(X - 6, Y + 4, str(k), "dg-tick", anchor="end", check=False, tick=True)
    a.curve(lambda x: 7 / 6 + 1.5 * x, -0.4, 2.55, "dg-plot")
    pts = [(0, 1), (1, 3), (2, 4)]
    for (x, y) in pts:
        a.seg((x, y), (x, 7 / 6 + 1.5 * x), "dg-v2", True)
        a.dot((x, y), "dg-dot-1")
    a.label((0, 1), "(0, 1)", "dg-c1", "start", dx=10, dy=18)
    a.label((1, 3), "(1, 3)", "dg-c1", "middle", dy=-12)
    a.label((2, 4), "(2, 4)", "dg-c1", "start", dx=10, dy=24)
    a.label((0, 1.08), "−1/6", "dg-c2", "end", dx=-10, dy=-12)
    a.label((1, 2.83), "+1/3", "dg-c2", "end", dx=-8, dy=4)
    a.label((2, 4.08), "−1/6", "dg-c2", "start", dx=8, dy=6)
    a.label((2.35, 4.7), "y = 7/6 + 1.5x", "dg-n", "end", dx=-28, dy=-6)
    f.text(320, 330, "Residuals −1/6 + 1/3 − 1/6 = 0: the error is perpendicular to the column of 1s.", "dg-s")
    return f, OP, "The same fit seen as data: the dashed residuals are the entries of e."


def gram_schmidt_fig():
    f = Figure("m-gram-schmidt", 640, 340, "One Gram-Schmidt step in the plane",
               "a1 = (3, 1) and a2 = (1, 2). The projection of a2 onto a1 is (1.5, 0.5). Subtracting it from a2 leaves "
               "v2 = (-0.5, 1.5), which is perpendicular to a1. Dividing a1 and v2 by their lengths gives the orthonormal pair q1, q2.")
    a = f.axes((74, 20, 492, 280), (-1.5, 3.6), (-0.5, 2.4))
    a.grid(1)
    a.vec((0, 0), (3, 1), 1)
    a.vec((0, 0), (1, 2), 2)
    a.vec((0, 0), (1.5, 0.5), 3)
    a.seg((1.5, 0.5), (1, 2), "dg-v0", True)
    a.vec((0, 0), (-0.5, 1.5), 3)
    right_angle(f, a.px(0, 0), (a.px(1, 1 / 3)[0] - a.px(0, 0)[0], a.px(1, 1 / 3)[1] - a.px(0, 0)[1]),
                (a.px(-0.2, 0.6)[0] - a.px(0, 0)[0], a.px(-0.2, 0.6)[1] - a.px(0, 0)[1]), 18)
    a.label((3, 1), "a₁ = (3, 1)", "dg-c1", "end", dx=-4, dy=-14)
    a.label((1, 2), "a₂ = (1, 2)", "dg-c2", "start", dx=8, dy=2)
    a.label((1.5, 0.5), "projection (1.5, 0.5)", "dg-c3", "start", dx=6, dy=26)
    a.label((-0.5, 1.5), "v₂ = a₂ − projection", "dg-c3", "end", dx=-8, dy=-6)
    f.text(320, 330, "v₂ = (−0.5, 1.5) and v₂ · a₁ = −1.5 + 1.5 = 0. Then q₁ = a₁ / ‖a₁‖, q₂ = v₂ / ‖v₂‖.", "dg-s")
    return f, OP, "Subtract the part of a₂ that lies along a₁. What is left is perpendicular to a₁."


# ───────────────────────── Eigenvalues and eigenvectors ─────────────────────────
EV = LA + "math-eigenvalues-eigenvectors.html"


def eigen_idea():
    f = Figure("m-eigen-idea", 680, 440, "Most vectors turn; eigenvectors only stretch",
               "The matrix A = [2 1; 1 2] applied to three vectors. (1, 0) goes to (2, 1): it turned. (1, 1) goes to (3, 3): "
               "same direction, 3 times longer, eigenvalue 3. (1, -1) goes to (1, -1): unchanged, eigenvalue 1. "
               "Dashed arrows are inputs, solid arrows are outputs.")
    a = f.axes((40, 20, 400, 380), (-1.6, 3.6), (-1.6, 3.4))
    a.grid(1)
    a.seg((-1.5, -1.5), (3, 3), "dg-v0", True)
    a.seg((-1.5, 1.5), (1, -1), "dg-v0", True)
    a.vec((0, 0), (3, 3), 1)
    a.vec((0, 0), (1, 1), 1, dash=True)
    a.vec((0, 0), (2, 1), 3)
    a.vec((0, 0), (1, 0), 3, dash=True)
    a.vec((0, 0), (1, -1), 2)
    a.label((3, 3), "A(1, 1) = (3, 3): λ = 3", "dg-c1", "start", dx=14, dy=6)
    a.label((2, 1), "A(1, 0) = (2, 1): turned", "dg-c3", "start", dx=10, dy=6)
    a.label((1, 0), "(1, 0)", "dg-c3", "middle", dy=34)
    a.label((1, -1), "A(1, −1) = (1, −1): λ = 1", "dg-c2", "start", dx=12, dy=8)
    f.text(340, 432, "Dashed: inputs. Solid: outputs. On the two grey eigen-lines the output stays on the line.", "dg-s")
    return f, EV, "Along an eigenvector the matrix is just multiplication by a number, the eigenvalue."


def eigen_cases():
    f = Figure("m-eigen-cases", 720, 330, "Two eigen-lines, one, or none",
               "Left: the symmetric matrix [2 1; 1 2] turns the unit circle into an ellipse whose axes are its two perpendicular "
               "eigen-lines, eigenvalues 3 and 1. Middle: the shear [1 1; 0 1] has a single eigen-line, the x-axis, eigenvalue 1 twice. "
               "Right: a 90 degree rotation moves every vector off its line, so it has no real eigenvector; its eigenvalues are i and -i.")
    circ = [(math.cos(t * math.pi / 40), math.sin(t * math.pi / 40)) for t in range(81)]
    mats = [("[2 1; 1 2]: two lines", ((2, 1), (1, 2)), "λ = 3 and λ = 1, perpendicular"),
            ("[1 1; 0 1]: one line", ((1, 1), (0, 1)), "λ = 1 twice, only the x-axis"),
            ("rotate 90°: no line", ((0, -1), (1, 0)), "λ = ±i, every vector turns")]
    for i, (t, M, cap) in enumerate(mats):
        x0 = 20 + i * 235
        a = f.axes((x0, 46, 210, 210), (-3.2, 3.2), (-3.2, 3.2))
        a.grid(1, ticks=False)
        f.polyline([a.px(*p) for p in circ], "dg-plot-2", guard=False)
        img = [(M[0][0] * x + M[0][1] * y, M[1][0] * x + M[1][1] * y) for x, y in circ]
        f.polyline([a.px(*p) for p in img], "dg-plot", guard=False)
        if i == 0:
            a.seg((-2.8, -2.8), (2.8, 2.8), "dg-v1", True)
            a.seg((-2.2, 2.2), (2.2, -2.2), "dg-v3", True)
        elif i == 1:
            a.seg((-3.1, 0), (3.1, 0), "dg-v1", True)
        else:
            a.vec((0, 0), (1.8, 0), 1, dash=True)
            a.vec((0, 0), (0, 1.8), 3)
        f.text(x0 + 105, 30, t, "dg-t")
        f.text(x0 + 105, 280, cap, "dg-s")
    f.text(360, 314, "Circle: unit vectors. Oval: where they go. Dashed lines: eigen-lines. Right: an input (dashed), its output.", "dg-s")
    return f, EV, "Symmetric matrices always have perpendicular eigen-lines. Shears can lose one. Rotations have none in the real plane."


def power_iter_fig():
    f = Figure("m-power-iteration", 640, 360, "Power iteration turns any start toward the top eigenvector",
               "Unit vectors for the iterates of A = [2 1; 1 2] starting from (1, 0): angles to the eigenvector (1, 1) of 45, 18.4, 6.3 and 2.1 degrees. "
               "Each step cuts the angle by about a factor of 3, the ratio of the eigenvalues 3 and 1.")
    a = f.axes((150, 20, 340, 300), (-0.35, 1.35), (-0.35, 1.15))
    a.grid(0.5, ticks=False)
    arc = [(math.cos(t * math.pi / 80), math.sin(t * math.pi / 80)) for t in range(41)]
    f.polyline([a.px(*p) for p in arc], "dg-plot-2", guard=False)
    a.seg((0, 0), (1.05, 1.05), "dg-v1", True)
    its = [(1, 0), (2, 1), (5, 4), (14, 13)]
    cols = [0, 3, 3, 3]
    for k, (x, y) in enumerate(its):
        n = math.hypot(x, y)
        a.vec((0, 0), (x / n, y / n), cols[k], dash=(k == 0))
    a.label((1, 0), "x₀ = (1, 0)", "dg-n", "start", dx=8, dy=-8)
    a.label((2 / math.sqrt(5), 1 / math.sqrt(5)), "x₁ ∝ (2, 1)", "dg-c3", "start", dx=10, dy=6)
    a.label((5 / math.sqrt(41), 4 / math.sqrt(41)), "x₂ ∝ (5, 4)", "dg-c3", "start", dx=12, dy=8)
    a.label((0.95, 1.0), "eigenvector (1, 1)", "dg-c1", "end", dx=-16)
    f.text(320, 346, "Angle to (1, 1): 45° → 18.4° → 6.3° → 2.1°. Each step divides it by about λ₁ / λ₂ = 3.", "dg-s")
    return f, EV, "Repeated multiplication favors the largest eigenvalue, so the direction lines up with its eigenvector."


# ───────────────────────── Symmetric and positive definite matrices ─────────────────────────
PD = LA + "math-symmetric-positive-definite.html"


def clipped_polylines(f, a, pts, cls="dg-plot"):
    """Draw a parametric curve, split where it leaves the axes' range."""
    run = []
    for x, y in pts:
        if a.xr[0] <= x <= a.xr[1] and a.yr[0] <= y <= a.yr[1]:
            run.append(a.px(x, y))
        else:
            if len(run) > 1:
                f.polyline(run, cls, guard=False)
            run = []
    if len(run) > 1:
        f.polyline(run, cls, guard=False)


def quad_forms():
    f = Figure("m-quad-forms", 720, 320, "Three shapes of a quadratic form, seen from above",
               "Contour lines of three quadratic forms. Left: 2x² + 2xy + 2y² is positive definite; its contours are ellipses around one lowest point, a bowl. "
               "Middle: x² + 4xy + y² is indefinite; its contours are hyperbolas, a saddle that goes up along (1, 1) and down along (1, −1). "
               "Right: (x + y)² is positive semidefinite; its contours are parallel lines, a valley with a flat floor along y = −x.")
    r2 = 1 / math.sqrt(2)
    q1, q2 = (r2, r2), (r2, -r2)
    T = [i * math.pi / 60 for i in range(121)]
    panels = [("PD: a bowl", "2x² + 2xy + 2y², λ = 3 and 1"),
              ("indefinite: a saddle", "x² + 4xy + y², λ = 3 and −1"),
              ("PSD: a valley", "(x + y)², λ = 2 and 0")]
    for i, (title, cap) in enumerate(panels):
        x0 = 20 + i * 235
        a = f.axes((x0, 46, 210, 210), (-2.6, 2.6), (-2.6, 2.6))
        a.grid(1, ticks=False)
        if i == 0:
            for c in (0.5, 2, 4.5, 8):
                pts = [(math.sqrt(c / 3) * math.cos(t) * q1[0] + math.sqrt(c) * math.sin(t) * q2[0],
                        math.sqrt(c / 3) * math.cos(t) * q1[1] + math.sqrt(c) * math.sin(t) * q2[1]) for t in T]
                clipped_polylines(f, a, pts, "dg-plot")
            a.dot((0, 0))
        elif i == 1:
            H = [-2.2 + 4.4 * k / 80 for k in range(81)]
            for c in (1, 4, 9):
                for sg in (1, -1):
                    up = [(sg * math.sqrt(c / 3) * math.cosh(t), math.sqrt(c) * math.sinh(t)) for t in H]
                    clipped_polylines(f, a, [(u * q1[0] + w * q2[0], u * q1[1] + w * q2[1]) for u, w in up], "dg-plot")
                    dn = [(math.sqrt(c / 3) * math.sinh(t), sg * math.sqrt(c) * math.cosh(t)) for t in H]
                    clipped_polylines(f, a, [(u * q1[0] + w * q2[0], u * q1[1] + w * q2[1]) for u, w in dn], "dg-plot-2")
            a.seg((-2.4, -2.4), (2.4, 2.4), "dg-v1", True, guard=False)
            a.seg((-2.4, 2.4), (2.4, -2.4), "dg-v3", True, guard=False)
        else:
            for c in (0.5, 1.5, 2.5):
                for sg in (1, -1):
                    pts = [(-2.6 + 5.2 * k / 40, sg * c - (-2.6 + 5.2 * k / 40)) for k in range(41)]
                    clipped_polylines(f, a, pts, "dg-plot")
            a.seg((-2.5, 2.5), (2.5, -2.5), "dg-v3", True, guard=False)
        f.text(x0 + 105, 30, title, "dg-t")
        f.text(x0 + 105, 280, cap, "dg-s")
    f.text(360, 308, "Middle: teal where the form is positive, indigo where it is negative; dashed: the eigen-directions.", "dg-s")
    return f, PD, "Positive definite means a bowl, indefinite a saddle, and semidefinite a valley that is flat along one line."


def pd_ellipse():
    f = Figure("m-pd-ellipse", 640, 404, "The ellipse xᵀAx = 1 and its axes",
               "For A = [2 1; 1 2], the points with xᵀAx = 1 form an ellipse. Its long axis points along the eigenvector (1, −1) with eigenvalue 1, "
               "half-length 1. Its short axis points along (1, 1) with eigenvalue 3, half-length 1 over the square root of 3, about 0.58.")
    a = f.axes((150, 20, 340, 320), (-1.35, 1.35), (-1.3, 1.24))
    a.grid(0.5, tick_every=1)
    r2 = 1 / math.sqrt(2)
    T = [i * math.pi / 60 for i in range(121)]
    pts = [(math.cos(t) / math.sqrt(3) * r2 + math.sin(t) * r2, math.cos(t) / math.sqrt(3) * r2 - math.sin(t) * r2) for t in T]
    f.polyline([a.px(*p) for p in pts], "dg-plot", guard=False)
    a.seg((-1.2, -1.2), (1.15, 1.15), "dg-v0", True, guard=False)
    a.seg((-0.95, 0.95), (1.05, -1.05), "dg-v0", True, guard=False)
    h = 1 / math.sqrt(6)
    a.vec((0, 0), (h, h), 1)
    a.vec((0, 0), (r2, -r2), 2)
    a.label((h, h), "λ = 3", "dg-c1", "start", dx=12, dy=18)
    a.label((r2, -r2), "λ = 1", "dg-c2", "start", dx=14, dy=4)
    f.text(320, 368, "Short half-axis 1/√3 ≈ 0.58 along (1, 1), where λ = 3 (steep wall).", "dg-s")
    f.text(320, 390, "Long half-axis 1 along (1, −1), where λ = 1 (gentle slope).", "dg-s")
    return f, PD, "The level set of a positive definite form is an ellipse whose axes are the eigenvectors, with half-lengths 1 over the square root of each eigenvalue."


def gd_zigzag():
    f = Figure("m-gd-zigzag", 680, 340, "Gradient descent zig-zags in a stretched bowl",
               "Contours of f = (x² + 10y²)/2, a bowl with condition number 10. Gradient descent with learning rate 0.17 starts at (−2.8, 0.9). "
               "Along the steep y direction each step overshoots and flips sign, multiplying y by −0.7; along the flat x direction it only shrinks x by 0.83 per step.")
    a = f.axes((40, 20, 600, 250), (-3.2, 3.2), (-1.3, 1.3))
    a.grid(1, ticks=False)
    T = [i * math.pi / 60 for i in range(121)]
    for c in (0.5, 2, 4.5):
        f.polyline([a.px(math.sqrt(2 * c) * math.cos(t), math.sqrt(2 * c / 10) * math.sin(t)) for t in T], "dg-plot-2", guard=False)
    x, y = -2.8, 0.9
    pts = [(x, y)]
    for _ in range(6):
        x, y = x * (1 - 0.17), y * (1 - 1.7)
        pts.append((x, y))
    for p, q in zip(pts, pts[1:]):
        a.vec(p, q, 3)
    a.dot(pts[0])
    a.dot((0, 0), "dg-dot-1")
    a.label(pts[0], "start", "dg-c3", "end", dx=-10, dy=4)
    a.label((0, 0), "minimum", "dg-c1", "start", dx=8, dy=-8)
    f.text(340, 298, "Steep direction (up and down): the step overshoots and flips sign, ×(−0.7) each time.", "dg-s")
    f.text(340, 320, "Flat direction (left to right): only ×0.83 per step. The bigger κ is, the slower this crawl.", "dg-s")
    return f, PD, "One learning rate must suit both the steep and the flat direction, so a stretched bowl (large condition number) is slow."


# ───────────────────────── SVD and low-rank approximation ─────────────────────────
SV = LA + "math-svd-low-rank.html"


def svd_steps():
    f = Figure("m-svd-steps", 760, 330, "The SVD: rotate, stretch, rotate",
               "A = [3 0; 4 5] = U Σ Vᵀ acting on the unit circle. Panel 1: the circle with the perpendicular input directions v₁ = (1, 1)/√2 and v₂ = (−1, 1)/√2. "
               "Panel 2: Vᵀ turns them onto the axes. Panel 3: Σ stretches the axes by σ₁ ≈ 6.71 and σ₂ ≈ 2.24. "
               "Panel 4: U turns the result so the axes point along u₁ = (1, 3)/√10 and u₂ = (−3, 1)/√10. The final ellipse is A applied to the circle.")
    r2, r10 = 1 / math.sqrt(2), 1 / math.sqrt(10)
    s1, s2 = 3 * math.sqrt(5), math.sqrt(5)
    T = [i * math.pi / 60 for i in range(121)]
    circ = [(math.cos(t), math.sin(t)) for t in T]
    stages = [
        ("1. input x", circ, [(r2, r2), (-r2, r2)], 1.4, "v₁, v₂ at right angles"),
        ("2. after Vᵀ", circ, [(1, 0), (0, 1)], 1.4, "turned onto the axes"),
        ("3. after Σ", [(s1 * x, s2 * y) for x, y in circ], [(s1, 0), (0, s2)], 7.2, "stretched by 6.71 and 2.24"),
        ("4. after U: Ax", [(3 * x, 4 * x + 5 * y) for x, y in circ], [(s1 * r10, s1 * 3 * r10), (-s2 * 3 * r10, s2 * r10)], 7.2, "σ₁u₁ and σ₂u₂"),
    ]
    for i, (title, curve, (e1, e2), R, cap) in enumerate(stages):
        x0 = 16 + i * 186
        a = f.axes((x0, 50, 170, 170), (-R, R), (-R, R))
        a.grid(R / 2 if R < 2 else 3.5, ticks=False)
        f.polyline([a.px(*p) for p in curve], "dg-plot-2" if i < 2 else "dg-plot", guard=False)
        a.vec((0, 0), e1, 1, guard=False)
        a.vec((0, 0), e2, 2, guard=False)
        f.text(x0 + 85, 34, title, "dg-t")
        f.text(x0 + 85, 244, cap, "dg-s")
        if i < 3:
            f.arrow((x0 + 172, 135), (x0 + 184, 135), 0, guard=False)
    f.text(380, 282, "Scale: panels 1 and 2 show radius 1; panels 3 and 4 are zoomed out about 5 times.", "dg-s")
    f.text(380, 304, "Teal arrow: the first direction (σ₁ = 6.71). Indigo arrow: the second direction (σ₂ = 2.24).", "dg-s")
    return f, SV, "Every matrix is a rotation, then a stretch along the axes, then another rotation. The circle becomes an ellipse with axes σ₁u₁ and σ₂u₂."


def svd_spectrum():
    f = Figure("m-svd-spectrum", 640, 320, "Singular values of the ratings matrix and the energy each rank keeps",
               "Bar chart of the three singular values of the 4 by 3 ratings matrix: 9.74, 6.24 and 1.12. "
               "Keeping rank 1 keeps 70.2% of the energy (sum of squared singular values), rank 2 keeps 99.1%, rank 3 keeps 100%.")
    base, top = 232, 40
    scale = (base - top) / 10.0
    f.line((70, base), (580, base), "dg-axis", guard=False)
    vals = [(9.737, "σ₁ = 9.74", "rank 1: 70.2%"), (6.239, "σ₂ = 6.24", "rank 2: 99.1%"), (1.122, "σ₃ = 1.12", "rank 3: 100%")]
    for i, (v, lab, en) in enumerate(vals):
        x = 110 + i * 160
        f.rect(x, base - v * scale, 100, v * scale, "dg-fill-1" if i < 2 else "dg-fill-3", rx=3)
        f.text(x + 50, base - v * scale - 10, lab, "dg-n")
        f.text(x + 50, base + 22, en, "dg-c1" if i < 2 else "dg-c3")
    f.text(320, 284, "Energy kept by rank k = (σ₁² + … + σₖ²) / (σ₁² + σ₂² + σ₃²) = (σ₁² + … + σₖ²) / 135.", "dg-s")
    f.text(320, 306, "The third bar is small, so dropping it costs little: the Frobenius error is exactly 1.12.", "dg-s")
    return f, SV, "Two big singular values and one small one: a rank-2 approximation keeps 99.1% of the ratings matrix."


def lora_shapes():
    f = Figure("m-lora-shapes", 680, 300, "LoRA: a frozen matrix plus a thin trainable product",
               "The adapted weight W equals the frozen d by k matrix W₀ plus the product of a tall thin d by r matrix B and a short wide r by k matrix A. "
               "The product BA has the same shape as W₀ but rank at most r. Only B and A are trained.")
    S, t = 140, 22
    f.rect(40, 60, S, S, "dg-fill-0")
    f.text(40 + S / 2, 48, "W₀: d × k", "dg-t")
    f.text(40 + S / 2, 60 + S / 2 + 5, "frozen", "dg-n")
    f.text(206, 60 + S / 2 + 6, "+", "dg-t", px=20)
    f.rect(230, 60, t, S, "dg-fill-2")
    f.text(230 + t / 2, 48, "B: d × r", "dg-c2")
    f.text(274, 60 + S / 2 + 6, "×", "dg-t", px=18)
    f.rect(296, 60, S, t, "dg-fill-2")
    f.text(296 + S / 2, 48, "A: r × k", "dg-c2")
    f.text(366, 60 + t + 30, "trainable:", "dg-c2")
    f.text(366, 60 + t + 50, "r(d + k) numbers", "dg-c2")
    f.text(366, 60 + t + 74, "BA is d × k, rank ≤ r", "dg-s")
    f.text(468, 60 + S / 2 + 6, "=", "dg-t", px=20)
    f.rect(500, 60, S, S, "dg-fill-1")
    f.text(500 + S / 2, 48, "W: d × k", "dg-t")
    f.text(500 + S / 2, 60 + S / 2 + 5, "adapted", "dg-n")
    f.text(340, 262, "d = k = 4,096 and r = 16: 131,072 trainable numbers instead of 16,777,216 (0.78%).", "dg-s")
    f.text(340, 284, "Drawn with r about d/6 so B and A are visible; real LoRA ranks are far thinner.", "dg-s")
    return f, SV, "LoRA learns a thin d × r matrix and a short r × k matrix; their product is a rank-r change to the frozen weight."


PCA = LA + "math-pca.html"


def pca_projection():
    pts = [(1, 1), (3, 1), (4, 4), (6, 3), (6, 6)]
    mx, my = 4, 3
    f = Figure("m-pca-projection", 690, 400, "Projecting five points onto the first principal component",
               "Five points (1, 1), (3, 1), (4, 4), (6, 3) and (6, 6) with mean (4, 3). A solid teal line through the mean in the "
               "direction (1, 1) is the first principal component; a dashed indigo line at a right angle is the second. Each point "
               "drops along a short dashed segment, at a right angle, to its shadow on the teal line: (1.5, 0.5), (2.5, 1.5), "
               "(4.5, 3.5), (5, 4) and (6.5, 5.5). The shadows are widely spread and the drops are short.")
    a = f.axes((70, 20, 430, 330), (-0.4, 7.6), (-0.6, 6.6))
    a.grid(1, ticks=False)
    for k in range(1, 8):
        X, Y = a.px(k, -0.6)
        f.text(X, Y + 16, str(k), "dg-tick", check=False, tick=True)
    for k in range(1, 7):
        X, Y = a.px(-0.4, k)
        f.text(X - 6, Y + 4, str(k), "dg-tick", anchor="end", check=False, tick=True)
    a.seg((0.4, -0.6), (7.6, 6.6), "dg-plot", False)
    a.seg((7.4, -0.4), (1.4, 5.6), "dg-v0", True)
    feet = []
    for (x, y) in pts:
        t = ((x - mx) + (y - my)) / 2
        fx, fy = mx + t, my + t
        feet.append((fx, fy))
        a.seg((x, y), (fx, fy), "dg-plot-3", False)
    P, F = a.px(1, 1), a.px(1.5, 0.5)
    right_angle(f, a.px(*feet[3]), (a.px(4.5, 3.5)[0] - a.px(5, 4)[0], a.px(4.5, 3.5)[1] - a.px(5, 4)[1]),
                (a.px(6, 3)[0] - a.px(5, 4)[0], a.px(6, 3)[1] - a.px(5, 4)[1]), 9)
    for p in pts:
        a.dot(p, "dg-dot-2", 5)
    for q in feet:
        a.dot(q, "dg-dot", 3.5)
    a.dot((mx, my), "dg-dot-1", 6)
    a.label((1, 1), "(1, 1)", "dg-c2", "end", dx=-10, dy=-4)
    a.label((3, 1), "(3, 1)", "dg-c2", "start", dx=10, dy=12)
    a.label((4, 4), "(4, 4)", "dg-c2", "end", dx=-10, dy=-4)
    a.label((6, 3), "(6, 3)", "dg-c2", "start", dx=10, dy=12)
    a.label((6, 6), "(6, 6)", "dg-c2", "end", dx=-10, dy=-4)
    a.label((4, 3), "mean (4, 3)", "dg-n", "end", dx=-14, dy=4)
    f.text(515, 46, "PC1 (solid line):", "dg-c1", "start")
    f.text(515, 66, "direction (1, 1)", "dg-c1", "start")
    f.text(515, 86, "variance 8 (88.9%)", "dg-c1", "start")
    f.text(515, 128, "PC2 (dashed line):", "dg-n", "start")
    f.text(515, 148, "direction (−1, 1)", "dg-n", "start")
    f.text(515, 168, "variance 1 (11.1%)", "dg-n", "start")
    f.text(515, 210, "short dashed drops:", "dg-c3", "start")
    f.text(515, 230, "what one number loses", "dg-c3", "start")
    f.text(515, 272, "small dots on PC1:", "dg-c3", "start")
    f.text(515, 292, "the shadows we keep", "dg-c3", "start")
    f.text(345, 388, "The line with the most spread of shadows is also the line with the shortest drops.", "dg-s")
    return f, PCA, "PCA keeps each point's shadow on the line through the mean where the shadows spread the most."


def pca_variance_angle():
    f = Figure("m-pca-variance-angle", 640, 330, "Score variance for every direction through the five points",
               "A curve of the variance of the projected scores, 4.5 + 3.5 sin(2 theta), for directions at angle theta from 0 to "
               "180 degrees. It starts at 4.5 at 0 degrees, rises to a maximum of 8 at 45 degrees, falls back to 4.5 at 90 degrees, "
               "reaches a minimum of 1 at 135 degrees and returns to 4.5 at 180 degrees. The maximum is PC1 and the minimum is PC2.")
    a = f.axes((70, 30, 520, 220), (0, 180), (0, 9))
    for k in (0, 45, 90, 135, 180):
        f.line(a.px(k, 0), a.px(k, 9), "dg-grid", guard=False, z=0)
        X, Y = a.px(k, 0)
        f.text(X, Y + 16, f"{k}°", "dg-tick", check=False, tick=True)
    for k in (0, 2, 4, 6, 8):
        f.line(a.px(0, k), a.px(180, k), "dg-grid", guard=False, z=0)
        X, Y = a.px(0, k)
        f.text(X - 8, Y + 4, str(k), "dg-tick", anchor="end", check=False, tick=True)
    f.line(a.px(0, 0), a.px(180, 0), "dg-axis", guard=False, z=0)
    f.line(a.px(0, 0), a.px(0, 9), "dg-axis", guard=False, z=0)
    a.curve(lambda t: 4.5 + 3.5 * math.sin(math.radians(2 * t)), 0, 180, "dg-plot", n=180)
    a.dot((45, 8), "dg-dot", 5)
    a.dot((135, 1), "dg-dot-2", 5)
    a.label((45, 8), "max 8 at 45°: PC1", "dg-c3", "start", dx=12, dy=-6)
    a.label((135, 1), "min 1 at 135°: PC2", "dg-c2", "end", dx=-12, dy=14)
    f.text(330, 292, "variance of the scores along (cos θ, sin θ)   =   4.5 + 3.5 sin 2θ", "dg-n")
    f.text(330, 316, "Peaks and valleys sit at the eigenvectors of C; their heights are the eigenvalues 8 and 1.", "dg-s")
    return f, PCA, "Turning the direction around the circle: the score variance is largest along PC1 and smallest along PC2."


def pca_ratings():
    f = Figure("m-pca-ratings", 640, 300, "Variance kept by each principal component of the centered ratings",
               "Bar chart of the three eigenvalues of the covariance of the centered 4 by 3 ratings matrix: 17.665, 0.585 and 0. "
               "PC1 keeps 96.8% of the total variance 18.25, PC2 keeps 3.2% and PC3 keeps nothing, because every user's ratings "
               "of movies 1 and 3 add up to 5.")
    base, top = 220, 40
    scale = (base - top) / 18.0
    f.line((70, base), (580, base), "dg-axis", guard=False)
    vals = [(17.665, "λ₁ = 17.67", "PC1: 96.8%"), (0.585, "λ₂ = 0.585", "PC2: 3.2%"), (0.0, "λ₃ = 0", "PC3: 0%")]
    for i, (v, lab, en) in enumerate(vals):
        x = 110 + i * 160
        if v > 0:
            f.rect(x, base - v * scale, 100, v * scale, "dg-fill-1" if i == 0 else "dg-fill-3", rx=3)
        f.text(x + 50, base - v * scale - 10, lab, "dg-n")
        f.text(x + 50, base + 22, en, "dg-c1" if i == 0 else "dg-c3")
    f.text(320, 266, "Total variance (the trace of C) = 17.665 + 0.585 + 0 = 18.25.", "dg-s")
    f.text(320, 288, "PC3 is exactly zero: movie 1 + movie 3 = 5 for every user, so that direction never varies.", "dg-s")
    return f, PCA, "After centering, one component keeps 96.8% of the ratings' variance and the third keeps none."


DIAGRAMS = [venn, fmap, plots_explog, plots_act, compose,
            vec_arrow, vec_add, norm_balls, dot_proj, cos_cases,
            matmul_shapes, lin_map, rotation, order_matters,
            span_cases, col_null, row_col, three_cases, det_area, det_cases,
            proj_line, ls_geometry, ls_fit, gram_schmidt_fig,
            eigen_idea, eigen_cases, power_iter_fig,
            quad_forms, pd_ellipse, gd_zigzag, svd_steps, svd_spectrum, lora_shapes,
            pca_projection, pca_variance_angle, pca_ratings]


def main():
    check = "--check" in sys.argv
    bad, stale = 0, []
    for fn in DIAGRAMS:
        d, page, caption = fn()
        errs = d.check()
        for e in errs:
            print(f"LAYOUT {d.name}: {e}")
        bad += len(errs)
        path = ROOT / page
        if not path.exists():
            print(f"MISSING page {page} for diagram {d.name}")
            bad += 1
            continue
        text = path.read_text(encoding="utf-8")
        if f"<!-- diagram:{d.name}:start -->" not in text:
            print(f"page {page} has no <!-- diagram:{d.name}:start --> marker")
            bad += 1
            continue
        new = place(text, d.name, None, None, figure(d.name, d.svg(), caption))
        if new != text:
            stale.append(page)
            if not check and not errs:
                path.write_text(new, encoding="utf-8")
    if check:
        for s in sorted(set(stale)):
            print("stale diagram in", s)
    print(f"{len(DIAGRAMS)} math diagrams, {bad} problem(s), {len(set(stale))} page(s) {'stale' if check else 'updated'}")
    return 1 if bad or (check and stale) else 0


if __name__ == "__main__":
    sys.exit(main())
