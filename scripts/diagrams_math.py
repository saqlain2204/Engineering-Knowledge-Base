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


DC = LA + "math-lu-qr-cholesky.html"


def factor_shapes():
    f = Figure("m-factor-shapes", 760, 276, "The shapes of the three factorizations",
               "Three panels. LU: a square matrix A equals a lower triangular L (shaded below the diagonal, with 1s on it) times an "
               "upper triangular U. QR: a tall matrix A equals a tall matrix Q with orthonormal columns times a small square upper "
               "triangular R. Cholesky: a symmetric positive definite A equals a lower triangular L times its transpose, which is upper triangular.")
    S = 62

    def tri(x, y, s, lower, cls):
        if lower:
            f.polygon([(x, y), (x, y + s), (x + s, y + s)], cls)
        else:
            f.polygon([(x, y), (x + s, y), (x + s, y + s)], cls)
        f.add(2, f'<rect class="dg-a" x="{fmt(x)}" y="{fmt(y)}" width="{fmt(s)}" height="{fmt(s)}" fill="none"/>', [(x, y), (x + s, y + s)])

    def full(x, y, w, h, cls):
        f.rect(x, y, w, h, cls, rx=2)

    top = 74
    # LU
    x0 = 10
    full(x0, top, S, S, "dg-fill-0")
    f.text(x0 + S / 2, top + S / 2 + 5, "A", "dg-t")
    f.text(x0 + S + 14, top + S / 2 + 5, "=", "dg-t", px=18)
    tri(x0 + S + 28, top, S, True, "dg-fill-1")
    f.text(x0 + S + 28 + 22, top + S - 12, "L", "dg-c1")
    tri(x0 + 2 * S + 36, top, S, False, "dg-fill-2")
    f.text(x0 + 2 * S + 36 + S - 22, top + 24, "U", "dg-c2")
    f.text(x0 + 1.5 * S + 18, 46, "LU: any square A", "dg-t")
    f.text(x0 + 1.5 * S + 18, top + S + 30, "L: 1s on the diagonal", "dg-s")
    f.text(x0 + 1.5 * S + 18, top + S + 50, "(with row swaps: PA = LU)", "dg-s")
    # QR
    x1 = 290
    H = 96
    full(x1, top - 18, 44, H, "dg-fill-0")
    f.text(x1 + 22, top - 18 + H / 2 + 5, "A", "dg-t")
    f.text(x1 + 58, top - 18 + H / 2 + 5, "=", "dg-t", px=18)
    full(x1 + 72, top - 18, 44, H, "dg-fill-3")
    f.text(x1 + 94, top - 18 + H / 2 + 5, "Q", "dg-c3")
    tri(x1 + 126, top - 18, 44, False, "dg-fill-2")
    f.text(x1 + 126 + 30, top - 18 + 18, "R", "dg-c2")
    f.text(x1 + 98, 46 - 18 + 6, "QR: tall A (m × n)", "dg-t")
    f.text(x1 + 98, top + S + 30, "Q: orthonormal columns", "dg-s")
    f.text(x1 + 98, top + S + 50, "R: small, upper triangular", "dg-s")
    # Cholesky
    x2 = 545
    full(x2, top, S, S, "dg-fill-0")
    f.text(x2 + S / 2, top + S / 2 + 5, "A", "dg-t")
    f.text(x2 + S + 14, top + S / 2 + 5, "=", "dg-t", px=18)
    c = S * 0.74
    cy = top + (S - c) / 2
    tri(x2 + S + 28, cy, c, True, "dg-fill-1")
    tri(x2 + S + 36 + c, cy, c, False, "dg-fill-1")
    f.text(x2 + S + 28 + c / 3, cy + 2 * c / 3 + 5, "L", "dg-c1")
    f.text(x2 + S + 36 + c + 2 * c / 3 + 2, cy + c / 3 + 2, "Lᵀ", "dg-c1")
    f.text(x2 + 1.2 * S + 10, 46, "Cholesky: SPD A", "dg-t")
    f.text(x2 + 1.2 * S + 10, top + S + 30, "half the work of LU", "dg-s")
    f.text(x2 + 1.2 * S + 10, top + S + 50, "one factor, used twice", "dg-s")
    f.text(380, 236, "Shaded triangles hold the numbers; the empty halves are all zeros.", "dg-s")
    f.text(380, 258, "Triangular and orthonormal matrices are the two kinds a computer can solve with cheaply and safely.", "dg-s")
    return f, DC, "Each factorization writes A as a product of matrices that are easy to solve with: triangular ones, and ones with orthonormal columns."


def householder_fig():
    f = Figure("m-householder", 640, 360, "A Householder reflection sends a vector onto an axis",
               "a = (3, 4) has length 5. The reflection H = I − 2vvᵀ/(vᵀv) with v = a + 5e₁ = (8, 4) mirrors the plane across the dashed "
               "line through the origin that is perpendicular to v. It sends a to Ha = (−5, 0) on the x-axis. The segment from a to Ha "
               "is parallel to v and crosses the mirror at its midpoint (−1, 2) at a right angle.")
    a = f.axes((70, 20, 500, 290), (-6, 4.4), (-1.4, 4.6))
    a.grid(1)
    a.seg((0.7, -1.4), (-2.3, 4.6), "dg-v0", True)
    a.vec((0, 0), (3, 4), 1)
    a.vec((0, 0), (-5, 0), 2)
    a.seg((3, 4), (-5, 0), "dg-plot-3", True)
    m = a.px(-1, 2)
    right_angle(f, m, (a.px(0, 2.5)[0] - m[0], a.px(0, 2.5)[1] - m[1]), (a.px(-1.5, 3)[0] - m[0], a.px(-1.5, 3)[1] - m[1]), 10)
    a.dot((-1, 2), "dg-dot", 4)
    a.label((3, 4), "a = (3, 4)", "dg-c1", "end", dx=-8, dy=-8)
    a.label((-5, 0), "Ha = (−5, 0)", "dg-c2", "middle", dx=0, dy=-30)
    a.label((-2.3, 4.6), "mirror (⟂ v)", "dg-n", "end", dx=-8, dy=6)
    a.label((-1, 2), "midpoint (−1, 2)", "dg-c3", "end", dx=-14, dy=-6)
    f.text(320, 334, "v = a + ‖a‖e₁ = (8, 4) points from Ha to a. H flips the v part and keeps the mirror part.", "dg-s")
    f.text(320, 354, "Lengths are kept: ‖Ha‖ = ‖a‖ = 5.", "dg-s")
    return f, DC, "A Householder reflection mirrors a onto the first axis. Applied to each column in turn, it builds QR one column at a time."


def chol_sampling():
    f = Figure("m-chol-sampling", 760, 340, "Sampling a correlated Gaussian with the Cholesky factor",
               "Left: standard normal draws z live around a circle of radius 1; one draw z = (1, −1) is marked. Right: x = Lz with "
               "L = [2 0; 1 2], the Cholesky factor of Σ = [4 2; 2 5]. The circle becomes the tilted ellipse of all points one "
               "standard deviation from the mean, and the marked draw lands at Lz = (2, −1).")
    T = [i * math.pi / 60 for i in range(121)]
    a = f.axes((40, 40, 250, 230), (-2.6, 2.6), (-2.4, 2.4))
    a.grid(1)
    f.polyline([a.px(math.cos(t), math.sin(t)) for t in T], "dg-plot-2", guard=False)
    a.dot((1, -1), "dg-dot-1", 5)
    a.label((1, -1), "z = (1, −1)", "dg-c1", "start", dx=8, dy=16)
    f.text(165, 24, "z: independent, variance 1", "dg-t")
    f.arrow((316, 155), (380, 155), 0, guard=False)
    f.text(348, 140, "x = Lz", "dg-n")
    b = f.axes((420, 40, 320, 230), (-3.6, 3.6), (-3.3, 3.3))
    b.grid(1)
    f.polyline([b.px(2 * math.cos(t), math.cos(t) + 2 * math.sin(t)) for t in T], "dg-plot", guard=False)
    b.dot((2, -1), "dg-dot-1", 5)
    b.label((2, -1), "Lz = (2, −1)", "dg-c1", "middle", dx=0, dy=22)
    f.text(580, 24, "x: covariance LLᵀ = Σ", "dg-t")
    f.text(380, 306, "L = [2 0; 1 2] turns the unit circle into the 1-standard-deviation ellipse of Σ = [4 2; 2 5].", "dg-s")
    f.text(380, 328, "Add the mean μ at the end: x = μ + Lz.", "dg-s")
    return f, DC, "Multiply independent standard normal draws by the Cholesky factor: the circle of draws becomes the ellipse of the target covariance."


def orth_loss():
    f = Figure("m-orth-loss", 680, 340, "How far each method's Q is from orthonormal, for a matrix with condition number 10⁸",
               "Bar chart on a log scale of the loss of orthogonality, the spectral norm of QᵀQ − I, for a 1000 by 20 matrix with condition "
               "number 10⁸, computed in float64. Classical Gram-Schmidt: 0.31. CholeskyQR: 0.078. Modified Gram-Schmidt: 4.7 × 10⁻⁹. "
               "CholeskyQR2: 9.0 × 10⁻¹⁶. Householder QR: 7.9 × 10⁻¹⁶. Smaller is better; 10⁻¹⁶ is the best float64 can do.")
    base, top = 250, 40
    lo, hi = -16, 0
    def ypx(e):
        return base - (e - lo) / (hi - lo) * (base - top)
    for e in (0, -4, -8, -12, -16):
        f.line((110, ypx(e)), (650, ypx(e)), "dg-grid", guard=False, z=0)
        f.text(100, ypx(e) + 4, ("10" + str(e).translate(str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹"))) if e else "1", "dg-tick", anchor="end", check=False, tick=True)
    f.line((110, base), (650, base), "dg-axis", guard=False)
    vals = [("classical GS", 0.31, "0.31", "dg-fill-3"), ("CholeskyQR", 0.078, "0.078", "dg-fill-3"),
            ("modified GS", 4.7e-9, "4.7e−9", "dg-fill-2"), ("CholeskyQR2", 9.0e-16, "9.0e−16", "dg-fill-1"),
            ("Householder", 7.9e-16, "7.9e−16", "dg-fill-1")]
    for i, (name, v, lab, cls) in enumerate(vals):
        x = 128 + i * 104
        y = ypx(math.log10(v))
        h = base - y
        f.rect(x, y, 70, max(h, 2), cls, rx=3)
        f.text(x + 35, y - 8, lab, "dg-n")
        f.text(x + 35, base + 20, name, "dg-s")
    f.text(340, 300, "‖QᵀQ − I‖ for a 1000 × 20 matrix with condition number 10⁸, float64, log scale.", "dg-s")
    f.text(340, 322, "Short bars are good. Methods that square the condition number lose the most.", "dg-s")
    return f, DC, "Householder QR and CholeskyQR2 keep Q orthonormal to full precision; classical Gram-Schmidt and one-pass CholeskyQR do not."


TE = LA + "math-tensors-einsum-broadcasting.html"


def _cell(f, x, y, s, cls="dg-fill-0", dash=False):
    extra = ' stroke-dasharray="4 3"' if dash else ""
    f.add(1, f'<rect class="{cls}" x="{fmt(x)}" y="{fmt(y)}" width="{fmt(s)}" height="{fmt(s)}"{extra}/>', [(x, y), (x + s, y + s)])


def tensor_ranks():
    f = Figure("m-tensor-ranks", 760, 290, "Scalars, vectors, matrices and higher tensors",
               "Four panels from left to right. A scalar is one cell with shape (). A vector is a row of 4 cells with shape (4,). "
               "A matrix is a grid of 3 rows and 4 columns with shape (3, 4). A 3-tensor is two such grids stacked one behind "
               "the other with shape (2, 3, 4). Under each panel is a typical ML example and the number of axes.")
    s = 26
    # scalar
    _cell(f, 60, 110, s, "dg-fill-1")
    f.text(73, 60, "scalar", "dg-t")
    f.text(73, 80, "shape ()", "dg-n")
    f.text(73, 182, "0 axes", "dg-s")
    f.text(73, 202, "a loss value", "dg-s")
    # vector
    vx = 150
    for j in range(4):
        _cell(f, vx + j * s, 110, s, "dg-fill-1")
    f.text(vx + 2 * s, 60, "vector", "dg-t")
    f.text(vx + 2 * s, 80, "shape (4,)", "dg-n")
    f.text(vx + 2 * s, 182, "1 axis", "dg-s")
    f.text(vx + 2 * s, 202, "one embedding", "dg-s")
    # matrix
    mx = 320
    for i in range(3):
        for j in range(4):
            _cell(f, mx + j * s, 97 + i * s, s, "dg-fill-2")
    f.text(mx + 2 * s, 60, "matrix", "dg-t")
    f.text(mx + 2 * s, 80, "shape (3, 4)", "dg-n")
    f.text(mx + 2 * s, 196, "2 axes: rows, columns", "dg-s")
    f.text(mx + 2 * s, 216, "a batch of 3 embeddings", "dg-s")
    # 3-tensor: back slice then front slice
    tx, off = 540, 16
    for i in range(3):
        for j in range(4):
            _cell(f, tx + off + j * s, 97 - off + i * s, s, "dg-fill-0")
    for i in range(3):
        for j in range(4):
            _cell(f, tx + j * s, 97 + i * s, s, "dg-fill-0")
            _cell(f, tx + j * s, 97 + i * s, s, "dg-fill-3")
    f.text(tx + 2 * s + 8, 46, "3-tensor", "dg-t")
    f.text(tx + 2 * s + 8, 66, "shape (2, 3, 4)", "dg-n")
    f.text(tx + 2 * s + 8, 196, "3 axes: slice, row, column", "dg-s")
    f.text(tx + 2 * s + 8, 216, "2 sequences × 3 tokens × 4 features", "dg-s")
    f.text(380, 256, "The shape lists the size of each axis. The number of entries is the product of the sizes: 2 × 3 × 4 = 24.", "dg-s")
    f.text(380, 278, "A batch of images (N, C, H, W) is a 4-tensor; attention scores (B, H, T, T) are a 4-tensor too.", "dg-s")
    return f, TE, "A tensor is a grid of numbers with any number of axes. Its shape lists the size of each axis."


def broadcast_fig():
    f = Figure("m-broadcast", 700, 290, "Broadcasting a column and a row into a matrix",
               "Left: A has shape (3, 1) and holds 1, 2, 3 in one solid column; three dashed copies to its right show how the column "
               "is reused across 4 columns. Middle: B has shape (1, 4) and holds 10, 20, 30, 40 in one solid row; dashed copies below "
               "show it reused across 3 rows. Right: the sum C = A + B has shape (3, 4) with entries 11 to 43. The dashed cells are "
               "never stored.")
    s = 34
    top = 70

    def grid(x0, vals, solid, cls):
        for i in range(3):
            for j in range(4):
                isolid = solid(i, j)
                _cell(f, x0 + j * s, top + i * s, s, cls if isolid else "dg-fill-0", dash=not isolid)
                f.text(x0 + j * s + s / 2, top + i * s + s / 2 + 4, str(vals(i, j)), "dg-n" if isolid else "dg-s")

    grid(20, lambda i, j: i + 1, lambda i, j: j == 0, "dg-fill-1")
    f.text(20 + 2 * s, 40, "A: shape (3, 1)", "dg-c1")
    f.text(20 + 4 * s + 20, top + 1.5 * s + 6, "+", "dg-t", px=20)
    grid(196, lambda i, j: 10 * (j + 1), lambda i, j: i == 0, "dg-fill-2")
    f.text(196 + 2 * s, 40, "B: shape (1, 4)", "dg-c2")
    f.text(196 + 4 * s + 20, top + 1.5 * s + 6, "=", "dg-t", px=20)
    grid(372, lambda i, j: (i + 1) + 10 * (j + 1), lambda i, j: True, "dg-fill-3")
    f.text(372 + 2 * s, 40, "C = A + B: shape (3, 4)", "dg-c3")
    f.text(350, 222, "Dashed cells are not stored: a size-1 axis is simply reused (its stride is 0).", "dg-s")
    f.text(350, 244, "Rule: line the shapes up from the right. Each pair of sizes must be equal, or one of them must be 1.", "dg-s")
    f.text(350, 266, "(3, 1) and (1, 4) give (3, 4). (2, 3) and (2,) fail: 3 and 2 differ and neither is 1.", "dg-s")
    return f, TE, "Broadcasting stretches size-1 axes to match without copying: a (3, 1) column plus a (1, 4) row is a (3, 4) matrix."


def einsum_attention():
    f = Figure("m-einsum-attention", 760, 350, "Multi-head attention as a chain of tensor operations",
               "Seven boxes. Top row, left to right: X with shape (B, T, C); Q, K, V with shape (B, T, H, D) after a matrix multiply "
               "and a reshape; heads moved first with shape (B, H, T, D); scores S with shape (B, H, T, T) from the einsum "
               "bhqd,bhkd to bhqk. An arrow goes down to the bottom row, which runs right to left: weights P with shape (B, H, T, T) "
               "after a softmax over k; O with shape (B, H, T, D) from the einsum bhqk,bhkd to bhqd; and Y with shape (B, T, C) after "
               "moving heads back and merging H times D into C.")
    w, h, gap = 160, 74, 32
    xs = [12 + i * (w + gap) for i in range(4)]
    y1, y2 = 56, 196

    def box(x, y, title, shape, op, cls="dg-fill-0"):
        f.rect(x, y, w, h, cls, rx=8)
        f.text(x + w / 2, y + 22, title, "dg-t")
        f.text(x + w / 2, y + 42, shape, "dg-n")
        f.text(x + w / 2, y + 62, op, "dg-s")

    box(xs[0], y1, "X", "(B, T, C)", "input activations")
    box(xs[1], y1, "Q, K, V", "(B, T, H, D)", "X W, then reshape")
    box(xs[2], y1, "heads first", "(B, H, T, D)", "transpose axes 1, 2")
    box(xs[3], y1, "scores S", "(B, H, T, T)", "bhqd,bhkd → bhqk", "dg-fill-1")
    box(xs[3], y2, "weights P", "(B, H, T, T)", "softmax over k", "dg-fill-1")
    box(xs[2], y2, "output O", "(B, H, T, D)", "bhqk,bhkd → bhqd", "dg-fill-2")
    box(xs[1], y2, "Y", "(B, T, C)", "merge heads: C = H·D")
    for i in range(3):
        f.arrow((xs[i] + w + 2, y1 + h / 2), (xs[i + 1] - 2, y1 + h / 2), 0)
    f.arrow((xs[3] + w / 2, y1 + h + 2), (xs[3] + w / 2, y2 - 2), 0)
    f.arrow((xs[3] - 2, y2 + h / 2), (xs[2] + w + 2, y2 + h / 2), 0)
    f.arrow((xs[2] - 2, y2 + h / 2), (xs[1] + w + 2, y2 + h / 2), 0)
    f.text(xs[0] + w / 2, y2 + 22, "B batch, T tokens,", "dg-s")
    f.text(xs[0] + w / 2, y2 + 40, "H heads, D per head,", "dg-s")
    f.text(xs[0] + w / 2, y2 + 58, "C = H·D model width", "dg-s")
    f.text(380, 30, "Each box is one tensor; its shape is what you should be able to say out loud.", "dg-s")
    f.text(380, 304, "The two einsums are batched matrix multiplies: b and h are kept, d (then k) is summed away.", "dg-s")
    f.text(380, 326, "S and P hold B·H·T² numbers, which is why FlashAttention never writes them to memory.", "dg-s")
    return f, TE, "Attention is two einsums with a softmax between them. Following the shapes is the fastest way to check the code."


def block_scaling():
    xs_ = [0.12, -0.4, 0.9, 3.0, -1.1, 0.25, 0.6, -0.05, 1.4, 0.3, -2.2, 0.75, 0.1, -0.6, 1.9, 0.45]
    q = [0, -1, 2, 6, -2, 0.5, 1, 0, 3, 0.5, -4, 1.5, 0, -1, 4, 1]
    f = Figure("m-block-scaling", 760, 262, "One 16-value block in 4-bit floating point with a shared scale",
               "Three rows of 16 cells. Top: the original values of one block; the largest magnitude is 3.0. Middle: each value divided "
               "by the block scale 0.5 and rounded to the nearest 4-bit E2M1 number (0, 0.5, 1, 1.5, 2, 3, 4 or 6, with a sign); "
               "3.0 becomes 6, the largest code. Bottom: the decoded values, code times 0.5. Most values are close; -2.2 becomes -2.0.")
    s = 38
    x0 = 112

    def num(v):
        t = (f"{v:.2f}").rstrip("0").rstrip(".") if v != int(v) else str(int(v))
        return t.replace("-", "−") if v < 0 else t

    rows = [("x (bf16)", xs_, "dg-fill-0"), ("code q (4 bits)", q, "dg-fill-1"), ("decoded q · s", [v * 0.5 for v in q], "dg-fill-2")]
    for r, (lab, vals, cls) in enumerate(rows):
        y = 50 + r * 56
        f.text(x0 - 10, y + s / 2 + 4, lab, "dg-n", anchor="end")
        for j, v in enumerate(vals):
            _cell(f, x0 + j * s, y, s, "dg-fill-3" if j == 3 else cls)
            f.text(x0 + j * s + s / 2, y + s / 2 + 4, num(v), "dg-s")
    f.text(x0 + 8 * s, 32, "block amax = 3.0, so the block scale is s = 3.0 / 6 = 0.5 (stored once, in 8 bits)", "dg-s")
    f.text(380, 232, "Cost: 16 × 4 bits + one 8-bit scale = 72 bits, 4.5 bits per value instead of 16. Largest error here: 0.2.", "dg-s")
    f.text(380, 252, "As tensor code: reshape to (n/16, 16), take amax over the last axis with keepdim, then divide by broadcasting.", "dg-s")
    return f, TE, "Block scaling is a reshape, a reduction and a broadcast: each block of 16 values shares one scale, chosen so its largest value maps to 6."


# ───────────────────────── Calculus: limits, derivatives, chain rule, gradients ─────────────────────────
CA = "Math-for-ML/learn/Calculus/"
LD = CA + "math-limits-derivatives.html"
CR = CA + "math-derivative-rules-chain-rule.html"
PG = CA + "math-partial-derivatives-gradients.html"


def _sup(k):
    return "10" + "".join("⁰¹²³⁴⁵⁶⁷⁸⁹"[int(c)] if c.isdigit() else "⁻" for c in str(k))


def secant_tangent():
    f = Figure("m-secant-tangent", 760, 370, "Secant lines turning into the tangent line of y = x squared at x = 1",
               "The curve y = x squared from x = -0.5 to 3.2. The point P = (1, 1) is fixed. Grey secant lines join P to Q at x = 3, "
               "x = 2 and x = 1.5, with slopes 4, 3 and 2.5. As Q slides toward P the slopes shrink toward 2. The dashed pink line "
               "is the tangent at P, slope 2, which only touches the curve.")
    a = f.axes((50, 20, 400, 300), (-0.5, 3.5), (-1, 10))
    a.grid(1)
    a.curve(lambda x: x * x, -0.5, 3.16, "dg-plot", n=120)
    for q in (3, 2, 1.5):
        m = q + 1
        a.curve(lambda x, m=m: m * (x - 1) + 1, 0.55, 3.5, "dg-v0", n=40)
        a.dot((q, q * q), "dg-dot-2", 4.5)
    a.curve(lambda x: 2 * x - 1, 0.0, 3.5, "dg-plot-3", n=40)
    a.dot((1, 1), "dg-dot", 5)
    a.label((1, 1), "P", "dg-n", "end", dx=-10, dy=-4)
    a.label((3, 9), "Q at x = 3", "dg-c2", "end", dx=-14, dy=4)
    X = 475
    f.text(X, 50, "slope of the line through P and Q:", "dg-n", "start")
    f.text(X, 76, "Q at x = 3:    (9 − 1) / 2 = 4", "dg-c2", "start")
    f.text(X, 98, "Q at x = 2:    (4 − 1) / 1 = 3", "dg-c2", "start")
    f.text(X, 120, "Q at x = 1.5:  (2.25 − 1) / 0.5 = 2.5", "dg-c2", "start")
    f.text(X, 142, "Q at x = 1.01: 2.01", "dg-c2", "start")
    f.text(X, 182, "limit as Q reaches P: slope 2", "dg-c3", "start")
    f.text(X, 204, "(dashed line: the tangent)", "dg-c3", "start")
    f.text(X, 244, "grey lines: secants (average rate)", "dg-s", "start")
    f.text(X, 264, "teal curve: y = x²", "dg-s", "start")
    f.text(380, 356, "The derivative is the slope the secants settle on as the gap h = (Q's x) − 1 shrinks to 0.", "dg-s")
    return f, LD, "Each secant slope is an average rate of change. Their limit, 2, is the derivative of x squared at x = 1."


def discontinuities():
    f = Figure("m-discontinuities", 760, 290, "Three ways a function can fail to be continuous",
               "Left: the step function jumps from 0 to 1 at x = 0; the left limit is 0 and the right limit is 1. "
               "Middle: (x squared minus 1) divided by (x minus 1) is the line y = x + 1 with a single hole at (1, 2); the limit is 2 "
               "but the function has no value there. Right: 1 over x shoots up to plus infinity on the right of 0 and down to minus "
               "infinity on the left.")
    A = f.axes((20, 40, 220, 170), (-2, 2), (-0.6, 1.6))
    A.grid(1, ticks=False)
    A.seg((-2, 0), (0, 0), "dg-plot", dash=False)
    A.seg((0, 1), (2, 1), "dg-plot", dash=False)
    A.dot((0, 0), "dg-dot-open", 5)
    A.dot((0, 1), "dg-dot", 5)
    f.text(130, 26, "jump: the step function", "dg-c1")
    f.text(130, 236, "left limit 0, right limit 1:", "dg-s")
    f.text(130, 254, "no single limit at 0", "dg-s")
    B = f.axes((270, 40, 220, 170), (-1, 3), (-0.5, 4.5))
    B.grid(1, ticks=False)
    B.seg((-1, 0), (0.92, 1.92), "dg-plot", dash=False)
    B.seg((1.08, 2.08), (3, 4), "dg-plot", dash=False)
    B.dot((1, 2), "dg-dot-open", 5)
    B.label((1, 2), "hole at (1, 2)", "dg-n", "start", dx=10, dy=18)
    f.text(380, 26, "removable: one missing point", "dg-c1")
    f.text(380, 236, "limit is 2, but f(1) does not exist;", "dg-s")
    f.text(380, 254, "define f(1) = 2 to repair it", "dg-s")
    C = f.axes((520, 40, 220, 170), (-3, 3), (-4, 4))
    C.grid(1, ticks=False)
    C.curve(lambda x: 1 / x, 0.25, 3, "dg-plot", n=80)
    C.curve(lambda x: 1 / x, -3, -0.25, "dg-plot", n=80)
    f.text(630, 26, "infinite: y = 1 / x", "dg-c1")
    f.text(630, 236, "values grow without bound", "dg-s")
    f.text(630, 254, "as x approaches 0", "dg-s")
    f.text(380, 282, "Open circle: the point is missing. Filled circle: the value the function actually takes.", "dg-s")
    return f, LD, "A jump, a hole and a blow-up. A function is continuous at a point only if none of these happen there."


def f_and_fprime():
    f = Figure("m-f-fprime", 700, 360, "A function and its derivative drawn together",
               "f(x) = x cubed minus 3x in teal and its derivative f'(x) = 3x squared minus 3 in indigo, for x from -2.5 to 2.5. "
               "Where f' is positive (x below -1 and above 1) f rises; where f' is negative (between -1 and 1) f falls. "
               "At x = -1 and x = 1, f' crosses zero and f has a flat top (a local maximum of 2) and a flat bottom (a local minimum of -2).")
    a = f.axes((50, 20, 600, 270), (-2.5, 2.5), (-4.5, 6))
    a.grid(1)
    a.curve(lambda x: x ** 3 - 3 * x, -2.5, 2.5, "dg-plot", n=160)
    a.curve(lambda x: 3 * x * x - 3, -2.5, 2.5, "dg-plot-2", n=160)
    for x in (-1, 1):
        a.seg((x, -4.5), (x, 6), "dg-v0", dash=True, guard=False)
    a.dot((-1, 2), "dg-dot", 5)
    a.dot((1, -2), "dg-dot", 5)
    a.dot((-1, 0), "dg-dot-2", 4.5)
    a.dot((1, 0), "dg-dot-2", 4.5)
    a.label((0.15, 5.0), "f(x) = x³ − 3x", "dg-c1", "start")
    a.label((0.15, 4.0), "f′(x) = 3x² − 3", "dg-c2", "start")
    f.text(350, 318, "f′ > 0 (left and right): f climbs.   f′ < 0 (middle): f falls.", "dg-s")
    f.text(350, 340, "f′ = 0 at the dashed lines: a flat peak at (−1, 2) and a flat valley at (1, −2) (pink dots).", "dg-s")
    return f, LD, "The derivative's sign says whether the function climbs or falls. Its zeros mark the flat points: candidates for a minimum or a maximum."


def fd_error():
    f = Figure("m-fd-error", 760, 380, "Error of finite-difference derivatives against the step size h",
               "Log-log plot of the error when estimating the derivative of e to the x at x = 1, in 64-bit floating point, for step sizes "
               "h from 10 to the minus 12 up to 10 to the minus 1. The forward difference (teal) falls in a straight line with slope 1 "
               "until about h = 10 to the minus 8, where its error is smallest (about 7 times 10 to the minus 9); for smaller h the error "
               "grows again because of round-off. The central difference (indigo) falls twice as fast, slope 2, and is best near "
               "h = 10 to the minus 5 or 10 to the minus 6 (error about 6 times 10 to the minus 11).")
    a = f.axes((80, 20, 470, 290), (-12, -1), (-12, 0))
    for k in range(-12, 0):
        f.line(a.px(k, -12), a.px(k, 0), "dg-grid", guard=False, z=0)
        if k % 2 == 0 or k == -1:
            X, Y = a.px(k, -12)
            f.text(X, Y + 16, _sup(k), "dg-tick", check=False, tick=True)
    for k in range(-12, 1, 2):
        f.line(a.px(-12, k), a.px(-1, k), "dg-grid", guard=False, z=0)
        X, Y = a.px(-12, k)
        f.text(X - 8, Y + 4, _sup(k) if k else "1", "dg-tick", anchor="end", check=False, tick=True)
    f.line(a.px(-12, -12), a.px(-1, -12), "dg-axis", guard=False, z=0)
    f.line(a.px(-12, -12), a.px(-12, 0), "dg-axis", guard=False, z=0)
    t = math.e
    fw, ce = [], []
    for i in range(0, 111):
        k = -12 + i * 0.1
        h = 10.0 ** k
        e1 = abs((math.exp(1 + h) - math.exp(1)) / h - t)
        e2 = abs((math.exp(1 + h) - math.exp(1 - h)) / (2 * h) - t)
        fw.append(a.px(k, max(-12, math.log10(max(e1, 1e-13)))))
        ce.append(a.px(k, max(-12, math.log10(max(e2, 1e-13)))))
    f.polyline(fw, "dg-plot")
    f.polyline(ce, "dg-plot-2")
    a.label((-11.8, -1.0), "round-off error", "dg-c3", "start")
    a.label((-11.8, -2.0), "grows like ε / h", "dg-c3", "start")
    X = 572
    f.text(X, 50, "teal: forward difference", "dg-c1", "start")
    f.text(X, 70, "error ≈ h (slope 1)", "dg-s", "start")
    f.text(X, 88, "best h ≈ 10⁻⁸ (about √ε)", "dg-s", "start")
    f.text(X, 122, "indigo: central difference", "dg-c2", "start")
    f.text(X, 142, "error ≈ h² (slope 2)", "dg-s", "start")
    f.text(X, 160, "best h ≈ 10⁻⁵ (about ∛ε)", "dg-s", "start")
    f.text(X, 198, "ε = 2.2 × 10⁻¹⁶ is the", "dg-s", "start")
    f.text(X, 216, "float64 machine epsilon", "dg-s", "start")
    f.text(315, 346, "step size h (log scale)", "dg-n")
    f.text(380, 368, "Measured for d/dx eˣ at x = 1. Too big an h: the formula is off. Too small: the subtraction loses digits.", "dg-s")
    return f, LD, "Shrinking h helps only until round-off takes over. The central difference is both more accurate and safer."


def ste_fig():
    f = Figure("m-ste", 760, 360, "The straight-through estimator for rounding",
               "Left: the forward pass. A ternary quantizer, round then clip to -1, 0 or 1, is a staircase in teal. Its true slope is 0 "
               "on every flat step and undefined at the jumps at -0.5 and 0.5. The dashed pink line y = x is what the straight-through "
               "estimator pretends the function is during the backward pass. Right: the derivative. The true derivative is 0 almost "
               "everywhere (teal, on the axis), so no gradient would reach the weight; the estimator uses 1 everywhere (indigo).")
    A = f.axes((40, 40, 300, 200), (-2, 2), (-2, 2))
    A.grid(1)
    for lo, hi, v in ((-2, -0.5, -1), (-0.5, 0.5, 0), (0.5, 2, 1)):
        A.seg((lo + (0.03 if lo > -2 else 0), v), (hi - (0.03 if hi < 2 else 0), v), "dg-plot", dash=False)
    A.curve(lambda x: x, -2, 2, "dg-plot-3", n=10)
    f.text(190, 262, "teal: q = round(w), clipped to [−1, 1]", "dg-c1")
    f.text(190, 282, "dashed: the backward pass pretends q = w", "dg-c3")
    f.text(190, 26, "forward pass", "dg-t")
    B = f.axes((420, 40, 300, 200), (-2, 2), (-0.5, 1.5))
    B.grid(1)
    B.seg((-2, 0.0), (2, 0.0), "dg-plot", dash=False, guard=False)
    B.seg((-2, 1), (2, 1), "dg-plot-2", dash=False)
    f.text(570, 262, "teal: true dq/dw = 0 (undefined at ±0.5)", "dg-c1")
    f.text(570, 282, "indigo: the STE uses dq/dw = 1", "dg-c2")
    f.text(570, 26, "backward pass", "dg-t")
    f.text(380, 322, "PyTorch trick: q = w + (quantize(w) − w).detach(). The value is quantize(w); the gradient is that of w.", "dg-s")
    f.text(380, 344, "Used to train BitNet b1.58 ternary weights and most quantization-aware training.", "dg-s")
    return f, LD, "Rounding has slope 0 almost everywhere, so a true gradient is useless. The straight-through estimator swaps in slope 1 on the way back."


def product_rule_fig():
    f = Figure("m-product-rule", 700, 360, "The product rule as the area of a growing rectangle",
               "A rectangle with width f and height g has area f times g. When f grows by a small amount delta f and g by delta g, the "
               "new area adds a strip of g times delta f on the right, a strip of f times delta g on top, and a tiny corner delta f times "
               "delta g. Dividing by the small change and shrinking it, the corner disappears and the change in area is f' g + f g'.")
    x0, y0, W, H, dw, dh = 90, 70, 300, 180, 70, 50
    f.rect(x0, y0 + dh, W, H, "dg-fill-0", rx=2)
    f.rect(x0 + W, y0 + dh, dw, H, "dg-fill-1", rx=2)
    f.rect(x0, y0, W, dh, "dg-fill-2", rx=2)
    f.rect(x0 + W, y0, dw, dh, "dg-fill-3", rx=2)
    f.text(x0 + W / 2, y0 + dh + H / 2 + 5, "area f · g", "dg-t")
    f.text(x0 + W + dw / 2, y0 + dh + H / 2 - 4, "g · Δf", "dg-c1")
    f.text(x0 + W / 2, y0 + dh / 2 + 5, "f · Δg", "dg-c2")
    f.text(x0 + W + dw / 2, y0 - 10, "Δf · Δg", "dg-c3")
    f.text(x0 + W / 2, y0 + dh + H + 22, "f", "dg-n")
    f.text(x0 + W + dw / 2, y0 + dh + H + 22, "Δf", "dg-n")
    f.text(x0 - 12, y0 + dh + H / 2 + 4, "g", "dg-n", "end")
    f.text(x0 - 12, y0 + dh / 2 + 4, "Δg", "dg-n", "end")
    X = 500
    f.text(X, 100, "new area − old area", "dg-n", "start")
    f.text(X, 122, "= g·Δf + f·Δg + Δf·Δg", "dg-n", "start")
    f.text(X, 160, "divide by Δx, let Δx → 0:", "dg-s", "start")
    f.text(X, 182, "(fg)′ = f′g + fg′", "dg-c1", "start")
    f.text(X, 220, "the corner Δf·Δg is", "dg-s", "start")
    f.text(X, 238, "small × small: it vanishes", "dg-s", "start")
    f.text(350, 348, "Two strips survive, one for each factor's change. That is the whole product rule.", "dg-s")
    return f, CR, "Grow both sides a little: the extra area is two strips plus a corner too small to matter."


def chain_graph():
    d = Diagram("m-chain-graph", 760, 190, "The chain rule multiplies local derivatives along a chain",
                "x goes into the box u = 3x + 1, whose local derivative du/dx is 3. u goes into the box y = u to the fifth, whose local "
                "derivative dy/du is 5 u to the fourth. The derivative of y with respect to x is the product, 15 (3x + 1) to the fourth. "
                "At x = 0: u = 1, y = 1, and dy/dx = 15.")
    d.box("x", 20, 50, 120, 64, "input x", ["x = 0"])
    d.box("u", 280, 50, 150, 64, "u = 3x + 1", ["u = 1"], cls="dg-hl")
    d.box("y", 590, 50, 150, 64, "y = u⁵", ["y = 1"], cls="dg-hl-2")
    d.arrow("x", "u", label="du/dx = 3")
    d.arrow("u", "y", label="dy/du = 5u⁴")
    d.note(380, 150, "dy/dx = (dy/du) · (du/dx) = 5u⁴ · 3 = 15(3x + 1)⁴, which is 15 at x = 0.")
    d.note(380, 174, "Each box only needs its own slope. The chain rule multiplies them.")
    return d, CR, "Each box knows only its own local slope. Multiply the slopes along the chain to get the slope of the whole thing."


def act_derivs():
    f = Figure("m-act-derivs", 700, 350, "Derivatives of four activation functions",
               "For x from -4 to 4: the sigmoid's derivative (teal) is a bump with maximum 0.25 at x = 0. Tanh's derivative (indigo) is a "
               "taller bump with maximum 1 at x = 0. ReLU's derivative (grey) is 0 for negative x and 1 for positive x. SiLU's derivative "
               "(pink, dashed) is smooth, dips slightly below 0 near x = -2.4 (to about -0.1) and rises above 1 near x = 2.4 (to about 1.1).")
    a = f.axes((60, 20, 580, 260), (-4, 4), (-0.3, 1.3))
    a.grid(1, ticks=False)
    for k in (-3, -2, -1, 1, 2, 3):
        X, Y = a.px(k, 0)
        f.text(X, Y + 14, fmt(k).replace("-", "−"), "dg-tick", check=False, tick=True)
    for v in (0.25, 0.5, 1.0):
        f.line(a.px(-4, v), a.px(4, v), "dg-grid", guard=False, z=0)
        X, Y = a.px(-4, v)
        f.text(X - 6, Y + 4, fmt(v) if v != 0.25 else "0.25", "dg-tick", anchor="end", check=False, tick=True)
    s = lambda x: 1 / (1 + math.exp(-x))
    a.curve(lambda x: s(x) * (1 - s(x)), -4, 4, "dg-plot", n=160)
    a.curve(lambda x: 1 - math.tanh(x) ** 2, -4, 4, "dg-plot-2", n=160)
    a.seg((-4, 0.0), (-0.04, 0.0), "dg-v0", dash=False, guard=False)
    a.seg((0.04, 1.0), (4, 1.0), "dg-v0", dash=False)
    a.curve(lambda x: s(x) * (1 + x * (1 - s(x))), -4, 4, "dg-plot-3", n=160)
    a.label((-3.9, 0.36), "sigmoid′: at most 0.25", "dg-c1", "start")
    a.label((-3.9, 0.75), "tanh′: at most 1", "dg-c2", "start")
    a.label((2.0, 0.88), "ReLU′: 0 or 1", "dg-n", "start", dx=10)
    a.label((-3.9, -0.2), "SiLU′: dips below 0", "dg-c3", "start")
    a.label((2.45, 1.18), "SiLU′ peaks near 1.1", "dg-c3", "end", dx=-14)
    f.text(350, 318, "A deep chain multiplies these numbers. Sigmoid′ ≤ 0.25 shrinks the gradient fast;", "dg-s")
    f.text(350, 338, "ReLU′ = 1 and SiLU′ ≈ 1 for positive inputs let it pass through.", "dg-s")
    return f, CR, "The slope each activation passes back. Values well below 1 shrink gradients in deep chains; values near 1 keep them."


def vanishing_fig():
    f = Figure("m-vanishing", 740, 360, "Gradient size after a chain of layers, on a log scale",
               "The product of the local derivatives after L layers, for L from 0 to 20, on a log scale from 10 to the minus 13 to 10. "
               "With a local slope of 0.25 per layer (a sigmoid at its best) the product falls to about 10 to the minus 12 after 20 layers. "
               "With 0.9 it falls to 0.12. A residual connection with slope 1 keeps it at 1. With 1.1 it grows to 6.7.")
    a = f.axes((80, 20, 470, 270), (0, 20), (-13, 1))
    for k in range(0, 21, 5):
        f.line(a.px(k, -13), a.px(k, 1), "dg-grid", guard=False, z=0)
        X, Y = a.px(k, -13)
        f.text(X, Y + 16, str(k), "dg-tick", check=False, tick=True)
    for k in range(-12, 1, 3):
        f.line(a.px(0, k), a.px(20, k), "dg-grid", guard=False, z=0)
        X, Y = a.px(0, k)
        f.text(X - 8, Y + 4, _sup(k) if k else "1", "dg-tick", anchor="end", check=False, tick=True)
    f.line(a.px(0, -13), a.px(20, -13), "dg-axis", guard=False, z=0)
    f.line(a.px(0, -13), a.px(0, 1), "dg-axis", guard=False, z=0)
    for r, cls in ((0.25, "dg-plot"), (0.9, "dg-plot-2"), (1.0, "dg-v0"), (1.1, "dg-plot-3")):
        a.curve(lambda L, r=r: L * math.log10(r), 0, 20, cls, n=40)
    X = 568
    f.text(X, a.px(20, 20 * math.log10(1.1))[1] - 2, "1.1 per layer: 6.7", "dg-c3", "start")
    f.text(X, a.px(20, 0)[1] + 18, "1 per layer: 1", "dg-n", "start")
    f.text(X, a.px(20, 20 * math.log10(0.9))[1] + 22, "0.9 per layer: 0.12", "dg-c2", "start")
    f.text(X, a.px(20, 20 * math.log10(0.25))[1] + 4, "0.25 per layer:", "dg-c1", "start")
    f.text(X, a.px(20, 20 * math.log10(0.25))[1] + 22, "9 × 10⁻¹³", "dg-c1", "start")
    f.text(315, 330, "number of layers L", "dg-n")
    f.text(370, 350, "The chain rule multiplies one factor per layer, so small differences per layer become huge after many layers.", "dg-s")
    return f, CR, "Multiplying 20 local slopes: below 1 the gradient vanishes, above 1 it explodes, and exactly 1 (a residual path) keeps it alive."


def backprop_1d():
    d = Diagram("m-backprop-1d", 760, 250, "Forward and backward pass through a one-neuron network",
                "Inputs x = 2, w = 0.5 and b = -0.5 feed the box z = w x + b, which gives 0.5. Then a = sigmoid(z) gives 0.6225. Then "
                "the loss L = (a - y) squared with y = 1 gives 0.1425. Going backward: dL/da = 2(a - y) = -0.7551; da/dz = a(1 - a) = "
                "0.2350; so dL/dz = -0.1774; then dL/dw = dL/dz times x = -0.3549 and dL/db = dL/dz = -0.1774.")
    d.box("in", 16, 60, 130, 92, "inputs", ["x = 2, w = 0.5", "b = −0.5", "y = 1"])
    d.box("z", 206, 60, 160, 92, "z = wx + b", ["z = 0.5", "∂L/∂z = −0.1774"], cls="dg-hl")
    d.box("a", 416, 60, 150, 92, "a = σ(z)", ["a = 0.6225", "∂L/∂a = −0.7551"], cls="dg-hl")
    d.box("L", 616, 60, 128, 92, "L = (a − y)²", ["L = 0.1425", "∂L/∂L = 1"], cls="dg-hl-2")
    d.arrow("in", "z")
    d.arrow("z", "a")
    d.arrow("a", "L")
    d.note(380, 190, "Forward (left to right): compute and remember each value. Backward (right to left): multiply local slopes.")
    d.note(380, 214, "∂L/∂w = ∂L/∂z · x = −0.1774 × 2 = −0.3549, and ∂L/∂b = ∂L/∂z · 1 = −0.1774")
    d.note(380, 238, "Both are negative, so increasing w and b lowers the loss. A finite-difference check gives −0.354894.")
    return d, CR, "Backpropagation on one neuron: the forward pass stores the values, the backward pass multiplies local derivatives from the loss back to each weight."


def contour_gradient():
    f = Figure("m-contour-gradient", 700, 380, "Contour lines of f(x, y) = x squared + 3 y squared with gradient arrows",
               "Ellipses where f equals 1, 4, 9 and 16. At three points on the f = 4 ellipse, (2, 0), (1, 1) and (-1.5, 0.76), the gradient "
               "(2x, 6y) is drawn as an arrow, scaled down. Each arrow points straight across the contour line, at a right angle, toward "
               "higher values. A dashed line at (1, 1) shows the tangent to the contour; the gradient is perpendicular to it.")
    a = f.axes((40, 20, 460, 320), (-4.6, 4.6), (-3.2, 3.2))
    a.grid(1, ticks=False)
    T = [i * math.pi / 60 for i in range(121)]
    for c in (1, 4, 9, 16):
        f.polyline([a.px(math.sqrt(c) * math.cos(t), math.sqrt(c / 3) * math.sin(t)) for t in T], "dg-plot-2", guard=False)
    pts = [(2, 0), (1, 1), (-1.5, math.sqrt((4 - 2.25) / 3))]
    for (x, y) in pts:
        g = (2 * x, 6 * y)
        a.vec((x, y), (x + 0.22 * g[0], y + 0.22 * g[1]), 1)
        a.dot((x, y), "dg-dot", 4.5)
    a.seg((1 - 1.2, 1 + 0.4), (1 + 1.2, 1 - 0.4), "dg-plot-3", dash=False)
    a.label((1.44, 2.32), "∇f(1, 1) = (2, 6)", "dg-c1", "start", dx=8)
    a.label((2.88, 0), "∇f(2, 0) = (4, 0)", "dg-c1", "start", dx=8, dy=-10)
    a.label((-2.16, 2.72), "∇f(−1.5, 0.76)", "dg-c1", "end", dx=-4)
    a.label((2.2, 0.6), "tangent", "dg-c3", "start", dx=6, dy=-6)
    a.label((0, -1.0 * math.sqrt(1 / 3)), "f = 1", "dg-c2", "start", dx=6, dy=-6)
    a.label((0, -2 / math.sqrt(3)), "f = 4", "dg-c2", "start", dx=6, dy=-6)
    a.label((0, -3 / math.sqrt(3)), "f = 9", "dg-c2", "start", dx=6, dy=-6)
    a.label((0, -4 / math.sqrt(3)), "f = 16", "dg-c2", "start", dx=6, dy=-6)
    X = 520
    f.text(X, 60, "contours: lines where f", "dg-s", "start")
    f.text(X, 78, "has one fixed value", "dg-s", "start")
    f.text(X, 116, "the gradient arrow is", "dg-n", "start")
    f.text(X, 134, "perpendicular to the", "dg-n", "start")
    f.text(X, 152, "contour and points uphill", "dg-n", "start")
    f.text(X, 190, "long arrow = steep:", "dg-s", "start")
    f.text(X, 208, "contours packed tightly", "dg-s", "start")
    f.text(350, 366, "Arrows drawn at 0.22 × their true length. Steepest in y, because f grows 3 times faster in y.", "dg-s")
    return f, PG, "The gradient at each point is perpendicular to the contour line through it and points toward higher values."


def partial_slice():
    f = Figure("m-partial-slice", 760, 330, "A partial derivative is the slope of a one-variable slice",
               "Left: contour lines of f(x, y) = x squared + 3 y squared with a horizontal dashed line at y = 1 and a vertical dashed line "
               "at x = 1, crossing at the point (1, 1). Right: the slice along y = 1, the curve g(x) = f(x, 1) = x squared + 3, with its "
               "tangent at x = 1 of slope 2. That slope is the partial derivative of f with respect to x at (1, 1).")
    a = f.axes((30, 30, 300, 230), (-2.6, 2.6), (-2, 2))
    a.grid(1, ticks=False)
    T = [i * math.pi / 60 for i in range(121)]
    for c in (1, 4):
        f.polyline([a.px(math.sqrt(c) * math.cos(t), math.sqrt(c / 3) * math.sin(t)) for t in T], "dg-plot-2", guard=False)
    a.seg((-2.6, 1), (2.6, 1), "dg-plot-3", dash=True)
    a.seg((1, -2), (1, 2), "dg-v0", dash=True)
    a.dot((1, 1), "dg-dot", 5)
    a.label((-2.5, 1), "slice y = 1", "dg-c3", "start", dy=-8)
    a.label((1, -1.7), "slice x = 1", "dg-n", "start", dx=6)
    a.label((1, 1), "(1, 1)", "dg-n", "start", dx=8, dy=-8)
    f.text(180, 20, "top view: contours of f", "dg-t")
    b = f.axes((420, 30, 310, 230), (-2.5, 2.5), (0, 10))
    b.grid(1, ticks=False)
    for k in (-2, -1, 1, 2):
        X, Y = b.px(k, 0)
        f.text(X, Y + 14, str(k).replace("-", "−"), "dg-tick", check=False, tick=True)
    for v in (2, 4, 6, 8):
        X, Y = b.px(0, v)
        f.text(X - 6, Y + 4, str(v), "dg-tick", anchor="end", check=False, tick=True)
    b.curve(lambda x: x * x + 3, -2.5, 2.5, "dg-plot-3", n=100)
    b.curve(lambda x: 2 * (x - 1) + 4, -0.2, 2.5, "dg-v0", n=20)
    b.dot((1, 4), "dg-dot", 5)
    b.label((0.15, 9.3), "g(x) = x² + 3", "dg-c3", "start")
    b.label((2.45, 0.8), "slope 2 = ∂f/∂x", "dg-n", "end")
    f.text(575, 20, "side view of the slice y = 1", "dg-t")
    f.text(380, 300, "Freeze y, and f becomes an ordinary one-variable function of x. Its slope is ∂f/∂x.", "dg-s")
    f.text(380, 320, "Freeze x = 1 instead: f(1, y) = 1 + 3y², slope 6y = 6 at y = 1. That is ∂f/∂y.", "dg-s")
    return f, PG, "Hold every other input fixed and the function becomes a curve in one variable. A partial derivative is that curve's slope."


def directional_fig():
    f = Figure("m-directional", 700, 360, "The directional derivative is the gradient's shadow on a direction",
               "The gradient g = (3, 4), length 5, drawn from a point. A unit vector u makes a 60 degree angle with it. Dropping a "
               "perpendicular from the tip of g onto the line of u gives a shadow of length 5 cos 60 degrees = 2.5: the rate f changes "
               "when you move along u. Along g itself the rate is 5, the most possible; at 90 degrees it is 0; opposite g it is -5.")
    a = f.axes((40, 20, 420, 300), (-1, 6), (-1, 4.5))
    a.grid(1, ticks=False)
    g = (3, 4)
    th = math.atan2(4, 3) - math.radians(60)
    u = (math.cos(th), math.sin(th))
    a.seg((-0.6 * u[0], -0.6 * u[1]), (5.5 * u[0], 5.5 * u[1]), "dg-v0", dash=True, guard=True)
    a.vec((0, 0), g, 1)
    a.vec((0, 0), (u[0], u[1]), 3)
    sh = 2.5
    a.seg(g, (sh * u[0], sh * u[1]), "dg-v0", dash=True)
    a.seg((0, 0), (sh * u[0], sh * u[1]), "dg-v2", dash=False)
    a.label(g, "g = ∇f = (3, 4), length 5", "dg-c1", "start", dx=-60, dy=-12)
    a.label((u[0], u[1]), "u", "dg-c3", "end", dx=-6, dy=22)
    a.label((sh * u[0], sh * u[1]), "shadow 2.5", "dg-c2", "end", dx=-6, dy=22)
    a.label((0.55, 0.32), "60°", "dg-n", "start", dx=12, dy=-18)
    X = 490
    f.text(X, 60, "rate of change along u:", "dg-n", "start")
    f.text(X, 82, "Dᵤf = ∇f · u = ‖∇f‖ cos θ", "dg-c1", "start")
    f.text(X, 120, "θ = 0°:   5 (steepest up)", "dg-s", "start")
    f.text(X, 140, "θ = 60°:  2.5", "dg-s", "start")
    f.text(X, 160, "θ = 90°:  0 (along a contour)", "dg-s", "start")
    f.text(X, 180, "θ = 180°: −5 (steepest down)", "dg-s", "start")
    f.text(350, 350, "Every direction's rate is a shadow of one vector, the gradient. So the gradient direction wins.", "dg-s")
    return f, PG, "Moving in direction u changes f at the rate gradient · u, the shadow of the gradient on u. It is largest along the gradient itself."


def chain_paths():
    d = Diagram("m-chain-paths", 760, 260, "The multivariable chain rule: multiply along each path, add the paths",
                "t feeds two boxes, x(t) and y(t). Both feed f(x, y). The arrow from t to x carries dx/dt, from t to y carries dy/dt, from x "
                "to f carries the partial of f with respect to x, and from y to f the partial with respect to y. The total derivative of f "
                "with respect to t is the sum over the two paths of the products along each path.")
    d.box("t", 20, 90, 110, 56, "t", ["one input"])
    d.box("x", 300, 20, 160, 56, "x = x(t)", [], cls="dg-hl")
    d.box("y", 300, 160, 160, 56, "y = y(t)", [], cls="dg-hl")
    d.box("f", 620, 90, 120, 56, "f(x, y)", ["output"], cls="dg-hl-2")
    d.arrow("t", "x", "r", "l", label="dx/dt", offa=-14)
    d.arrow("t", "y", "r", "l", label="dy/dt", offa=14)
    d.arrow("x", "f", "r", "l", label="∂f/∂x")
    d.arrow("y", "f", "r", "l", label="∂f/∂y")
    d.note(380, 244, "df/dt = (∂f/∂x)(dx/dt) + (∂f/∂y)(dy/dt). Backpropagation does exactly this, for millions of paths.")
    return d, PG, "When an input reaches the output by several routes, multiply the slopes along each route and add the routes."


def gd_2d():
    f = Figure("m-gd-2d", 700, 370, "Gradient descent on f(x, y) = x squared + 3 y squared with two learning rates",
               "Contours of the bowl f = x squared + 3 y squared. Both runs start at (-2.5, 1.2). With learning rate 0.1 (teal) each step "
               "multiplies x by 0.8 and y by 0.4, so the path curves smoothly into the minimum. With learning rate 0.3 (pink) each step "
               "multiplies x by 0.4 and y by -0.8: x shrinks fast but y overshoots and flips sign every step, a zig-zag. Any learning rate "
               "above 1/3 makes y grow and the run diverge.")
    a = f.axes((40, 20, 620, 270), (-3, 3), (-1.4, 1.4))
    a.grid(1, ticks=False)
    T = [i * math.pi / 60 for i in range(121)]
    for c in (0.5, 2, 4.5):
        f.polyline([a.px(math.sqrt(c) * math.cos(t), math.sqrt(c / 3) * math.sin(t)) for t in T], "dg-plot-2", guard=False)
    for eta, c in ((0.1, 1), (0.3, 3)):
        p = (-2.5, 1.2)
        pts = [p]
        for _ in range(8):
            p = (p[0] * (1 - 2 * eta), p[1] * (1 - 6 * eta))
            pts.append(p)
        for s, q in zip(pts, pts[1:]):
            if math.hypot(q[0] - s[0], q[1] - s[1]) > 0.08:
                a.vec(s, q, c)
    a.dot((-2.5, 1.2), "dg-dot", 5)
    a.dot((0, 0), "dg-dot-1", 5)
    a.label((-2.5, 1.2), "start (−2.5, 1.2)", "dg-n", "start", dx=10, dy=-4)
    a.label((-2.0, -1.2), "η = 0.3: zig-zags in y", "dg-c3", "start", dx=-30)
    a.label((-1.6, 0.75), "η = 0.1: smooth", "dg-c1", "start")
    a.label((0, 0), "minimum", "dg-n", "start", dx=10, dy=18)
    f.text(350, 318, "Each step: (x, y) ← (x, y) − η (2x, 6y), so x shrinks by (1 − 2η) and y by (1 − 6η).", "dg-s")
    f.text(350, 340, "η = 0.1: factors 0.8 and 0.4.   η = 0.3: factors 0.4 and −0.8 (a flip).   η > 1/3: |1 − 6η| > 1, it blows up.", "dg-s")
    return f, PG, "The steep direction sets the speed limit: the learning rate must stay below 2 divided by the largest curvature."


def norm_steepest():
    f = Figure("m-norm-steepest", 760, 344, "Steepest descent under three different rulers",
               "Three panels, each with the gradient g = (2, 1) and the set of all steps of size 1 under a different norm. Left, the "
               "Euclidean norm: the unit circle; the best step is minus g divided by its length, (-0.89, -0.45). Middle, the max norm: "
               "the unit square; the best step is the corner (-1, -1), minus the sign of g, which is sign descent. Right, the L1 norm: the "
               "diamond; the best step is (-1, 0), moving only the coordinate with the biggest gradient.")
    g = (2, 1)
    specs = [("L2 ruler: circle", "step = −g / ‖g‖₂", "(−0.89, −0.45): plain gradient descent", (-2 / math.sqrt(5), -1 / math.sqrt(5)), "circle"),
             ("L∞ ruler: square", "step = −sign(g)", "(−1, −1): sign descent, like Adam or Lion", (-1, -1), "square"),
             ("L1 ruler: diamond", "step = −e (largest |gᵢ|)", "(−1, 0): one coordinate at a time", (-1, 0), "diamond")]
    for i, (title, rule, res, step, shape) in enumerate(specs):
        X0 = 20 + i * 250
        a = f.axes((X0 + 15, 50, 200, 200), (-1.6, 1.6), (-1.6, 1.6))
        a.grid(1, ticks=False)
        if shape == "circle":
            T = [k * math.pi / 60 for k in range(121)]
            f.polyline([a.px(math.cos(t), math.sin(t)) for t in T], "dg-plot-2", guard=False)
        elif shape == "square":
            f.polyline([a.px(*p) for p in ((-1, -1), (1, -1), (1, 1), (-1, 1), (-1, -1))], "dg-plot-2", guard=False)
        else:
            f.polyline([a.px(*p) for p in ((0, -1), (1, 0), (0, 1), (-1, 0), (0, -1))], "dg-plot-2", guard=False)
        a.vec((0, 0), (0.6 * g[0] / 1.0 * 0.5 * 1.6, 0.6 * g[1] * 0.5 * 1.6), 0)
        a.vec((0, 0), step, 1)
        a.dot(step, "dg-dot", 4.5)
        f.text(X0 + 115, 30, title, "dg-c2")
        f.text(X0 + 115, 276, rule, "dg-n")
        f.text(X0 + 115, 296, res, "dg-s")
        a.label((0.96, 0.48), "g", "dg-n", "start", dx=6, dy=-4)
    f.text(380, 332, "Same gradient, different idea of 'size of a step', different best step. Muon uses the spectral norm for matrices.", "dg-s")
    return f, PG, "The steepest step depends on how you measure step size. The usual gradient is the answer for the Euclidean ruler only."


JH = CA + "math-jacobians-hessians.html"
TS = CA + "math-taylor-series.html"


def jac_layout():
    d = Diagram("m-jacobian-layout", 760, 300, "The Jacobian matrix: one row per output, one column per input",
                "A function with 3 inputs x1, x2, x3 and 2 outputs f1, f2 has a 2 by 3 Jacobian. Entry in row i and column j is the "
                "partial derivative of output i with respect to input j. Row 1 is the gradient of f1, laid flat. Column 2 says how a "
                "nudge to x2 moves both outputs.")
    X0, Y0, CW, CH = 200, 66, 120, 52
    for i in range(2):
        cells = [(f"c{i}{j}", CW, f"∂f{'₁₂'[i]}/∂x{'₁₂₃'[j]}", (), "dg-hl" if j == 1 else ("dg-hl-2" if i == 0 else "dg-box"))
                 for j in range(3)]
        d.strip(f"row{i}", X0, Y0 + i * (CH + 8), cells, CH)
    for j in range(3):
        d.note(X0 + CW * j + CW / 2, Y0 - 16, f"input x{'₁₂₃'[j]}", cls="dg-n")
    for i in range(2):
        d.note(X0 - 16, Y0 + i * (CH + 8) + CH / 2 + 5, f"output f{'₁₂'[i]}", anchor="end", cls="dg-n")
    d.note(X0 + 3 * CW + 20, Y0 + CH / 2 + 5, "row 1 = (∇f₁)ᵀ", anchor="start", cls="dg-n")
    d.note(X0 + 3 * CW + 20, Y0 + CH / 2 + 23, "the gradient of f₁, laid flat", anchor="start")
    d.note(X0 + CW * 1.5, Y0 + 2 * CH + 34, "column 2: how a nudge to x₂ moves every output", cls="dg-n")
    d.note(380, 236, "Shape rule: J has m rows (outputs) and n columns (inputs), so J is m × n and JΔx has the output's shape.", )
    d.note(380, 260, "Here m = 2 and n = 3. For a scalar loss, m = 1 and the Jacobian is the gradient written as a row.")
    return d, JH, "Read across a row to see what one output depends on. Read down a column to see what one input affects."


def jac_local():
    f = Figure("m-jacobian-local", 760, 380, "Near a point, a curved map looks like its Jacobian",
               "Left: a grid in the (x, y) plane with a small shaded square around the point (1, 0.5). Right: the map F(x, y) = "
               "(x squared minus y squared, 2 x y) bends the grid lines into curves and sends the square to a curved patch around (0.75, 1). "
               "The dashed parallelogram is the square mapped by the Jacobian J = [[2, -1], [1, 2]] instead of by F. It nearly matches the "
               "curved patch. Its area is det J = 5 times the square's area.")
    F = lambda x, y: (x * x - y * y, 2 * x * y)
    L = f.axes((30, 40, 270, 270), (0.5, 1.5), (0.0, 1.0))
    R = f.axes((420, 40, 320, 300), (-0.6, 2.1), (0.0, 2.6))
    gx = [0.6 + 0.2 * k for k in range(5)]
    for v in gx:
        f.line(L.px(v, 0.1), L.px(v, 0.9), "dg-grid", guard=False, z=0)
        f.polyline([R.px(*F(v, 0.1 + 0.8 * i / 40)) for i in range(41)], "dg-v0", guard=False)
    for v in [0.1 + 0.2 * k for k in range(5)]:
        f.line(L.px(0.6, v), L.px(1.4, v), "dg-grid", guard=False, z=0)
        f.polyline([R.px(*F(0.6 + 0.8 * i / 40, v)) for i in range(41)], "dg-v0", guard=False)
    sq = [(0.9, 0.4), (1.1, 0.4), (1.1, 0.6), (0.9, 0.6)]
    L.polygon(sq, "dg-fill-1")
    L.dot((1, 0.5), "dg-dot", 4.5)
    edge = []
    for (a, b), (c, e) in zip(sq, sq[1:] + sq[:1]):
        edge += [F(a + (c - a) * t / 20, b + (e - b) * t / 20) for t in range(20)]
    R.polygon(edge, "dg-fill-1")
    J = ((2, -1), (1, 2))
    par = [(0.75 + J[0][0] * (x - 1) + J[0][1] * (y - 0.5), 1 + J[1][0] * (x - 1) + J[1][1] * (y - 0.5)) for x, y in sq]
    for p, q in zip(par, par[1:] + par[:1]):
        R.seg(p, q, "dg-plot-3", dash=True, guard=False)
    R.dot((0.75, 1), "dg-dot", 4.5)
    f.arrow((312, 175), (408, 175), 1, guard=False)
    f.text(360, 162, "F", "dg-c1")
    f.text(165, 28, "input plane: a small square", "dg-c1")
    f.text(580, 28, "output plane: F bends the grid", "dg-c1")
    f.text(165, 334, "square of side 0.2 around (1, 0.5)", "dg-s")
    f.text(165, 352, "area 0.04", "dg-s")
    f.text(560, 360, "dashed: J times the square. Area 5 × 0.04 = 0.2 = |det J| × 0.04", "dg-s")
    return f, JH, "Zoom in far enough and F acts like the matrix J: it turns small squares into parallelograms whose area is |det J| times larger."


def jvp_vjp():
    d = Diagram("m-jvp-vjp", 760, 330, "Forward mode multiplies Jacobians from the input side, reverse mode from the loss side",
                "A network x to h to z to the loss L has Jacobians J1 (size h by n), J2 (size k by h) and J3 (size 1 by k). The gradient "
                "is J3 J2 J1. Forward mode pushes a tangent vector v of size n through J1, J2 and J3, giving one number per pass: one "
                "directional derivative. Reverse mode pulls the row vector 1 back through J3, J2 and J1, giving the whole gradient of size "
                "n in one pass. That is backpropagation.")
    d.group(14, 14, 732, 128, "FORWARD MODE (JVP): left to right")
    d.box("v", 30, 54, 120, 64, "v", ["size n"])
    d.box("a1", 220, 54, 120, 64, "J₁v", ["size h"], cls="dg-hl")
    d.box("a2", 410, 54, 120, 64, "J₂J₁v", ["size k"], cls="dg-hl")
    d.box("a3", 600, 54, 130, 64, "J₃J₂J₁v", ["1 number"], cls="dg-hl")
    d.arrow("v", "a1", label="J₁")
    d.arrow("a1", "a2", label="J₂")
    d.arrow("a2", "a3", label="J₃")
    d.group(14, 158, 732, 128, "REVERSE MODE (VJP): right to left")
    d.box("g", 24, 198, 150, 64, "∇L = 1·J₃J₂J₁", ["size n"], cls="dg-hl-2")
    d.box("b2", 220, 198, 120, 64, "1·J₃J₂", ["size h"], cls="dg-hl-2")
    d.box("b3", 410, 198, 120, 64, "1·J₃", ["size k"], cls="dg-hl-2")
    d.box("u", 600, 198, 130, 64, "1", ["dL/dL"])
    d.arrow("u", "b3", fa="l", fb="r", label="J₃")
    d.arrow("b3", "b2", fa="l", fb="r", label="J₂")
    d.arrow("b2", "g", fa="l", fb="r", label="J₁")
    d.note(380, 312, "One forward pass gives one directional derivative. One reverse pass gives all n gradient entries of a scalar loss.")
    return d, JH, "Nobody builds the full Jacobians. Forward mode carries a vector forward (JVP); reverse mode carries a row vector backward (VJP)."


def _contour_cubic(a, c, xr, yr):
    """Level set x^3 - 3xy + y^2 = c drawn as y = (3x +- sqrt(D)) / 2 with D = 9x^2 - 4x^3 + 4c."""
    D = lambda x: 9 * x * x - 4 * x ** 3 + 4 * c
    n = 700
    xs = [xr[0] + (xr[1] - xr[0]) * i / n for i in range(n + 1)]

    def root(x0, x1):
        for _ in range(60):
            m = (x0 + x1) / 2
            if (D(m) >= 0) == (D(x0) >= 0):
                x0 = m
            else:
                x1 = m
        return (x0 + x1) / 2
    runs, cur = [], []
    for i, x in enumerate(xs):
        if D(x) >= 0:
            if not cur and i > 0:
                cur.append(("r", root(xs[i - 1], x)))
            cur.append(("x", x))
        elif cur:
            cur.append(("r", root(xs[i - 1], x)))
            runs.append(cur)
            cur = []
    if cur:
        runs.append(cur)
    for run in runs:
        xsr = [v for _, v in run]
        plus = [(x, (3 * x + math.sqrt(max(D(x), 0))) / 2) for x in xsr]
        minus = [(x, (3 * x - math.sqrt(max(D(x), 0))) / 2) for x in xsr]
        closed_l, closed_r = run[0][0] == "r", run[-1][0] == "r"
        segs = []
        if closed_r and closed_l:
            segs = [plus + minus[::-1] + plus[:1]]
        elif closed_r:
            segs = [plus + minus[::-1]]
        elif closed_l:
            segs = [minus[::-1] + plus]
        else:
            segs = [plus, minus]
        for s in segs:
            pts, out = [], []
            for (x, y) in s:
                if yr[0] <= y <= yr[1]:
                    pts.append(a.px(x, y))
                elif pts:
                    out.append(pts)
                    pts = []
            if pts:
                out.append(pts)
            for p in out:
                if len(p) > 1:
                    a.f.polyline(p, "dg-plot-2", guard=False)


def hess_critical():
    f = Figure("m-hessian-critical", 760, 400, "Contours of f(x, y) = x cubed minus 3 x y plus y squared, with a saddle and a minimum",
               "Contour lines of f. Two points have zero gradient. At (0, 0) the Hessian [[0, -3], [-3, 2]] has eigenvalues about 4.16 "
               "and -2.16, one positive and one negative, so it is a saddle: f curves up along one arrow and down along the other. At "
               "(1.5, 2.25) the Hessian [[9, -3], [-3, 2]] has eigenvalues about 10.11 and 0.89, both positive, so it is a local minimum "
               "with f = -1.6875, circled by closed contour loops.")
    a = f.axes((40, 20, 440, 340), (-1.5, 3.0), (-1.0, 4.0))
    a.grid(1)
    for c in (-1.5, -1.0, -0.4, 0.0, 1.5, 4.0):
        _contour_cubic(a, c, (-1.5, 3.0), (-1.0, 4.0))
    up = (0.585, -0.811)
    dn = (0.811, 0.585)
    a.vec((0, 0), (0.9 * up[0], 0.9 * up[1]), 1)
    a.vec((0, 0), (-0.9 * up[0], -0.9 * up[1]), 1)
    a.vec((0, 0), (0.9 * dn[0], 0.9 * dn[1]), 3)
    a.vec((0, 0), (-0.9 * dn[0], -0.9 * dn[1]), 3)
    a.dot((0, 0), "dg-dot", 5)
    a.dot((1.5, 2.25), "dg-dot-1", 5)
    a.label((1.5, 2.25), "minimum", "dg-n", "start", dx=12, dy=-6)
    a.label((-1.35, 0.55), "saddle", "dg-n", "start")
    X = 500
    f.text(X, 40, "∇f = (3x² − 3y, −3x + 2y)", "dg-n", "start")
    f.text(X, 62, "zero at (0, 0) and (1.5, 2.25)", "dg-s", "start")
    f.text(X, 104, "saddle at (0, 0)", "dg-c3", "start")
    f.text(X, 126, "H = [[0, −3], [−3, 2]]", "dg-s", "start")
    f.text(X, 146, "λ ≈ 4.16 and −2.16: mixed signs", "dg-s", "start")
    f.text(X, 166, "teal: curves up · pink: curves down", "dg-s", "start")
    f.text(X, 208, "minimum at (1.5, 2.25)", "dg-c1", "start")
    f.text(X, 230, "H = [[9, −3], [−3, 2]]", "dg-s", "start")
    f.text(X, 250, "λ ≈ 10.11 and 0.89: both positive", "dg-s", "start")
    f.text(X, 270, "f = −1.6875, closed loops around it", "dg-s", "start")
    f.text(X, 312, "contour levels:", "dg-s", "start")
    f.text(X, 330, "−1.5, −1, −0.4, 0, 1.5, 4", "dg-s", "start")
    f.text(380, 392, "The gradient is zero at both points. Only the Hessian's eigenvalue signs tell them apart.", "dg-s")
    return f, JH, "Same zero gradient, different shape: mixed-sign Hessian eigenvalues mean a saddle, all-positive mean a minimum."


def gauss_newton():
    d = Diagram("m-gauss-newton", 760, 250, "The Hessian of a loss splits into a Gauss-Newton part and a model-curvature part",
                "The Hessian of the loss with respect to the weights equals the Gauss-Newton matrix, J transpose times the Hessian of "
                "the loss with respect to the outputs times J, plus a second term: the sum over outputs of the loss's slope for that output "
                "times the Hessian of that output with respect to the weights. The first part is always positive semidefinite for MSE and "
                "cross-entropy. The second can be negative and shrinks when the model fits the data.")
    d.box("h", 20, 50, 190, 84, "∇²L (weights)", ["full Hessian", "can be indefinite"])
    d.box("gn", 260, 50, 220, 84, "Jᵀ · ∇²L(z) · J", ["Gauss-Newton matrix", "always PSD for MSE, CE"], cls="dg-hl")
    d.box("r", 530, 50, 210, 84, "Σₐ (∂L/∂zₐ) ∇²zₐ", ["model's own curvature", "may be negative"], cls="dg-hl-2")
    d.note(235, 98, "=", cls="dg-n")
    d.note(505, 98, "+", cls="dg-n")
    d.note(370, 168, "∇²L(z): the loss's curvature in z,", cls="dg-s")
    d.note(370, 186, "seen through the Jacobian J", cls="dg-s")
    d.note(635, 168, "weighted by the residuals ∂L/∂z,", cls="dg-s")
    d.note(635, 186, "small when the model fits well", cls="dg-s")
    d.note(380, 230, "z = model outputs (logits), J = ∂z/∂w. Gauss-Newton, Fisher (for cross-entropy) and K-FAC all keep the first part.")
    return d, JH, "Second-order optimizers usually keep only the Gauss-Newton part: it is never negative, so its steps always point downhill."


def taylor_orders():
    f = Figure("m-taylor-orders", 760, 360, "Taylor polynomials of sin x around 0 of order 1, 3 and 5",
               "The curve sin x from -5 to 5, with its Taylor polynomials around 0. Order 1 is the line y = x, good only near 0. "
               "Order 3, x minus x cubed over 6, follows sin x until about x = 1.5. Order 5 adds x to the fifth over 120 and follows it "
               "until about x = 2.5. Each extra term widens the region where the polynomial matches.")
    a = f.axes((40, 20, 520, 300), (-5, 5), (-2.5, 2.5))
    a.grid(1)
    a.curve(math.sin, -5, 5, "dg-plot", n=200)
    a.curve(lambda x: x, -5, 5, "dg-v0", n=40)
    a.curve(lambda x: x - x ** 3 / 6, -5, 5, "dg-plot-2", n=200)
    a.curve(lambda x: x - x ** 3 / 6 + x ** 5 / 120, -5, 5, "dg-plot-3", n=200)
    X = 580
    f.text(X, 50, "sin x", "dg-c1", "start")
    f.text(X, 82, "order 1: x", "dg-n", "start")
    f.text(X, 114, "order 3: x − x³/6", "dg-c2", "start")
    f.text(X, 146, "order 5: + x⁵/120", "dg-c3", "start")
    f.text(X, 196, "at x = 0.5:", "dg-s", "start")
    f.text(X, 216, "sin = 0.479426", "dg-s", "start")
    f.text(X, 236, "order 1: 0.5", "dg-s", "start")
    f.text(X, 256, "order 3: 0.479167", "dg-s", "start")
    f.text(X, 276, "order 5: 0.479427", "dg-s", "start")
    f.text(300, 350, "More terms match sin x over a wider range. Near 0, even order 3 is almost exact.", "dg-s")
    return f, TS, "Each higher order adds a correction term and stays close to sin x over a wider stretch around the center."


def taylor_radius():
    f = Figure("m-taylor-radius", 760, 360, "Taylor polynomials of ln(1 + x) only work for x between -1 and 1",
               "The curve ln(1 + x) for x from -0.9 to 2.5 with its Taylor polynomials around 0 of order 2, 5 and 12. Left of x = 1 "
               "the higher orders hug the curve more closely. Right of x = 1 they swing away wildly, and higher orders swing away faster: "
               "the series has radius of convergence 1.")
    a = f.axes((40, 20, 520, 300), (-1, 2.5), (-2.5, 2.5))
    a.grid(1)

    def T(n):
        return lambda x: sum((-1) ** (k + 1) * x ** k / k for k in range(1, n + 1))
    a.curve(lambda x: math.log(1 + x), -0.92, 2.5, "dg-plot", n=200)
    a.curve(T(2), -1, 2.5, "dg-v0", n=120)
    a.curve(T(5), -1, 2.5, "dg-plot-2", n=200)
    a.curve(T(12), -1, 2.5, "dg-plot-3", n=300)
    a.seg((1, -2.5), (1, 2.5), "dg-v0", dash=True, guard=False)
    X = 580
    f.text(X, 50, "ln(1 + x)", "dg-c1", "start")
    f.text(X, 82, "order 2", "dg-n", "start")
    f.text(X, 114, "order 5", "dg-c2", "start")
    f.text(X, 146, "order 12", "dg-c3", "start")
    f.text(X, 196, "dashed line: x = 1", "dg-s", "start")
    f.text(X, 216, "inside: more terms help", "dg-s", "start")
    f.text(X, 236, "outside: more terms hurt", "dg-s", "start")
    f.text(300, 350, "A Taylor series can stop working past a distance called its radius of convergence. Here it is 1.", "dg-s")
    return f, TS, "Inside the radius of convergence, more terms mean a better fit. Outside it, the polynomials fly away."


def newton_steps():
    f = Figure("m-newton-steps", 760, 360, "Newton's method jumps to the bottom of a fitted parabola",
               "The curve f(x) = e to the x minus 2x, with its minimum at x = ln 2, about 0.693. At x0 = 0 the quadratic Taylor model "
               "1 - x + x squared over 2 has its bottom at x = 1, so Newton jumps to x1 = 1. At x1 the new parabola has its bottom at "
               "about 0.736, the next point x2. The next jumps land at 0.69404 and 0.693148: the error roughly squares each step.")
    fn = lambda x: math.exp(x) - 2 * x
    a = f.axes((50, 20, 480, 290), (-0.6, 1.9), (0.4, 2.2))
    a.curve(fn, -0.6, 1.9, "dg-plot", n=200)
    a.curve(lambda x: 1 - x + x * x / 2, -0.6, 1.9, "dg-plot-2", n=120)
    e = math.e
    q1 = lambda x: (e - 2) + (e - 2) * (x - 1) + e / 2 * (x - 1) ** 2
    a.curve(q1, -0.6, 1.9, "dg-plot-3", n=120)
    for x0 in (0.0, 1.0, 0.7357588823):
        a.dot((x0, fn(x0)), "dg-dot", 4.5)
    a.label((0.0, 1.0), "x₀ = 0", "dg-n", "end", dx=-8, dy=18)
    a.label((1.0, fn(1.0)), "x₁ = 1", "dg-n", "start", dx=8, dy=18)
    a.label((0.7358, fn(0.7358)), "x₂ ≈ 0.736", "dg-n", "end", dx=-8, dy=24)
    X = 550
    f.text(X, 50, "f(x) = eˣ − 2x", "dg-c1", "start")
    f.text(X, 82, "model at x₀: 1 − x + x²/2", "dg-c2", "start")
    f.text(X, 102, "bottom at x = 1", "dg-s", "start")
    f.text(X, 134, "model at x₁ (dashed)", "dg-c3", "start")
    f.text(X, 154, "bottom at x ≈ 0.736", "dg-s", "start")
    f.text(X, 196, "error |x − ln 2|:", "dg-s", "start")
    f.text(X, 216, "0.69, 0.31, 0.043,", "dg-s", "start")
    f.text(X, 236, "0.00090, 0.0000004", "dg-s", "start")
    f.text(X, 256, "(roughly squares each step)", "dg-s", "start")
    f.text(300, 346, "Newton: fit the quadratic Taylor model at the current point, then jump to its minimum.", "dg-s")
    return f, TS, "Each Newton step replaces f by its quadratic Taylor model and jumps to the model's minimum."


def quad_lr():
    f = Figure("m-quad-lr", 760, 350, "The quadratic Taylor model picks a learning rate along the gradient",
               "For f(x, y) = x squared + 3 y squared + 0.5 x to the fourth at (1, 1), the gradient is (4, 6). The solid curve is the "
               "true loss after a step of size eta along minus the gradient. The dashed parabola is its quadratic Taylor model "
               "4.5 - 52 eta + 172 eta squared. The model's minimum is at eta about 0.151, and the model returns to the starting "
               "loss at about 0.302, twice that. Beyond it the step makes things worse.")
    phi = lambda t: (1 - 4 * t) ** 2 + 3 * (1 - 6 * t) ** 2 + 0.5 * (1 - 4 * t) ** 4
    q = lambda t: 4.5 - 52 * t + 172 * t * t
    a = f.axes((50, 20, 480, 280), (0, 0.36), (0, 5.2))
    a.grid(1, ticks=False)
    for k in (0.1, 0.2, 0.3):
        X, Y = a.px(k, 0)
        f.text(X, Y + 16, fmt(k), "dg-tick", check=False, tick=True)
    for k in (1, 2, 3, 4, 5):
        X, Y = a.px(0, k)
        f.text(X - 6, Y + 4, str(k), "dg-tick", anchor="end", check=False, tick=True)
    a.curve(phi, 0, 0.36, "dg-plot", n=120)
    a.curve(q, 0, 0.36, "dg-plot-3", n=120)
    es = 52 / 344
    a.seg((es, 0), (es, q(es)), "dg-v0", dash=True, guard=False)
    a.seg((2 * es, 0), (2 * es, 4.5), "dg-v0", dash=True, guard=False)
    a.dot((es, q(es)), "dg-dot", 4.5)
    a.dot((2 * es, 4.5), "dg-dot", 4.5)
    a.dot((0, 4.5), "dg-dot-1", 4.5)
    a.label((0, 4.5), "start: loss 4.5", "dg-n", "start", dx=10, dy=-8)
    a.label((es, 1.3), "η* ≈ 0.151", "dg-n")
    a.label((2 * es, 4.5), "2η* ≈ 0.302", "dg-n", "end", dx=-10, dy=-8)
    X = 550
    f.text(X, 50, "true loss along −g", "dg-c1", "start")
    f.text(X, 82, "quadratic model", "dg-c3", "start")
    f.text(X, 102, "4.5 − 52η + 172η²", "dg-s", "start")
    f.text(X, 142, "η* = ‖g‖² / gᵀHg", "dg-n", "start")
    f.text(X, 162, "= 52 / 344 ≈ 0.151", "dg-s", "start")
    f.text(X, 202, "the model says: any η", "dg-s", "start")
    f.text(X, 222, "below 2η* lowers the loss", "dg-s", "start")
    f.text(X, 262, "the true curve is lower", "dg-s", "start")
    f.text(X, 282, "here; the model is local", "dg-s", "start")
    f.text(300, 338, "Horizontal axis: step size η. The quadratic model is exact at η = 0 and drifts away for big steps.", "dg-s")
    return f, TS, "Along the gradient, the quadratic model is a parabola in the step size. Its bottom is the best step; twice that is where gains vanish."


def taylorseer_fig():
    f = Figure("m-taylorseer", 760, 360, "Forecasting skipped diffusion steps: reuse, first order and second order",
               "A feature value changes smoothly over denoising steps (solid curve, rising and slowly levelling off). The model is fully run at "
               "steps 0, 4 and 8 (big dots). For steps 9 to 12 it is skipped. Reusing the step 8 value gives flat open dots that fall "
               "further behind (error 0.20 at step 12). A first-order forecast extends the slope from steps 4 to 8 and overshoots "
               "(error 0.13). A second-order forecast also uses the bend from steps 0, 4 and 8 and stays closest (error 0.02).")
    F = lambda s: 1.4 * (1 - math.exp(-0.12 * s))
    a = f.axes((50, 30, 500, 270), (-0.5, 13), (-0.15, 1.3))
    for s in range(0, 13):
        X, Y = a.px(s, -0.15)
        f.text(X, Y + 16, str(s), "dg-tick", check=False, tick=True)
    f.line(a.px(-0.5, -0.15), a.px(13, -0.15), "dg-axis", guard=False, z=0)
    a.curve(F, 0, 12.6, "dg-plot", n=160)
    f0, f4, f8 = F(0), F(4), F(8)
    d1 = (f8 - f4) / 4
    d2 = (f8 - 2 * f4 + f0) / 16
    for s in (9, 10, 11, 12):
        k = s - 8
        a.dot((s, f8), "dg-dot-open", 4)
        a.dot((s, f8 + d1 * k), "dg-dot-2", 4)
        a.dot((s, f8 + d1 * k + 0.5 * d2 * k * k), "dg-dot", 4)
    for s in (0, 4, 8):
        a.dot((s, F(s)), "dg-dot-1", 6)
    a.label((0, F(0)), "full run", "dg-n", "start", dx=10, dy=18)
    X = 570
    f.text(X, 60, "true feature", "dg-c1", "start")
    f.text(X, 92, "big dots: model was run", "dg-s", "start")
    f.text(X, 132, "open dots: reuse step 8", "dg-n", "start")
    f.text(X, 164, "first order (slope)", "dg-c2", "start")
    f.text(X, 196, "second order (+ bend)", "dg-c3", "start")
    f.text(X, 236, "TaylorSeer (ICCV 2025)", "dg-s", "start")
    f.text(X, 256, "estimates the slope and", "dg-s", "start")
    f.text(X, 276, "bend by finite differences", "dg-s", "start")
    f.text(300, 336, "Horizontal axis: denoising step. Steps 9 to 12 are not computed, only forecast.", "dg-s")
    return f, TS, "Reusing a cached feature ignores how it moves. A Taylor forecast from the last full steps follows the trend."


MC = CA + "math-matrix-calculus.html"
BP = CA + "math-backpropagation-by-hand.html"


def mc_linear_shapes():
    f = Figure("m-mc-linear-shapes", 760, 400, "The gradients of a linear layer, built from shapes",
               "Top row: the weight gradient. X transpose, of shape d_in by B, times the upstream gradient G, of shape B by d_out, gives "
               "dL/dW, of shape d_in by d_out, the same shape as W. The batch size B is summed away. Bottom row: the input gradient. "
               "G, of shape B by d_out, times W transpose, of shape d_out by d_in, gives dL/dX, of shape B by d_in, the same shape as X.")
    u = 24

    def mat(x, y, w, h, cls, label, lcls="dg-t"):
        f.rect(x, y, w * u, h * u, cls, rx=2)
        f.text(x + w * u / 2, y - 12, label, lcls)

    # row 1: X^T G = dW
    y1 = 62
    mat(40, y1, 2, 4, "dg-fill-0", "Xᵀ: dᵢₙ × B")
    f.text(146, y1 + 2 * u + 6, "×", "dg-t", px=18)
    mat(176, y1, 3, 2, "dg-fill-2", "G: B × dₒᵤₜ", "dg-c2")
    f.text(290, y1 + 2 * u + 6, "=", "dg-t", px=20)
    mat(326, y1, 3, 4, "dg-fill-1", "∂L/∂W: dᵢₙ × dₒᵤₜ", "dg-c1")
    f.text(440, y1 + 22, "weight gradient", "dg-n", "start")
    f.text(440, y1 + 44, "B, the batch, is summed away", "dg-s", "start")
    f.text(440, y1 + 64, "a sum of B outer products xₙgₙᵀ,", "dg-s", "start")
    f.text(440, y1 + 84, "so its rank is at most B", "dg-s", "start")
    # row 2: G W^T = dX
    y2 = 250
    mat(40, y2, 3, 2, "dg-fill-2", "G: B × dₒᵤₜ", "dg-c2")
    f.text(146, y2 + u + 6, "×", "dg-t", px=18)
    mat(176, y2, 4, 3, "dg-fill-0", "Wᵀ: dₒᵤₜ × dᵢₙ")
    f.text(314, y2 + u + 6, "=", "dg-t", px=20)
    mat(346, y2, 4, 2, "dg-fill-3", "∂L/∂X: B × dᵢₙ", "dg-c3")
    f.text(470, y2 + 18, "input gradient", "dg-n", "start")
    f.text(470, y2 + 40, "passed to the layer below", "dg-s", "start")
    f.text(470, y2 + 60, "dₒᵤₜ is summed away", "dg-s", "start")
    f.text(380, 382, "Each result has the shape of the thing it is the gradient of. Only one product of X, G and W fits each shape.", "dg-s")
    return f, MC, "Shapes decide the formulas: the weight gradient must look like W and the input gradient must look like X."


def mc_einsum_grad():
    d = Diagram("m-mc-einsum-grad", 760, 380, "The gradient of an einsum is an einsum with two index strings swapped",
                "Forward: A with indices i j and B with indices j k combine into C with indices i k, summing over j. Backward for A: the "
                "upstream gradient dC with indices i k and B with indices j k combine into dA with indices i j, summing over k. A's "
                "string and C's string trade places. In matrix form dA equals dC times B transpose.")
    d.group(14, 14, 732, 156, 'FORWARD: einsum("ij,jk->ik", A, B)')
    d.box("a", 40, 48, 170, 52, "A", ["indices ij"])
    d.box("b", 40, 108, 170, 52, "B", ["indices jk"])
    d.box("c", 520, 76, 200, 56, "C = AB", ["indices ik (j summed)"], cls="dg-hl")
    d.arrow("a", "c", offb=-12)
    d.arrow("b", "c", offb=12)
    d.group(14, 186, 732, 156, 'BACKWARD for A: einsum("ik,jk->ij", dC, B)')
    d.box("dc", 40, 220, 170, 52, "dC", ["indices ik (upstream)"], cls="dg-hl")
    d.box("b2", 40, 280, 170, 52, "B", ["indices jk"])
    d.box("da", 520, 248, 200, 56, "dA = dC Bᵀ", ["indices ij (k summed)"], cls="dg-hl-2")
    d.arrow("dc", "da", offb=-12)
    d.arrow("b2", "da", offb=12)
    d.note(380, 366, "Rule: to get the gradient of one input, swap its index string with the output's and feed in the upstream gradient.")
    return d, MC, "A's string (ij) and the output's string (ik) trade places. The same rule gives dB with einsum(\"ij,ik->jk\", A, dC)."


def mc_attn_bwd():
    d = Diagram("m-mc-attn-bwd", 760, 400, "The attention backward pass, step by step",
                "Forward, left to right: Q and K make the scores S = Q K transpose over root d, softmax makes P, and P times V makes "
                "the output O. Backward, right to left: from dO we get dV = P transpose dO and dP = dO V transpose. The softmax rule "
                "turns dP into dS = P times (dP minus D), with D the row-wise dot product of dO and O. Then dQ = dS K over root d and "
                "dK = dS transpose Q over root d.")
    d.group(14, 14, 732, 120, "FORWARD (save O and one number per row)")
    d.box("qk", 30, 52, 120, 56, "Q, K, V", ["n × d each"])
    d.box("s", 196, 52, 150, 56, "S = QKᵀ/√d", ["n × n scores"], cls="dg-hl")
    d.box("p", 392, 52, 150, 56, "P = softmax(S)", ["n × n weights"], cls="dg-hl")
    d.box("o", 588, 52, 140, 56, "O = PV", ["n × d output"], cls="dg-hl")
    d.arrow("qk", "s")
    d.arrow("s", "p")
    d.arrow("p", "o")
    d.group(14, 150, 732, 214, "BACKWARD (recompute S and P in blocks)")
    d.box("do", 588, 186, 140, 56, "dO", ["upstream, n × d"])
    d.box("dv", 588, 292, 140, 56, "dV = Pᵀ dO", ["n × d"], cls="dg-hl-2")
    d.box("dp", 380, 186, 160, 56, "dP = dO Vᵀ", ["n × n"], cls="dg-hl-2")
    d.box("ds", 150, 186, 190, 56, "dS = P ⊙ (dP − D)", ["softmax rule"], cls="dg-hl-2")
    d.box("dq", 30, 292, 170, 56, "dQ = dS K / √d", ["n × d"], cls="dg-hl-2")
    d.box("dk", 240, 292, 170, 56, "dK = dSᵀ Q / √d", ["n × d"], cls="dg-hl-2")
    d.arrow("do", "dv", fa="b", fb="t")
    d.arrow("do", "dp", fa="l", fb="r")
    d.arrow("dp", "ds", fa="l", fb="r")
    d.arrow("ds", "dq", fa="b", fb="t", offa=-60, offb=0, pts=[(185, 242), (185, 267), (115, 267), (115, 292)])
    d.arrow("ds", "dk", fa="b", fb="t", offa=60, offb=0, pts=[(305, 242), (305, 267), (325, 267), (325, 292)])
    d.note(500, 280, "D = rowsum(dO ⊙ O)")
    d.note(500, 298, "no n × n matrix stored")
    d.note(380, 388, "Backward runs five n × n matrix products (S, dP, dV, dQ, dK) against two in the forward pass: about 2.5 times the FLOPs.")
    return d, MC, "Two matrix-product rules and one softmax rule give every attention gradient. FlashAttention computes them block by block."


def bp_network():
    d = Diagram("m-bp-network", 760, 250, "Forward and backward pass through the two-layer network",
                "Four boxes left to right. z1 = W1 x + b1 equals (1, 1, -0.5), and its gradient is (-0.41, 1.64, 0). h = ReLU(z1) equals "
                "(1, 1, 0), and the gradient arriving at it is (-0.41, 1.64, -2.45). z2 = W2 h + b2 equals (0, 1.5), with gradient p minus "
                "y = (-0.82, 0.82). The loss box has p = (0.18, 0.82) and L = 1.7014. Values flow right in the forward pass; gradients "
                "flow left in the backward pass.")
    d.box("z1", 12, 40, 172, 104, "z₁ = W₁x + b₁", ["= (1, 1, −0.5)", "∂L/∂z₁ =", "(−0.41, 1.64, 0)"], cls="dg-hl")
    d.box("h", 210, 40, 184, 104, "h = ReLU(z₁)", ["= (1, 1, 0)", "∂L/∂h =", "(−0.41, 1.64, −2.45)"], cls="dg-hl")
    d.box("z2", 420, 40, 166, 104, "z₂ = W₂h + b₂", ["= (0, 1.5)", "∂L/∂z₂ = p − y", "= (−0.82, 0.82)"], cls="dg-hl")
    d.box("L", 612, 40, 136, 104, "L = −ln p₁", ["p = (0.18, 0.82)", "L = 1.7014", "∂L/∂L = 1"], cls="dg-hl-2")
    d.arrow("z1", "h")
    d.arrow("h", "z2")
    d.arrow("z2", "L")
    d.note(380, 24, "input x = (1, 2), correct class 1", cls="dg-n")
    d.note(380, 176, "Forward (left to right): compute each value and save x, the ReLU mask and h.")
    d.note(380, 200, "Backward (right to left): ∂L/∂W₂ = (p − y) hᵀ, ∂L/∂h = W₂ᵀ(p − y), mask, ∂L/∂W₁ = (∂L/∂z₁) xᵀ.")
    d.note(380, 224, "The ReLU blocks unit 3: its −2.45 never reaches z₁, and row 3 of ∂L/∂W₁ is zero.")
    return d, BP, "Each box shows its forward value (top) and the gradient the backward pass computes for it (bottom)."


def bp_gates():
    d = Diagram("m-bp-gates", 760, 400, "How four basic operations route the upstream gradient g",
                "Four panels. Add: z = x + y, and both x and y receive g. Multiply: z = x times y; x receives g times y and y receives "
                "g times x. Max: z = max(x, y) with x = 3 and y = 1; x, the larger, receives g and y receives 0. Copy: x is used by two "
                "operations that send back g1 and g2; x receives g1 + g2.")
    def panel(x0, y0, label, a, b, gate, flip=False):
        d.group(x0, y0, 360, 168, label)
        if not flip:
            d.box(a[0], x0 + 18, y0 + 38, 150, 56, a[1], [a[2]])
            d.box(b[0], x0 + 18, y0 + 102, 150, 56, b[1], [b[2]])
            d.box(gate[0], x0 + 200, y0 + 68, 144, 58, gate[1], [gate[2]], cls="dg-hl")
            d.arrow(a[0], gate[0], offb=-12)
            d.arrow(b[0], gate[0], offb=12)
        else:
            d.box(gate[0], x0 + 18, y0 + 68, 150, 58, gate[1], [gate[2]], cls="dg-hl")
            d.box(a[0], x0 + 200, y0 + 38, 144, 56, a[1], [a[2]])
            d.box(b[0], x0 + 200, y0 + 102, 144, 56, b[1], [b[2]])
            d.arrow(gate[0], a[0], offa=-12)
            d.arrow(gate[0], b[0], offa=12)
    panel(14, 14, "ADD DISTRIBUTES", ("ax", "x", "gets g"), ("ay", "y", "gets g"), ("ag", "z = x + y", "receives g"))
    panel(386, 14, "MULTIPLY SWAPS", ("mx", "x", "gets g · y"), ("my", "y", "gets g · x"), ("mg", "z = x · y", "receives g"))
    panel(14, 198, "MAX ROUTES", ("xx", "x = 3", "gets g"), ("xy", "y = 1", "gets 0"), ("xg", "z = max(x, y)", "receives g"))
    panel(386, 198, "COPY SUMS", ("c1", "f(x)", "sends back g₁"), ("c2", "k(x)", "sends back g₂"), ("cx", "x", "gets g₁ + g₂"), flip=True)
    d.note(380, 390, "Arrows show the forward pass. In the backward pass the gradients travel the other way and follow these rules.")
    return d, BP, "Add copies the gradient, multiply swaps in the other input, max picks the winner, and a value used twice adds its gradients."


def bp_memory():
    f = Figure("m-bp-memory", 740, 360, "Activation memory during one training step, with and without checkpointing",
               "Memory over time for a 16-layer network. Without checkpointing, memory rises from 0 to 16 layers' worth during the "
               "forward pass and falls back to 0 during the backward pass, which takes twice as long. With a checkpoint every 4 layers, "
               "the forward pass keeps only 4 checkpoints. The backward pass rebuilds one 4-layer segment at a time, so memory goes up "
               "and down in four teeth and never passes 8, but the step takes longer because of the extra forward work.")
    a = f.axes((70, 30, 620, 240), (0, 64), (0, 17))
    for v in (4, 8, 12, 16):
        f.line(a.px(0, v), a.px(64, v), "dg-grid", guard=False, z=0)
        X, Y = a.px(0, v)
        f.text(X - 8, Y + 4, str(v), "dg-tick", anchor="end", check=False, tick=True)
    f.line(a.px(0, 0), a.px(64, 0), "dg-axis", guard=False, z=0)
    f.line(a.px(0, 0), a.px(0, 17), "dg-axis", guard=False, z=0)
    plain = [(0, 0), (16, 16), (48, 0)]
    f.polyline([a.px(*p) for p in plain], "dg-plot")
    ck = [(0, 0), (16, 4)]
    m, t = 4, 16
    for s in range(4):
        ck += [(t + 4, m + 4), (t + 12, m)]
        t += 12
        m -= 1
        ck.append((t, m))
    f.polyline([a.px(*p) for p in ck], "dg-plot-2")
    f.line(a.px(16, 0), a.px(16, 17), "dg-grid", guard=False, z=0)
    a.label((8, 15.5), "forward", "dg-s")
    a.label((40, 15.5), "backward", "dg-s")
    a.label((17.5, 16.2), "no checkpoints: peak 16", "dg-c1", "start")
    a.label((47, 9.6), "checkpoint every 4 layers:", "dg-c2", "start")
    a.label((47, 8.4), "peak 8, more compute", "dg-c2", "start")
    f.text(380, 300, "time in one training step (forward 1 unit per layer, backward 2)", "dg-n")
    f.text(30, 18, "activation memory (layers' worth)", "dg-n", "start")
    f.text(370, 336, "Memory peaks when the backward pass starts. Checkpointing lowers the peak by recomputing segments.", "dg-s")
    return f, BP, "Saved activations pile up during the forward pass and are freed in reverse. Checkpointing halves the peak here at the cost of recomputing."


def bp_bw_split():
    d = Diagram("m-bp-bw-split", 760, 260, "A linear layer's backward pass splits into B and W",
                "The upstream gradient G feeds two separate products. B computes the input gradient G W, which the layer below (or the "
                "previous pipeline stage) needs right away, so it is sent immediately. W computes the weight gradient G transpose X, which "
                "only the optimizer needs at the end of the step, so it can run later, inside an idle bubble.")
    d.box("g", 16, 92, 150, 60, "G = ∂L/∂Y", ["upstream gradient"])
    d.box("b", 250, 28, 240, 68, "B: ∂L/∂X = G W", ["input gradient", "needed now"], cls="dg-hl")
    d.box("w", 250, 150, 240, 68, "W: ∂L/∂W = Gᵀ X", ["weight gradient", "needed only by the optimizer"], cls="dg-hl-2")
    d.box("send", 570, 34, 176, 56, "send upstream", ["previous stage starts"])
    d.box("later", 570, 156, 176, 56, "run later", ["fills a pipeline bubble"])
    d.arrow("g", "b", fa="r", fb="l")
    d.arrow("g", "w", fa="r", fb="l")
    d.arrow("b", "send")
    d.arrow("w", "later", dash=True)
    d.note(380, 246, "Zero Bubble pipelines (ICLR 2024) and DeepSeek-V3's DualPipe (2024) schedule B and W separately.")
    return d, BP, "Only B is on the critical path. Deferring W lets pipeline schedules fill idle time with useful work."


# ───────────────────────── Part 2 (calculus): automatic differentiation, integrals and expectations ─────────────────────────

AD = CA + "math-automatic-differentiation.html"
IN = CA + "math-integrals-expectations.html"

_AD_CENTERS = {"x1": 76, "x2": 236, "v1": 46, "v2": 152, "v3": 258, "v4": 96, "v5": 226}
_AD_X = {"x1": (20, 130), "x2": (20, 130), "v1": (215, 160), "v2": (215, 160), "v3": (215, 160), "v4": (450, 160), "v5": (450, 160)}
_AD_TITLES = {"x1": "input x₁", "x2": "input x₂", "v1": "v₁ = ln x₁", "v2": "v₂ = x₁ · x₂", "v3": "v₃ = sin x₂",
              "v4": "v₄ = v₁ + v₂", "v5": "v₅ = v₄ − v₃"}
_AD_EDGES = [("x1", "v1", "r", "l", -10, 0), ("x1", "v2", "r", "l", 10, -14), ("x2", "v2", "r", "l", -10, 14),
             ("x2", "v3", "r", "l", 10, 0), ("v1", "v4", "r", "l", 0, -14), ("v2", "v4", "r", "l", 0, 14),
             ("v3", "v5", "r", "l", 0, 0), ("v4", "v5", "b", "t", 0, 0)]


def _ad_graph(name, title, desc, subs, h, reverse=False, hl_cls="dg-box", note=None):
    d = Diagram(name, 760, 330, title, desc)
    for k, sub in subs.items():
        x, w = _AD_X[k]
        d.box(k, x, _AD_CENTERS[k] - h / 2, w, h, _AD_TITLES[k], sub, cls=hl_cls if k not in ("v5",) else "dg-hl-2")
    for a, b, fa, fb, oa, ob in _AD_EDGES:
        if reverse:
            d.arrow(b, a, fa=fb, fb=fa, offa=ob, offb=oa, hl=True)
        else:
            d.arrow(a, b, fa=fa, fb=fb, offa=oa, offb=ob)
    for x, y, s, anc in (note or []):
        d.note(x, y, s, anchor=anc)
    return d


def ad_trace():
    subs = {"x1": ["= 2"], "x2": ["= 5"], "v1": ["= 0.6931"], "v2": ["= 10"], "v3": ["= −0.9589"], "v4": ["= 10.6931"],
            "v5": ["= 11.6521 = f"]}
    d = _ad_graph("m-ad-trace", "The example function as a graph of primitive operations",
                  "Inputs x1 = 2 and x2 = 5 on the left. v1 = ln x1 = 0.6931, v2 = x1 times x2 = 10 and v3 = sin x2 = -0.9589 in the middle. "
                  "v4 = v1 + v2 = 10.6931. v5 = v4 - v3 = 11.6521, which is the output f. Arrows show which values each operation reads.",
                  subs, 60, note=[(380, 316, "Every value depends only on earlier ones, so the trace has no loops.", "middle")])
    return d, AD, "The trace of f(x₁, x₂) = ln x₁ + x₁x₂ − sin x₂ at (2, 5). The two inputs are v₋₁ and v₀ in the tables above."


def ad_forward():
    subs = {"x1": ["= 2", "tangent 1"], "x2": ["= 5", "tangent 0"], "v1": ["= 0.6931", "tangent 0.5"], "v2": ["= 10", "tangent 5"],
            "v3": ["= −0.9589", "tangent 0"], "v4": ["= 10.6931", "tangent 5.5"], "v5": ["= 11.6521", "tangent 5.5"]}
    d = _ad_graph("m-ad-forward", "Forward mode: a tangent travels with every value",
                  "The same graph with a tangent next to every value, seeded with x1 tangent 1 and x2 tangent 0. Tangents: v1 0.5, v2 5, "
                  "v3 0, v4 5.5 and v5 5.5. The output tangent 5.5 is the derivative of f with respect to x1. Information flows left to right.",
                  subs, 72, note=[(380, 316, "Left to right. One pass answers one question: how does f change if x₁ moves? (5.5)", "middle")])
    return d, AD, "Forward mode with the seed (1, 0). A second pass with the seed (0, 1) would give the other partial derivative, 1.7163."


def ad_reverse():
    subs = {"x1": ["= 2", "adjoint 5.5"], "x2": ["= 5", "adjoint 1.7163"], "v1": ["= 0.6931", "adjoint 1"], "v2": ["= 10", "adjoint 1"],
            "v3": ["= −0.9589", "adjoint −1"], "v4": ["= 10.6931", "adjoint 1"], "v5": ["= 11.6521", "adjoint 1"]}
    d = _ad_graph("m-ad-reverse", "Reverse mode: an adjoint travels back from the output",
                  "The same graph with an adjoint next to every value, starting with 1 at the output v5. Adjoints: v4 1, v3 -1, v2 1, v1 1, "
                  "x2 1.7163 and x1 5.5. Arrows point from the output back to the inputs. One backward pass gives both partial derivatives.",
                  subs, 72, reverse=True, note=[(380, 316, "Right to left. One pass gives both partial derivatives: 5.5 and 1.7163.", "middle")])
    return d, AD, "Reverse mode starts with 1 at the output and walks the trace backwards. Inputs read twice (x₁ and x₂) add two contributions."


def ad_modes():
    f = Figure("m-ad-modes", 760, 330, "Forward mode fills in a Jacobian one column at a time, reverse mode one row at a time",
               "Two grids of a Jacobian with 3 rows (outputs) and 5 columns (inputs). In the left grid one column is highlighted: a forward-mode "
               "pass gives one column. In the right grid one row is highlighted: a reverse-mode pass gives one row. The full Jacobian takes "
               "5 forward passes or 3 reverse passes.")
    for gx, hi, cls, title in ((40, "col", "dg-fill-1", "Forward mode (JVP): one pass = one column"),
                               (410, "row", "dg-fill-2", "Reverse mode (VJP): one pass = one row")):
        f.text(gx + 150, 36, title, "dg-t")
        for r in range(3):
            for c in range(5):
                on = (hi == "col" and c == 1) or (hi == "row" and r == 1)
                f.rect(gx + c * 60, 60 + r * 46, 56, 42, cls if on else "dg-fill-0", rx=3)
        f.text(gx + 150, 224, "5 inputs (columns)", "dg-s")
    f.text(380, 262, "A function with n inputs and m outputs has an m × n Jacobian J.", "dg-n")
    f.text(380, 286, "Full J: forward mode needs n = 5 passes, reverse mode needs m = 3 passes.", "dg-s")
    f.text(380, 310, "A loss has m = 1 output, so reverse mode gets the whole gradient in one pass.", "dg-s")
    return f, AD, "Pick the mode with fewer passes. Training has one output (the loss) and billions of inputs, so it uses reverse mode."


def ad_fanout():
    d = Diagram("m-ad-fanout", 760, 330, "A value that is read twice collects two adjoint contributions",
                "The input x = 2 is read by a sine, giving v2 = 0.9093, and by a product, giving v3 = 1.8186. The product box has adjoint 1 "
                "and sends x the contribution 0.9093 and sends the sine the adjoint 2. The sine sends x the contribution minus 0.8323. "
                "The two contributions add to the adjoint of x: 0.0770.")
    d.box("x", 14, 130, 240, 72, "v₁ = x = 2", ["adjoint = 0.9093 + (−0.8323)", "= 0.0770"], cls="dg-hl-2")
    d.box("s", 310, 30, 160, 72, "v₂ = sin v₁", ["= 0.9093", "adjoint 2"])
    d.box("m", 310, 230, 160, 72, "v₃ = v₁ · v₂", ["= 1.8186", "adjoint 1"])
    d.arrow("x", "s", fa="r", fb="l")
    d.arrow("x", "m", fa="r", fb="l")
    d.arrow("s", "m", fa="b", fb="t")
    d.note(500, 70, "Backward, adjoint of x:", anchor="start", cls="dg-n")
    d.note(500, 112, "from the product: 1 · v₂ = 0.9093", anchor="start")
    d.note(500, 134, "from the sine: 2 · cos 2 = −0.8323", anchor="start")
    d.note(500, 170, "x is read twice, so the", anchor="start")
    d.note(500, 190, "contributions add (+=):", anchor="start")
    d.note(500, 214, "0.9093 − 0.8323 = 0.0770", anchor="start", cls="dg-n")
    return d, AD, "This is the copy rule from the backprop page: when a value fans out in the forward pass, its gradients add in the backward pass."


def ad_hvp():
    d = Diagram("m-ad-hvp", 760, 200, "A Hessian-vector product is forward mode run on top of reverse mode",
                "Three boxes left to right: the function f of theta, its gradient, and the Hessian-vector product H v. The first arrow is "
                "labelled reverse mode, one backward pass. The second arrow is labelled forward mode seeded with v, one Jacobian-vector product "
                "through the gradient program. The Hessian itself is never built.")
    d.box("f", 20, 50, 130, 64, "f(θ)", ["a scalar loss"])
    d.box("g", 320, 50, 140, 64, "∇f(θ)", ["the gradient"], cls="dg-hl")
    d.box("h", 640, 50, 100, 64, "H v", ["a vector"], cls="dg-hl-2")
    d.arrow("f", "g", label="reverse mode")
    d.arrow("g", "h", label="forward mode, seed v")
    d.note(380, 156, "Cost: about 2 to 3 gradients. Memory: about one gradient. The n × n matrix H is never built.")
    d.note(380, 180, "Forward-over-reverse is what torch.func.hessian and jax.hessian use.")
    return d, AD, "Differentiate the gradient program along one direction v and you get H v without ever forming H."


def int_riemann():
    f = Figure("m-int-riemann", 760, 340, "Left and right Riemann sums of x squared with four strips",
               "Two panels of the curve y = x squared on 0 to 1. Left panel: four rectangles whose heights are measured at the left end of each "
               "strip, all below the curve, with total area 0.21875. Right panel: four rectangles measured at the right end, all above the "
               "curve, with total area 0.46875. The true area is 1/3.")
    n = 4
    for ox, kind, cls, label in ((40, "left", "dg-fill-1", "Left sum = 0.21875 (too small)"), (410, "right", "dg-fill-2", "Right sum = 0.46875 (too big)")):
        a = f.axes((ox, 30, 300, 230), (-0.1, 1.15), (-0.12, 1.25))
        a.grid(1, ticks=True)
        for i in range(n):
            x0, x1 = i / n, (i + 1) / n
            h = (x0 if kind == "left" else x1) ** 2
            if h > 0:
                a.polygon([(x0, 0), (x1, 0), (x1, h), (x0, h)], cls)
        a.curve(lambda x: x * x, 0, 1.08, "dg-plot")
        f.text(ox + 150, 292, label, "dg-n")
    f.text(380, 322, "True area = 1/3 = 0.3333. More strips close the gap: the error shrinks like 1/n.", "dg-s")
    return f, IN, "Because x squared is increasing, the left rectangles fit under the curve and the right rectangles stick out over it."


def int_ftc():
    f = Figure("m-int-ftc", 760, 340, "The area function grows at a rate equal to the height of the curve",
               "Left: a curve f and the area under it from 0 to x = 2, shaded, with a thin strip of width h at x = 2 whose area is about f of x "
               "times h. Right: the area function A of x, which rises faster where f is taller; at x = 2 its slope equals f of 2, about 1.2.")
    fn = lambda t: 1 + 0.6 * math.sin(1.4 * t)
    A = lambda t: t + (0.6 / 1.4) * (1 - math.cos(1.4 * t))
    a = f.axes((40, 24, 320, 230), (0, 3.2), (0, 2.1))
    a.grid(1)
    pts = [(0, 0)] + [(2 * i / 40, fn(2 * i / 40)) for i in range(41)] + [(2, 0)]
    a.polygon(pts, "dg-fill-1")
    a.polygon([(2, 0), (2.25, 0), (2.25, fn(2.25)), (2, fn(2))], "dg-fill-2")
    a.curve(fn, 0, 3.1, "dg-plot")
    a.label((0.55, 0.3), "area A(x)", "dg-c1", "middle")
    a.label((2.5, 1.65), "strip: f(x)·h", "dg-c2", "middle")
    b = f.axes((410, 24, 320, 230), (0, 3.2), (0, 4.4))
    b.grid(1)
    b.curve(A, 0, 3.1, "dg-plot-2")
    s = fn(2)
    b.seg((1.5, A(2) - 0.5 * s), (2.5, A(2) + 0.5 * s), "dg-v0", dash=False)
    b.dot((2, A(2)), "dg-dot")
    b.label((0.95, 3.7), "A(x) = area up to x", "dg-c2", "start")
    b.label((2.1, 1.0), "slope at x = 2", "dg-s", "start")
    b.label((2.1, 0.55), "is f(2) = 1.2", "dg-s", "start")
    f.text(200, 286, "Left: the curve f and the area under it", "dg-s")
    f.text(570, 286, "Right: A(x) climbs fastest where f is tall", "dg-s")
    f.text(380, 320, "A thin strip has area about f(x)·h, so A grows by f(x) per unit of x. That is A′(x) = f(x).", "dg-n")
    return f, IN, "Differentiating the area gives back the height of the curve: the Fundamental Theorem of Calculus, Part 1."


def int_gauss():
    f = Figure("m-int-gauss", 760, 330, "The normal density and the area within one, two and three standard deviations",
               "The standard normal bell curve from -4 to 4. The area within 1 standard deviation of the mean is 0.6827, within 2 is 0.9545 "
               "and within 3 is 0.9973. The total area under the whole curve is exactly 1.")
    phi = lambda x: math.exp(-x * x / 2) / math.sqrt(2 * math.pi)
    a = f.axes((60, 20, 640, 240), (-4, 4), (-0.06, 0.46))
    a.grid(1)
    for k, cls in ((3, "dg-fill-3"), (2, "dg-fill-2"), (1, "dg-fill-1")):
        xs = [-k + 2 * k * i / 60 for i in range(61)]
        a.polygon([(-k, 0)] + [(x, phi(x)) for x in xs] + [(k, 0)], cls)
    a.curve(phi, -4, 4, "dg-plot", n=200)
    a.label((0.15, 0.14), "68.27%", "dg-c1", "start")
    a.label((-1.5, 0.025), "27.18%", "dg-c2", "middle")
    a.label((1.5, 0.025), "27.18%", "dg-c2", "middle")
    f.text(380, 292, "within 1σ: 0.6827     within 2σ: 0.9545     within 3σ: 0.9973", "dg-n")
    f.text(380, 316, "Total area = 1. The constant 1/√(2π) is what makes it so (the Gaussian integral).", "dg-s")
    return f, IN, "A probability is an area. The shaded bands add up as the range widens: 68%, 95% and 99.7% of the mass."


def int_mc():
    import random
    rnd = random.Random(7)
    pts = [(rnd.random(), rnd.random()) for _ in range(60)]
    below = sum(1 for x, y in pts if y < x * x)
    f = Figure("m-int-mc", 760, 340, "Monte Carlo: random points estimate an area, and the error shrinks like one over root N",
               f"Left: 60 random points in the unit square and the curve y = x squared. {below} points fall under the curve, so the area estimate is "
               f"{below}/60 = {below / 60:.3f}; the true area is 1/3. Right: a straight line on a log-log plot showing the standard error 0.298 / sqrt(N) "
               "falling from 0.03 at 100 samples to 0.003 at 10,000 and 0.0003 at a million.")
    a = f.axes((40, 24, 260, 260), (0, 1.0), (0, 1.0))
    a.grid(1, ticks=False)
    a.curve(lambda x: x * x, 0, 1, "dg-plot", guard=False)
    for x, y in pts:
        a.dot((x, y), "dg-dot-2" if y < x * x else "dg-dot-open", 3.5)
    b = f.axes((400, 24, 320, 260), (1.5, 6.5), (-3.8, -1.0))
    b.grid(1, ticks=False)
    b.seg((2, math.log10(0.298 / 10)), (6, math.log10(0.298 / 1000)), "dg-plot-2", dash=False, guard=False)
    for N, lab, dy in ((100, "N = 100: error 0.03", -14), (10000, "N = 10,000: error 0.003", -14), (1000000, "N = 10⁶: error 0.0003", -14)):
        pt = (math.log10(N), math.log10(0.298 / math.sqrt(N)))
        b.dot(pt, "dg-dot", 4.5)
        b.label(pt, lab, "dg-n", "start" if N < 1000000 else "end", dx=10 if N < 1000000 else -10, dy=-12 if N < 1000000 else -12)
    f.text(170, 306, f"{below} of 60 points are under the curve,", "dg-n")
    f.text(170, 324, f"so the area estimate is {below}/60 = {below / 60:.3f}", "dg-n")
    f.text(560, 306, "error ≈ σ/√N: 100× the samples", "dg-s")
    f.text(560, 324, "for 10× less error. Open dots: above.", "dg-s")
    return f, IN, "Monte Carlo trades certainty for generality: the error does not depend on the dimension, only on the number of samples."


def int_grad_est():
    d = Diagram("m-int-grad-est", 760, 330, "Two ways to take the gradient of an expectation",
                "Top lane, the score-function estimator: parameters theta define a distribution, a sample x is drawn, and f of x is evaluated. "
                "The gradient does not flow through the sample; it is the average of f(x) times the gradient of log p theta of x. Bottom lane, the "
                "reparameterization estimator: noise epsilon with no parameters is turned into x = mu + sigma epsilon, then f of x is evaluated. "
                "The gradient flows back through x to theta.")
    d.group(14, 14, 732, 148, "SCORE FUNCTION: no gradient through the sample")
    d.box("t1", 30, 52, 110, 64, "θ", ["parameters"])
    d.box("s1", 230, 52, 170, 64, "sample x ∼ p_θ", ["random draw"])
    d.box("f1", 490, 52, 130, 64, "f(x)", ["any value"], cls="dg-hl")
    d.arrow("t1", "s1", label="defines p")
    d.arrow("s1", "f1")
    d.note(380, 146, "∇θ E[f] = E[ f(x) · ∇θ log p_θ(x) ]   works for discrete x and black-box f", anchor="middle")
    d.group(14, 176, 732, 148, "REPARAMETERIZATION: gradient through the sample")
    d.box("e2", 30, 214, 150, 64, "ε ∼ N(0, 1)", ["noise, no θ"])
    d.box("x2", 260, 214, 180, 64, "x = μ + σ ε", ["θ = (μ, σ)"], cls="dg-hl-2")
    d.box("f2", 520, 214, 130, 64, "f(x)", ["differentiable"], cls="dg-hl")
    d.arrow("e2", "x2")
    d.arrow("x2", "f2")
    d.note(380, 308, "∇θ E[f] = E[ f′(x) · ∇θ x ]   needs differentiable f, lower variance", anchor="middle")
    return d, IN, "For a normal x with mean mu and f(x) = x squared, both estimates average to 2 at mu = 1, but their variances are 30 and 4."


def int_is():
    f = Figure("m-int-is", 760, 340, "Importance sampling: draw from a proposal that covers the rare region",
               "Two bell curves. The target p is a standard normal centred at 0. The proposal q is a normal centred at 3, so half of its mass "
               "lies beyond x = 3, where p has only 0.00135 of its mass. A dashed vertical line marks x = 3. Samples from q are reweighted by "
               "p over q to estimate the tail probability of p.")
    p = lambda x: math.exp(-x * x / 2) / math.sqrt(2 * math.pi)
    q = lambda x: p(x - 3)
    a = f.axes((50, 20, 660, 240), (-3.5, 7), (-0.05, 0.46))
    a.grid(1)
    a.polygon([(3, 0)] + [(3 + 4 * i / 40, q(3 + 4 * i / 40)) for i in range(41)] + [(7, 0)], "dg-fill-2")
    a.curve(p, -3.5, 7, "dg-plot", n=240)
    a.curve(q, -3.5, 7, "dg-plot-2", n=240)
    a.seg((3, -0.05), (3, 0.46), "dg-v0", dash=True, guard=False)
    a.label((-1.2, 0.35), "p: target N(0, 1)", "dg-c1", "end", dx=-4)
    a.label((4.3, 0.37), "q: proposal N(3, 1)", "dg-c2", "start", dx=8)
    a.label((5.2, 0.23), "area of p beyond 3:", "dg-s", "start")
    a.label((5.2, 0.2), "only 0.00135", "dg-s", "start")
    f.text(380, 292, "Plain sampling from p: about 13 hits in 10,000. Sampling from q: about half land beyond 3.", "dg-n")
    f.text(380, 316, "Each hit is weighted by p(x)/q(x) = e^(−3x + 4.5): the estimate is unbiased with about 218× less variance.", "dg-s")
    return f, IN, "Shaded: the part of q beyond x = 3. The weights p/q correct for sampling from the wrong distribution."


def int_euler():
    f = Figure("m-int-euler", 760, 340, "Euler's method is a Riemann sum along the path",
               "The exact solution of dz/dt = -z, z(0) = 1 is the curve e to the minus t, reaching 0.3679 at t = 1. Euler's method with 4 steps "
               "is a staircase of straight segments ending at 0.3164. With 1 step it goes straight to 0, which is wrong. More steps get closer.")
    a = f.axes((50, 24, 420, 260), (0, 1.0), (0, 1.1))
    a.grid(1)
    a.curve(lambda t: math.exp(-t), 0, 1, "dg-plot", n=100)
    zs = [1.0]
    for _ in range(4):
        zs.append(zs[-1] * 0.75)
    a.f.polyline([a.px(i / 4, z) for i, z in enumerate(zs)], "dg-plot-2")
    for i, z in enumerate(zs):
        a.dot((i / 4, z), "dg-dot-2", 4)
    a.seg((0, 1), (1, 0), "dg-v0", dash=True)
    X = 500
    f.text(X, 56, "exact: e⁻¹ = 0.3679", "dg-c1", "start")
    f.text(X, 92, "Euler, N = 4: 0.3164", "dg-c2", "start")
    f.text(X, 128, "dashed, N = 1: 0", "dg-n", "start")
    f.text(X, 170, "N = 2: 0.25", "dg-s", "start")
    f.text(X, 190, "N = 10: 0.3487", "dg-s", "start")
    f.text(X, 210, "N = 100: 0.3660", "dg-s", "start")
    f.text(380, 322, "Each step is one rectangle of width Δt and costs one network evaluation. Error shrinks like 1/N.", "dg-s")
    return f, IN, "Sampling a flow model with N steps is a left Riemann sum of the velocity with N rectangles."




# ───────────────────────── Probability: part 3 ─────────────────────────

PR = "Math-for-ML/learn/Probability/"
PB = PR + "math-probability-basics.html"
PDI = PR + "math-distributions.html"
PE = PR + "math-expectation-covariance.html"


def _bars(a, items, width, cls="dg-fill-1"):
    """Vertical bars on axes a: items = [(x, height)]."""
    for x, h in items:
        if h > 0:
            a.polygon([(x - width / 2, 0), (x + width / 2, 0), (x + width / 2, h), (x - width / 2, h)], cls)


def prob_events():
    f = Figure("m-prob-events", 760, 330, "A sample space with two events, their union, intersection and complements",
               "A rectangle is the sample space of one die, with outcomes 1 to 6. Event E, even, holds 2, 4 and 6. "
               "Event B, bigger than 4, holds 5 and 6. They overlap at 6, which is the intersection. The union is 2, 4, 5, 6.")
    f.rect(40, 40, 420, 230, "dg-box", rx=10)
    f.text(60, 64, "Ω = {1, 2, 3, 4, 5, 6}", "dg-n", "start")
    f.ellipse(215, 165, 120, 80, "dg-fill-1")
    f.ellipse(320, 165, 100, 80, "dg-fill-2")
    f.text(150, 112, "E: even", "dg-c1")
    f.text(385, 112, "B: > 4", "dg-c2")
    f.text(160, 172, "2", "dg-n")
    f.text(200, 172, "4", "dg-n")
    f.text(272, 172, "6", "dg-n")
    f.text(370, 172, "5", "dg-n")
    f.text(420, 230, "", "dg-s")
    f.text(95, 240, "1", "dg-s")
    f.text(125, 240, "3", "dg-s")
    X = 500
    f.text(X, 80, "E = {2, 4, 6}", "dg-c1", "start")
    f.text(X, 112, "B = {5, 6}", "dg-c2", "start")
    f.text(X, 150, "E ∩ B = {6}", "dg-n", "start")
    f.text(X, 180, "E ∪ B = {2, 4, 5, 6}", "dg-n", "start")
    f.text(X, 210, "Eᶜ = {1, 3, 5}", "dg-n", "start")
    f.text(X, 246, "1 and 3 are in neither", "dg-s", "start")
    f.text(380, 306, "Each outcome has probability 1/6, so P(E ∪ B) = 4/6 = P(E) + P(B) − P(E ∩ B) = 3/6 + 2/6 − 1/6.", "dg-s")
    return f, PB, "Events are sets of outcomes, so union, intersection and complement mean \"or\", \"and\" and \"not\"."


def prob_tree():
    d = Diagram("m-prob-tree", 760, 400, "A probability tree for the disease test",
                "Start: 1 percent of people are sick and 99 percent are healthy. Of the sick, 99 percent test positive "
                "and 1 percent negative. Of the healthy, 5 percent test positive and 95 percent negative. Multiplying along "
                "each path gives 0.0099 true positives and 0.0495 false positives. Of all 0.0594 positives, 0.0099 are sick, "
                "which is 1/6.")
    d.box("start", 20, 165, 100, 60, "10,000", ["people"])
    d.box("sick", 220, 50, 150, 64, "sick: 100", ["P(D) = 0.01"], cls="dg-hl")
    d.box("healthy", 220, 280, 150, 64, "healthy: 9,900", ["P(Dᶜ) = 0.99"])
    d.box("tp", 490, 20, 240, 56, "positive: 99", ["0.99 × 0.01 = 0.0099"], cls="dg-hl")
    d.box("fn", 490, 100, 240, 56, "negative: 1", ["0.01 × 0.01 = 0.0001"])
    d.box("fp", 490, 240, 240, 56, "positive: 495", ["0.05 × 0.99 = 0.0495"], cls="dg-hl-2")
    d.box("tn", 490, 324, 240, 56, "negative: 9,405", ["0.95 × 0.99 = 0.9405"])
    d.arrow("start", "sick", fa="r", fb="l")
    d.arrow("start", "healthy", fa="r", fb="l")
    d.arrow("sick", "tp", fa="r", fb="l")
    d.arrow("sick", "fn", fa="r", fb="l")
    d.arrow("healthy", "fp", fa="r", fb="l")
    d.arrow("healthy", "tn", fa="r", fb="l")
    return d, PB, "Follow each path and multiply. The two positive leaves give 99 true and 495 false positives, so a positive test means a 99/594 = 1/6 chance of being sick."


def prob_joint():
    d = Diagram("m-prob-joint", 760, 330, "A joint distribution table with its marginals",
                "Rows are the plan, free or paid. Columns are upgrade, no or yes. The four cells are 0.50, 0.10, 0.25 and 0.15. "
                "Row totals 0.60 and 0.40 are the marginal of the plan. Column totals 0.75 and 0.25 are the marginal of upgrade. "
                "The grand total is 1.")
    X0, Y0, CW, CH = 210, 70, 170, 62
    heads = ["Y = 0: no upgrade", "Y = 1: upgrade", "row total: p(x)"]
    for j, htxt in enumerate(heads):
        d.note(X0 + CW * j + CW / 2, Y0 - 14, htxt, cls="dg-n")
    rows = [("X = 0: free", ["0.50", "0.10", "0.60"]),
            ("X = 1: paid", ["0.25", "0.15", "0.40"]),
            ("column total: p(y)", ["0.75", "0.25", "1.00"])]
    for i, (lab, vals) in enumerate(rows):
        y = Y0 + i * (CH + 6)
        d.note(X0 - 16, y + CH / 2 + 5, lab, anchor="end", cls="dg-n")
        cells = []
        for j, v in enumerate(vals):
            cls = "dg-hl-2" if (i == 2 or j == 2) else ("dg-hl" if (i == 1 and j == 1) else "dg-box")
            cells.append((f"c{i}{j}", CW, v, (), cls))
        d.strip(f"row{i}", X0, y, cells, CH)
    d.note(380, 300, "Highlighted cell 0.15: P(X = 1, Y = 1). P(Y = 1 | X = 1) = 0.15 / 0.40 = 0.375.", anchor="middle")
    return d, PB, "Marginals are the totals in the margins. A conditional probability divides a cell by its row (or column) total."


def dist_pmf_cdf():
    f = Figure("m-dist-pmf-cdf", 760, 340, "The PMF and CDF of a fair die",
               "Left: six bars of height 1/6, one for each face 1 to 6, the PMF. Right: the CDF, a staircase that jumps by 1/6 "
               "at each face, from 1/6 after 1 up to 1 from 6 onward.")
    a = f.axes((50, 30, 300, 230), (0.3, 6.7), (0, 0.24))
    a.grid(1, ticks=False)
    _bars(a, [(k, 1 / 6) for k in range(1, 7)], 0.6)
    for k in range(1, 7):
        X, Y = a.px(k, 0)
        f.text(X, Y + 16, str(k), "dg-tick", check=False, tick=True)
    a.label((3.5, 0.215), "PMF: p(k) = 1/6", "dg-c1")
    b = f.axes((420, 30, 300, 230), (0.3, 6.7), (0, 1.15))
    b.grid(1, ticks=False)
    for k in range(1, 7):
        X, Y = b.px(k, 0)
        f.text(X, Y + 16, str(k), "dg-tick", check=False, tick=True)
        y = k / 6
        x0 = k
        x1 = k + 1 if k < 6 else 6.6
        b.f.line(b.px(x0, y), b.px(x1, y), "dg-plot", guard=False)
        b.dot((k, y), "dg-dot", 3.5)
    b.label((2.2, 1.02), "CDF: F(k) = k/6", "dg-c1", "start")
    f.text(200, 300, "Left: the probability of each face", "dg-s")
    f.text(570, 300, "Right: the running total, P(X ≤ k)", "dg-s")
    f.text(380, 326, "For a continuous variable the bars become a curve and the staircase becomes a smooth CDF.", "dg-s")
    return f, PDI, "The CDF adds up the PMF from the left. Each jump of the staircase is the height of one bar."


def dist_binomial():
    from math import comb
    pm = [comb(10, k) * 0.3 ** k * 0.7 ** (10 - k) for k in range(11)]
    f = Figure("m-dist-binomial", 760, 340, "The binomial distribution for 10 trials with success probability 0.3",
               "Bars for k = 0 to 10. The tallest bar is k = 3 at 0.2668. The mean is n p = 3, marked with a dashed line. "
               "The bars for k = 2 and above add up to 0.8507.")
    a = f.axes((60, 30, 660, 240), (-0.7, 10.7), (0, 0.33))
    a.grid(1, ticks=False)
    _bars(a, list(enumerate(pm)), 0.7)
    for k in range(11):
        X, Y = a.px(k, 0)
        f.text(X, Y + 16, str(k), "dg-tick", check=False, tick=True)
    a.seg((3, 0), (3, 0.31), "dg-v0", dash=True, guard=False)
    a.label((3, 0.315), "mean = 3", "dg-n")
    a.label((7.3, 0.2), "P(X = 3) = 0.2668", "dg-c1", "start")
    f.text(380, 312, "Number of correct answers out of 10, each correct with probability 0.3.", "dg-s")
    f.text(380, 330, "Variance = np(1 − p) = 2.1, so the standard deviation is 1.45.", "dg-s")
    return f, PDI, "The binomial PMF for n = 10 and p = 0.3. It peaks near the mean np = 3 and has a longer tail to the right."


def dist_temperature():
    import math
    z = [2.0, 1.0, 0.1]
    f = Figure("m-dist-temperature", 760, 350, "Temperature reshapes a categorical distribution",
               "Three groups of bars for tokens A, B and C with logits 2, 1 and 0.1. At temperature 0.5 the probabilities are "
               "0.864, 0.117 and 0.019. At temperature 1 they are 0.659, 0.242 and 0.099. At temperature 2 they are 0.502, 0.304 and 0.194.")
    names = ["A", "B", "C"]
    for gi, T in enumerate((0.5, 1.0, 2.0)):
        e = [math.exp(v / T) for v in z]
        p = [v / sum(e) for v in e]
        ox = 40 + gi * 240
        a = f.axes((ox, 40, 210, 220), (-0.6, 2.6), (0, 1.0))
        a.grid(1, ticks=False)
        _bars(a, list(enumerate(p)), 0.6, "dg-fill-1" if T == 1.0 else ("dg-fill-2" if T < 1 else "dg-fill-3"))
        for i in range(3):
            X, Y = a.px(i, 0)
            f.text(X, Y + 16, names[i], "dg-tick", check=False, tick=True)
            X2, Y2 = a.px(i, p[i])
            if i == 0:
                f.text(X2 + 4, Y2 - 6, f"{p[i]:.3f}", "dg-s", "start")
        f.text(ox + 105, 300, f"T = {T:g}" + (" (sharper)" if T < 1 else " (flatter)" if T > 1 else " (original)"), "dg-n")
    f.text(380, 332, "Logits (2, 1, 0.1). Low T concentrates probability on the top token; high T spreads it out.", "dg-s")
    return f, PDI, "Temperature divides the logits before softmax. The three bars always add up to 1."


def dist_poisson():
    from math import exp, factorial
    f = Figure("m-dist-poisson", 760, 340, "Poisson distributions with mean 1, 3 and 10",
               "Bars of the Poisson PMF for lambda = 1, which peaks at 0 and 1 and falls quickly; lambda = 3, which peaks near 2 and 3; "
               "and lambda = 10, a wider bell-like shape centred near 10.")
    for gi, lam in enumerate((1, 3, 10)):
        ox = 40 + gi * 240
        K = 6 if lam == 1 else 9 if lam == 3 else 20
        a = f.axes((ox, 40, 210, 220), (-0.8, K + 0.8), (0, 0.45 if lam == 1 else 0.27))
        a.grid(1, ticks=False)
        pm = [lam ** k * exp(-lam) / factorial(k) for k in range(K + 1)]
        _bars(a, list(enumerate(pm)), 0.75, ["dg-fill-2", "dg-fill-1", "dg-fill-3"][gi])
        step = 2 if lam == 1 else 3 if lam == 3 else 5
        for k in range(0, K + 1, step):
            X, Y = a.px(k, 0)
            f.text(X, Y + 16, str(k), "dg-tick", check=False, tick=True)
        f.text(ox + 105, 300, f"λ = {lam}: mean = variance = {lam}", "dg-n")
    f.text(380, 330, "As λ grows, the Poisson shape becomes more symmetric and looks more like a bell curve.", "dg-s")
    return f, PDI, "Poisson PMFs for three rates. The spread grows with the mean, because the variance equals λ."


def dist_gaussian():
    import math
    pdf = lambda x, m=0, s=1: math.exp(-(x - m) ** 2 / (2 * s * s)) / (s * math.sqrt(2 * math.pi))
    f = Figure("m-dist-gaussian", 760, 350, "The standard normal density with the 68-95-99.7 bands",
               "A bell curve centred at 0 with standard deviation 1. The area between -1 and 1 is shaded and is 0.6827. "
               "Markers show plus or minus 2 sigma with area 0.9545 and plus or minus 3 sigma with area 0.9973.")
    a = f.axes((60, 30, 660, 240), (-4, 4), (0, 0.47))
    a.grid(1)
    a.polygon([(-1, 0)] + [(-1 + 2 * i / 60, pdf(-1 + 2 * i / 60)) for i in range(61)] + [(1, 0)], "dg-fill-1")
    a.curve(lambda x: pdf(x), -4, 4, "dg-plot", n=240)
    a.label((0.45, 0.12), "0.6827", "dg-n", "start")
    for k, txt in ((2, "±2σ: 0.9545"), (3, "±3σ: 0.9973")):
        pass
    a.label((-2.6, 0.40), "N(0, 1)", "dg-c1")
    a.label((2.6, 0.30), "±2σ: 0.9545", "dg-s")
    a.label((2.6, 0.25), "±3σ: 0.9973", "dg-s")
    f.text(380, 312, "Shaded: within one standard deviation of the mean, 68.27% of the probability.", "dg-s")
    f.text(380, 334, "Peak height 1/√(2π) = 0.3989. The z-score (x − μ)/σ turns any normal into this one.", "dg-s")
    return f, PDI, "The bell curve. Areas between −1 and 1, −2 and 2, −3 and 3 give the 68-95-99.7 rule."


def dist_flow():
    import math
    pdf = lambda x, m, s: math.exp(-(x - m) ** 2 / (2 * s * s)) / (s * math.sqrt(2 * math.pi))
    f = Figure("m-dist-flow", 760, 350, "Flow matching: Gaussian noise shrinks along a straight path toward a data point",
               "Densities at four times t = 0, 0.33, 0.67 and 1. At t = 0 the density is a wide standard normal centred at 0. "
               "As t grows the centre moves toward the data point at 3 and the spread shrinks: standard deviation 1, 0.67, 0.33 and almost 0.")
    a = f.axes((60, 30, 660, 240), (-3.5, 5), (0, 3.2))
    a.grid(1)
    x1 = 3.0
    for t, cls in ((0.0, "dg-plot-2"), (1 / 3, "dg-plot-3"), (2 / 3, "dg-plot")):
        s = max(1 - t, 0.05)
        a.curve(lambda x, t=t, s=s: pdf(x, t * x1, s), -3.5, 5, cls, n=240)
    a.seg((3, 0), (3, 3.0), "dg-v0", dash=True, guard=False)
    a.label((3, 3.08), "data x₁ = 3", "dg-n")
    a.label((-2.3, 0.62), "t = 0: N(0, 1)", "dg-c2", "start")
    a.label((1.0, 0.95), "t = 1/3", "dg-c3", "end", dx=-8)
    a.label((2.0, 1.55), "t = 2/3", "dg-c1", "end", dx=-10)
    f.text(380, 312, "Mean moves as t·x₁ and the standard deviation shrinks as 1 − t: the noisy sample stays Gaussian.", "dg-s")
    f.text(380, 334, "At t = 1 only the data point is left. Sampling runs this path backwards in time, from noise to data.", "dg-s")
    return f, PDI, "Straight-path flow matching turns Gaussian noise into data along x_t = (1 − t)x_0 + t·x_1. Each curve is the distribution of x_t for one fixed data point."


def dist_exponential():
    import math
    f = Figure("m-dist-exponential", 760, 340, "Exponential densities and survival curves for two rates",
               "Left: densities lambda e to the minus lambda x for lambda = 0.5 and lambda = 1.5; the higher rate starts higher and falls faster. "
               "Right: the survival probability P(X > t) = e to the minus lambda t for the same two rates.")
    a = f.axes((50, 30, 310, 230), (0, 6), (0, 1.7))
    a.grid(1)
    a.curve(lambda x: 0.5 * math.exp(-0.5 * x), 0, 6, "dg-plot")
    a.curve(lambda x: 1.5 * math.exp(-1.5 * x), 0, 6, "dg-plot-2")
    a.label((2.2, 1.25), "λ = 1.5", "dg-c2", "start")
    a.label((3.4, 0.3), "λ = 0.5", "dg-c1", "start")
    b = f.axes((430, 30, 300, 230), (0, 6), (0, 1.1))
    b.grid(1)
    b.curve(lambda x: math.exp(-0.5 * x), 0, 6, "dg-plot")
    b.curve(lambda x: math.exp(-1.5 * x), 0, 6, "dg-plot-2")
    b.label((2.6, 0.5), "λ = 0.5", "dg-c1", "start")
    b.label((2.2, 0.12), "λ = 1.5", "dg-c2", "start")
    f.text(205, 300, "density p(x) = λe^(−λx)", "dg-n")
    f.text(580, 300, "survival P(X > t) = e^(−λt)", "dg-n")
    f.text(380, 328, "Mean wait = 1/λ: 2 for λ = 0.5 and 0.67 for λ = 1.5. For λ = 0.5, P(X > 3) = 0.2231.", "dg-s")
    return f, PDI, "A larger rate means shorter waits: the density starts higher and the survival curve drops faster."


def exp_balance():
    f = Figure("m-exp-balance", 760, 300, "The expectation as a balance point",
               "A beam with weights at positions 1 to 6. For a fair die each weight is 1/6 and the balance point is at 3.5. "
               "For a loaded die the weight at 6 is 0.5 and the others are 0.1, and the balance point moves to 4.5.")
    for row, (probs, mu, name) in enumerate((([1 / 6] * 6, 3.5, "fair die: mean 3.5"),
                                             ([0.1] * 5 + [0.5], 4.5, "loaded die: mean 4.5"))):
        y = 90 + row * 130
        x0, x1 = 120, 640
        X = lambda v: x0 + (v - 0.5) / 6.5 * (x1 - x0)
        f.line((x0, y), (x1, y), "dg-axis", guard=False)
        for k in range(1, 7):
            r = 6 + 40 * probs[k - 1]
            f.dot((X(k), y - r - 2), "dg-dot-1" if row == 0 else "dg-dot-2", r)
            f.text(X(k), y + 20, str(k), "dg-tick", check=False, tick=True)
        fx = X(mu)
        f.polygon([(fx, y + 2), (fx - 12, y + 24), (fx + 12, y + 24)], "dg-fill-3")
        f.text(60, y + 4, name, "dg-n", "start")
    f.text(380, 290, "Triangles mark the balance point. Bigger dots are more probable outcomes.", "dg-s")
    return f, PE, "The mean is where the weighted values balance. Loading the 6 pulls the balance point from 3.5 to 4.5."


def exp_spread():
    import math
    pdf = lambda x, s: math.exp(-x * x / (2 * s * s)) / (s * math.sqrt(2 * math.pi))
    f = Figure("m-exp-spread", 760, 330, "Same mean, different spread",
               "Three bell curves centred at 0 with standard deviations 0.5, 1 and 2. The narrow one is tall, the wide one is flat. "
               "All have mean 0 but variances 0.25, 1 and 4.")
    a = f.axes((60, 30, 660, 230), (-6, 6), (0, 0.9))
    a.grid(1)
    a.curve(lambda x: pdf(x, 0.5), -6, 6, "dg-plot-2", n=300)
    a.curve(lambda x: pdf(x, 1), -6, 6, "dg-plot", n=300)
    a.curve(lambda x: pdf(x, 2), -6, 6, "dg-plot-3", n=300)
    a.label((-1.3, 0.72), "σ = 0.5", "dg-c2", "end")
    a.label((1.6, 0.36), "σ = 1", "dg-c1", "start")
    a.label((3.6, 0.13), "σ = 2", "dg-c3", "start")
    f.text(380, 300, "All three have mean 0. The variances are 0.25, 1 and 4.", "dg-n")
    f.text(380, 322, "Variance is the average squared distance from the mean; the standard deviation σ is its square root.", "dg-s")
    return f, PE, "The mean says where the centre is; the variance says how spread out the values are."


def exp_correlation():
    import random
    f = Figure("m-exp-correlation", 760, 330, "Scatter plots with positive, zero and negative correlation",
               "Three scatter plots. Left: points rise from left to right, correlation about 0.9. Middle: points form a cloud with no trend, "
               "correlation about 0. Right: points fall from left to right, correlation about -0.9.")
    rnd = random.Random(3)
    for gi, (slope, name) in enumerate(((0.9, "positive: ρ ≈"), (0.0, "none: ρ ≈"), (-0.9, "negative: ρ ≈"))):
        pts = []
        for _ in range(40):
            x = rnd.gauss(0, 1)
            y = slope * x + rnd.gauss(0, math.sqrt(max(1e-6, 1 - slope * slope)) * 0.6 + 0.25)
            pts.append((x, y))
        mx = sum(p[0] for p in pts) / len(pts)
        my = sum(p[1] for p in pts) / len(pts)
        sxy = sum((p[0] - mx) * (p[1] - my) for p in pts)
        sxx = sum((p[0] - mx) ** 2 for p in pts)
        syy = sum((p[1] - my) ** 2 for p in pts)
        r = sxy / math.sqrt(sxx * syy)
        ox = 40 + gi * 240
        a = f.axes((ox, 30, 210, 220), (-3.2, 3.2), (-3.2, 3.2))
        a.grid(1, ticks=False)
        for p in pts:
            if -3.2 < p[0] < 3.2 and -3.2 < p[1] < 3.2:
                a.dot(p, "dg-dot-1" if gi != 2 else "dg-dot-2", 3)
        f.text(ox + 105, 282, f"{name} {r:+.2f}".replace("-", "−").replace("+", "+"), "dg-n")
    f.text(380, 316, "Correlation near +1: strong upward line. Near 0: no linear trend. Near −1: strong downward line.", "dg-s")
    return f, PE, "Each dot is one pair (x, y). Correlation measures how close the cloud is to a straight line, and in which direction."


def dist_mvg():
    f = Figure("m-dist-mvg", 760, 330, "Isotropic versus correlated 2D Gaussian contours",
               "Two 2D coordinate planes side by side. Left: circular 1-sigma and 2-sigma contours for an isotropic Gaussian with correlation 0. "
               "Right: tilted elliptical 1-sigma and 2-sigma contours for a correlated Gaussian with correlation 0.8.")
    for gi, (rho, title) in enumerate(((0.0, "Isotropic: ρ = 0"), (0.8, "Correlated: ρ = 0.8"))):
        ox = 45 + gi * 360
        a = f.axes((ox, 32, 300, 230), (-3.2, 3.2), (-3.2, 3.2))
        a.grid(1, ticks=False)
        l11, l21, l22 = 1.0, rho, math.sqrt(1.0 - rho * rho)
        for r, cls in ((2.0, "dg-plot-2"), (1.0, "dg-plot")):
            pts = []
            for k in range(73):
                th = 2 * math.pi * k / 72
                u, v = r * math.cos(th), r * math.sin(th)
                x = l11 * u
                y = l21 * u + l22 * v
                pts.append(a.px(x, y))
            f.polyline(pts, cls)
        a.dot((0, 0), "dg-dot-1", 4)
        f.text(ox + 150, 286, title, "dg-n")
    f.text(380, 318, "Inner curve: 1σ contour. Outer curve: 2σ contour. Off-diagonal covariance tilts and stretches the ellipse.", "dg-s")
    return f, PDI, "Covariance shapes the 2D Gaussian: zero correlation gives circles, positive correlation tilts the ellipses along y = x."


def exp_clt():
    f = Figure("m-exp-clt", 760, 330, "Central Limit Theorem: sample means of Exponential(1) become bell-shaped",
               "Three panels showing the distribution of the sample mean of Exponential(1) draws for n = 1, n = 4 and n = 30. "
               "At n = 1 the curve is strongly right-skewed. At n = 4 it is mildly skewed. At n = 30 it is a narrow bell curve centred at 1.")
    configs = ((1, "n = 1 (parent Exp(1))", (0.0, 4.0), 1.15),
               (4, "n = 4 (mean of 4)", (0.0, 3.0), 1.15),
               (30, "n = 30 (narrow bell)", (0.2, 1.8), 2.5))
    for gi, (n, label, xlim, ymax) in enumerate(configs):
        ox = 35 + gi * 245
        a = f.axes((ox, 36, 210, 215), xlim, (0.0, ymax))
        a.grid(1, ticks=False)
        pts = []
        steps = 80
        log_pref = n * math.log(n) - math.lgamma(n)
        for k in range(steps + 1):
            x = xlim[0] + (xlim[1] - xlim[0]) * k / steps
            if x <= 1e-6:
                y = float(n) if n == 1 else 0.0
            else:
                y = math.exp(log_pref + (n - 1) * math.log(x) - n * x)
            pts.append(a.px(x, min(y, ymax)))
        f.polyline(pts, "dg-plot")
        f.line(a.px(1.0, 0.0), a.px(1.0, ymax * 0.95), "dg-v0", dash=True)
        f.text(ox + 105, 282, label, "dg-n")
    f.text(380, 316, "Dashed line marks the true mean μ = 1. As n grows, the average loses its skew and shrinks as 1/√n.", "dg-s")
    return f, PE, "Even for a strongly skewed Exponential(1) parent, the distribution of the sample mean turns into a narrow bell curve as n grows."

DIAGRAMS = [venn, fmap, plots_explog, plots_act, compose,
            vec_arrow, vec_add, norm_balls, dot_proj, cos_cases,
            matmul_shapes, lin_map, rotation, order_matters,
            span_cases, col_null, row_col, three_cases, det_area, det_cases,
            proj_line, ls_geometry, ls_fit, gram_schmidt_fig,
            eigen_idea, eigen_cases, power_iter_fig,
            quad_forms, pd_ellipse, gd_zigzag, svd_steps, svd_spectrum, lora_shapes,
            pca_projection, pca_variance_angle, pca_ratings,
            factor_shapes, householder_fig, chol_sampling, orth_loss,
            tensor_ranks, broadcast_fig, einsum_attention, block_scaling,
            secant_tangent, discontinuities, f_and_fprime, fd_error, ste_fig,
            product_rule_fig, chain_graph, act_derivs, vanishing_fig, backprop_1d,
            contour_gradient, partial_slice, directional_fig, chain_paths, gd_2d, norm_steepest,
            jac_layout, jac_local, jvp_vjp, hess_critical, gauss_newton,
            taylor_orders, taylor_radius, newton_steps, quad_lr, taylorseer_fig,
            mc_linear_shapes, mc_einsum_grad, mc_attn_bwd,
            bp_network, bp_gates, bp_memory, bp_bw_split,
            ad_trace, ad_forward, ad_reverse, ad_modes, ad_fanout, ad_hvp,
            int_riemann, int_ftc, int_gauss, int_mc, int_grad_est, int_is, int_euler,
            prob_events, prob_tree, prob_joint,
            dist_pmf_cdf, dist_binomial, dist_temperature, dist_poisson, dist_gaussian, dist_flow, dist_exponential,
            dist_mvg, exp_balance, exp_spread, exp_correlation, exp_clt]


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
