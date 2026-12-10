"""The Velvet Revue: open-air cabaret theatre, marquee, foyer court and backstage Curtain Walk.

Everything is laid out in the theatre's LOCAL frame: origin = performer spot at (-114, -110),
-Y = toward the audience (north-east), +X = the audience's right. Shares helpers with build_court.py.
Run: Blender -b --factory-startup --python-exit-code 1 -P build_revue.py [-- --no-preview]
"""
import math
import os
import sys

from mathutils import Matrix

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
import nk  # noqa: E402
import build_court as bc  # noqa: E402
from build_court import V, frame, ico, octa, loft, sheet, slab, lights_on, catenary, arch_band  # noqa: E402

PI, TAU = math.pi, math.tau
BASE = 3 * PI / 4                       # yaw of the stage front (2.356)
T = frame((-114, -110, 0), BASE)
ST = 1.2                                # stage floor height
PRINCESS = (-66, -56)
rng = bc.rng


def W(x, y, z=0.0):
    return T @ V(x, y, z)


def wy(ly=0.0):
    """Local facing -> world yaw. 0 = toward the ring road, PI = toward the stage back."""
    return BASE + ly


def LF(x, y, z=0.0, ly=0.0):
    return frame(W(x, y, z), wy(ly))


def box(size, x, y, z, mat, ly=0.0, bevel=0.0, group=None):
    nk.box(size, W(x, y, z), mat, yaw=wy(ly), bevel=bevel, group=group)


def cbox(x, y, w, d, ly=0.0):
    p = W(x, y)
    nk.collider_box(p.x, p.y, w, d, wy(ly))


def ccirc(x, y, r):
    p = W(x, y)
    nk.collider_circle(p.x, p.y, r)


def tube(pts, r, mat, sides=4, closed=False, group=None):
    nk.tube([W(*p) for p in pts], r, mat, sides=sides, closed=closed, group=group)


def lamps(pts, spacing=0.38, r=0.065, mat="bulb"):
    lights_on([W(*p) for p in pts], spacing, r, mat)


def sign(text, x, y, z, ly, w, h, style="marquee", sub=""):
    nk.sign(text, W(x, y, z), wy(ly), w, h, style=style, sub=sub)


def prop(name, x, y, ly=0.0, r=0.0, z=0.0, scale=1.0):
    nk.prop(name, W(x, y, z), wy(ly), scale)
    if r:
        ccirc(x, y, r)


def pave(x0, x1, y0, y1, mat, z=0.02):
    nk.add([W(x0, y0, z), W(x1, y0, z), W(x1, y1, z), W(x0, y1, z)], [[0, 1, 2, 3]], mat)


def front_y(x):
    return -4.0 - 1.8 * (1 - min(1.0, abs(x) / 10.0) ** 2)


def arch_z(x, hs=9.5, spring=8.4, rise=3.0):
    return spring + rise * math.sqrt(max(0.0, 1 - (x / hs) ** 2))


# ------------------------------------------------------------------ ground

def paving():
    pave(-9, 9, -88, -54, "plaza_stone")
    pave(-4, 4, -93.5, -88, "plaza_stone")
    pave(-19.5, 19.5, -54, -24, "plaza_stone")
    pave(-12.6, 12.6, -24, -3, "marble_dark")
    for s in (-1, 1):
        pave(*sorted((s * 12.6, s * 24.0)), -24, 13, "cobble")
        pave(*sorted((s * 9.3, s * 14.2)), -68, -54, "cobble")
    pave(-13.0, 13.0, 6.4, 13.0, "wood_dark", z=0.025)
    # gilt borders
    for x in (-9, 9):
        pave(x - 0.3, x + 0.3, -88, -54, "marble_dark", 0.028)
        pave(x - 0.06, x + 0.06, -88, -54, "gold", 0.032)
    for y in (-54.0, -24.0):
        pave(-19.5, 19.5, y - 0.3, y + 0.3, "marble_dark", 0.028)
        pave(-19.5, 19.5, y - 0.06, y + 0.06, "gold", 0.032)
    for i in range(-4, 5):
        for j in range(6):
            x, y = i * 4.0 + (2 if j % 2 else 0), -50 + j * 4.8
            if abs(x) <= 18:
                nk.add([W(x - 0.8, y, 0.033), W(x, y - 0.8, 0.033), W(x + 0.8, y, 0.033), W(x, y + 0.8, 0.033)],
                       [[0, 1, 2, 3]], "marble_dark")
    # the red carpet: from the ring road to the footlights
    pave(-2.4, 2.4, -93.3, -24, "velvet_red", 0.04)
    pave(-1.15, 1.15, -24, -6.0, "velvet_red", 0.04)
    for x0, y0, y1 in ((-2.5, -93.3, -24), (2.5, -93.3, -24), (-1.22, -24, -6), (1.22, -24, -6)):
        pave(x0 - 0.06, x0 + 0.06, y0, y1, "gold", 0.045)
    # stars set into the foyer floor
    for x, y, r in ((0, -46, 1.7), (0, -34, 1.3), (0, -62, 1.2), (0, -83, 1.2)):
        bc.star(0, 0, r, "gold", LF(x, y, 0.05) @ Matrix.Rotation(PI / 2, 4, "X"), th=0.005, points=5)
    p = V(PRINCESS[0], PRINCESS[1], 0)
    nk.disc(3.7, p + V(0, 0, 0.048), "gold", inner=3.55)
    nk.disc(3.4, p + V(0, 0, 0.048), "velvet_pink", inner=3.25)
    for i in range(12):
        a = i / 12 * TAU
        q = p + V(3.0 * math.cos(a), 3.0 * math.sin(a), 0.052)
        bc.star(0, 0, 0.22, "gold", frame(q) @ Matrix.Rotation(PI / 2, 4, "X"), th=0.004)


# ------------------------------------------------------------------ stage, proscenium, curtains

def stage():
    nf = 24
    front = [(-10 + 20 * i / nf, front_y(-10 + 20 * i / nf)) for i in range(nf + 1)]
    poly = [(-10, 6.0)] + front + [(10, 6.0)]
    nk.extrude(poly, 1.1, W(0, 0, 0), "velvet_red", yaw=BASE)
    nk.extrude(poly, 0.1, W(0, 0, 1.1), "wood", yaw=BASE)
    for z, r in ((1.14, 0.09), (0.12, 0.08), (0.86, 0.035)):
        tube([(x, y - 0.02, z) for x, y in front], r, "gold", sides=5)
    for i in range(1, nf, 2):
        x, y = front[i]
        nk.tube(bc.heart(0, 0.5, 0.24, LF(x, y - 0.07)), 0.028, "neon_pink", sides=4)
    for i in range(0, nf + 1, 2):
        x, y = front[i]
        box((0.14, 0.14, 1.08), x, y - 0.03, 0.04, "gold")
    # footlights: gilt shells with a bulb in each
    for i in range(19):
        x = -9.0 + i
        y = front_y(x) + 0.34
        Mf = LF(x, y, ST)
        sheet(lambda u, v: (0.26 * math.cos(PI * u) * (1 - 0.15 * v), -0.2 + 0.24 * math.sin(PI * u * 0.0 + PI * v / 2),
                            0.28 * math.sin(PI * u) * math.cos(PI * v / 2)), 8, 3, "gold", Mf)
        ico(W(x, y + 0.04, ST + 0.09), 0.1, "bulb")
    lamps([(x, y - 0.12, 0.98) for x, y in front], 0.42, 0.055)
    # floor inlay: Marci's mark
    nk.torus(2.3, 0.04, W(0, 0, ST + 0.005), "gold", seg=40, sides=4)
    nk.torus(2.6, 0.03, W(0, 0, ST + 0.005), "neon_pink", seg=40, sides=4)
    bc.star(0, 0, 1.5, "gold", LF(0, 0, ST + 0.012) @ Matrix.Rotation(PI / 2, 4, "X"), th=0.008)
    # showgirl stair at the back
    for i in range(5):
        w = 9.0 - i * 0.7
        box((w, 2.4 - i * 0.45, 0.24), 0, 3.4 + i * 0.225, ST + i * 0.24, "marble")
        tube([(-w / 2, 2.19 + i * 0.45, ST + i * 0.24 + 0.2), (w / 2, 2.19 + i * 0.45, ST + i * 0.24 + 0.2)], 0.025, "gold")
        lamps([(-w / 2 + 0.2, 2.17 + i * 0.45, ST + i * 0.24 + 0.1), (w / 2, 2.17 + i * 0.45, ST + i * 0.24 + 0.1)], 0.42, 0.04)
    for s in (-1, 1):
        prop("candelabra", s * 7.8, 3.6, 0, z=ST, scale=1.1)
        prop("flower_urn", s * 6.0, 4.6, 0, z=ST, scale=1.2)
        bc.bush(W(s * 8.6, 4.8, ST + 0.35), 0.7, n=45, mats=("leaf", "blossom_pink", "velvet_pink"))
    # backdrop: purple night with a crescent, stars and a heart
    Mb = LF(0, 5.55)
    bc.curtain(-10, 10, 0.0, ST, 11.2, "velvet_purple", folds=18, amp=0.13, M=Mb)
    cres = [W(2.35 * math.cos(a), 5.3, 7.1 + 2.35 * math.sin(a)) for a in [0.75 * PI + i / 30 * 1.3 * PI for i in range(31)]]
    inner = []
    for i, p in enumerate(cres):
        k = math.sin(PI * i / 30)
        a = 0.75 * PI + i / 30 * 1.3 * PI
        inner.append(W((2.35 - 0.9 * k) * math.cos(a), 5.3, 7.1 + (2.35 - 0.9 * k) * math.sin(a)))
    nk.tube(cres, 0.09, "neon_gold", sides=6)
    nk.tube(inner, 0.07, "neon_gold", sides=6)
    nk.tube(bc.heart(0.9, 7.0, 0.8, LF(0, 5.28)), 0.08, "neon_pink", sides=6)
    for _ in range(90):
        x, z = rng.uniform(-9.4, 9.4), rng.uniform(3.2, 10.8)
        if (x - 0.3) ** 2 + (z - 7.0) ** 2 < 8:
            continue
        octa(W(x, 5.34, z), rng.choice((0.05, 0.07, 0.1)), "bulb", sz=1.8)
    for x, z, r in ((-6.5, 8.4, 0.55), (-4.9, 4.9, 0.35), (5.6, 9.2, 0.45), (7.2, 5.8, 0.6), (-7.8, 6.0, 0.3)):
        bc.star(x, z, r, "gold", LF(0, 5.36), points=4, inner=0.25)
    # building shell behind and beside the stage
    box((21.6, 0.5, 11.4), 0, 6.2, 0, "plaster")
    box((22.0, 0.8, 0.3), 0, 6.2, 11.4, "gold")
    for s in (-1, 1):
        box((0.6, 9.0, 10.2), s * 10.45, 1.5, 0, "plaster")
        box((0.85, 9.2, 0.28), s * 10.45, 1.5, 10.2, "gold")
        for k, y in enumerate((-0.8, 2.0, 4.6)):
            M = LF(s * 10.77, y, 0, s * PI / 2)
            bc.arched_panel(1.2, 1.7, "window_warm" if k != 1 else "window_violet", M, z0=3.6)
            arch_band(0.6, 5.3, 0.6, 0.12, 0.14, "gold", M, seg=10)
            box((0.2, 1.5, 0.14), s * 10.78, y, 3.45, "gold")
        for y in (-2.2, 0.6, 3.3, 5.9):
            nk.cyl(0.13, 10.2, W(s * 10.78, y, 0), "gold", seg=8)
        lamps([(s * 10.9, -2.6, 10.1), (s * 10.9, 6.1, 10.1)], 0.5)

    # drapes lining the inside of the wings
    for sx in (-1, 1):
        Mw = LF(sx * 10.08, 1.5, 0, -sx * PI / 2)
        bc.curtain(-4.1, 4.1, 0.0, ST, 9.6, "velvet_red", folds=9, amp=0.1, M=Mw)
        for k in range(3):
            bc.swag(-4.1 + k * 2.73, -4.1 + (k + 1) * 2.73, -0.16, 9.9, 0.7, "velvet_pink", M=Mw, depth=0.12)
    # gilded rear elevation
    for k in range(7):
        x = -9.0 + k * 3.0
        M = LF(x, 6.47, 0, PI)
        bc.arched_panel(1.1, 1.8, "window_warm" if k % 2 == 0 else "window_violet", M, z0=6.2)
        arch_band(0.55, 8.0, 0.55, 0.12, 0.14, "gold", M, seg=10)
        box((1.4, 0.2, 0.14), x, 6.5, 6.05, "gold")
    for k in range(8):
        box((0.3, 0.14, 6.0), -10.5 + k * 3.0, 6.5, 5.2, "marble")
    box((21.8, 0.22, 0.18), 0, 6.5, 5.1, "gold")
    # sweeping crimson roof
    def roof(u, v):
        x = -11.2 + 22.4 * u
        y = -2.6 + 9.2 * v
        z = 11.5 + 2.6 * (1 - (2 * u - 1) ** 2) ** 0.8 * (1.0 - 0.15 * v)
        return W(x, y, z)
    sheet(lambda u, v: tuple(roof(u, v)), 24, 2, "roof_red")
    for v in (0.0, 0.5, 1.0):
        nk.tube([roof(i / 24, v) for i in range(25)], 0.09, "gold", sides=5)
    for i in range(0, 25, 3):
        nk.tube([roof(i / 24, v / 2) for v in range(3)], 0.05, "gold", sides=4)
    nk.add([roof(i / 24, 1.0) for i in range(25)], [list(range(24, -1, -1))], "plaster")
    proscenium()
    cbox(0, 1.25, 22.0, 10.6)
    cbox(0, -4.7, 18.0, 1.5)
    cbox(0, -5.55, 10.0, 0.6)


def proscenium():
    y = -3.3
    M = LF(0, y)
    for s in (-1, 1):
        x = s * 10.6
        box((2.7, 2.0, 1.4), x, y, 0, "marble_dark", bevel=0.12)
        box((2.2, 1.5, 7.0), x, y, 1.4, "marble", bevel=0.08)
        box((1.2, 0.1, 5.6), x, y - 0.78, 2.1, "velvet_pink")
        for dx in (-0.85, 0.85):
            p = W(x + dx, y - 0.82, 0)
            bc.column(p.x, p.y, 7.0, r=0.2, mat="marble", z=1.4)
        box((2.8, 2.1, 0.5), x, y, 8.4, "gold", bevel=0.12)
        box((2.2, 1.5, 2.6), x, y, 8.9, "marble")
        box((2.7, 2.0, 0.28), x, y, 11.5, "gold")
        nk.lathe([(0.75, 0), (0.95, 0.4), (0.8, 1.0), (0.2, 1.5), (0.26, 1.8), (0.03, 2.9)], W(x, y, 11.78), "gold", seg=12)
        ico(W(x, y, 14.75), 0.2, "neon_pink")
        Mp = LF(x, y - 0.77)
        bc.arched_panel(1.0, 1.0, "window_violet", Mp, y=-0.01, z0=9.3)
        arch_band(0.5, 10.3, 0.5, 0.13, 0.14, "gold", Mp, seg=10)
        nk.tube(bc.heart(0, 5.0, 0.42, LF(x, y - 0.9)), 0.06, "neon_pink", sides=5)
        for dx in (-0.45, 0.45):
            lamps([(x + dx, y - 0.88, 2.2), (x + dx, y - 0.88, 4.3)], 0.36)
            lamps([(x + dx, y - 0.88, 5.8), (x + dx, y - 0.88, 7.9)], 0.36)
        for k in (-1, 0, 1):
            ico(W(x + k * 0.5, y - 1.05, 8.65), 0.13, "bulb")
    arch_band(9.5, 8.4, 3.0, 1.35, 1.2, "marble", M, seg=36)
    for hs, rise, yy, r in ((9.5, 3.0, -0.66, 0.13), (10.85, 4.35, -0.66, 0.15), (9.5, 3.0, 0.62, 0.1)):
        tube([(hs * math.cos(PI * i / 36), y + yy, 8.4 + rise * math.sin(PI * i / 36)) for i in range(37)], r, "gold", sides=6)
    for hs, rise in ((9.82, 3.32), (10.5, 4.0)):
        lamps([(hs * math.cos(PI * i / 60), y - 0.68, 8.4 + rise * math.sin(PI * i / 60)) for i in range(61)], 0.46, 0.085)
    for i in range(1, 12):
        a = PI * i / 12
        bc.star(10.16 * math.cos(a), 8.4 + 3.66 * math.sin(a), 0.22, "gold", M, y=-0.62)
    # cartouche
    shield = [(-3.9, 12.5), (3.9, 12.5), (4.5, 13.35), (3.7, 14.2), (1.5, 14.35), (0, 14.9), (-1.5, 14.35),
              (-3.7, 14.2), (-4.5, 13.35)]
    slab(shield, -0.62, 0.25, "velvet_red", M)
    tube([(a, y - 0.66, b) for a, b in shield], 0.11, "gold", sides=5, closed=True)
    lamps([(a * 0.93, y - 0.72, 13.4 + (b - 13.4) * 0.84) for a, b in shield + shield[:1]], 0.36, 0.06)
    sign("One More Bow", 0, y - 0.7, 13.35, 0, 6.6, 1.5, sub="three showtimes. choose your bow.")
    bc.crown(0, 14.95, 1.9, M, y=-0.1, gem="neon_pink")
    for i in range(9):
        a = PI * (0.1 + 0.8 * i / 8)
        loft([(2.0 * math.cos(a), 0.2, 14.0 + 1.0 * math.sin(a)), (4.9 * math.cos(a), 0.2, 14.0 + 2.9 * math.sin(a))],
             [0.11, 0.01], "gold", sides=4, M=M, caps=False)

    # --- curtains
    Mc = LF(0, -2.65)
    for s in (-1, 1):
        def leg(u, v, s=s):
            z = ST + v * (arch_z(9.4 - 3.0 * u) - ST)
            if z < 4.0:
                width = 1.25 + 0.85 * ((4.0 - z) / (4.0 - ST)) ** 1.3
            else:
                width = 1.25 + 2.1 * min(1.0, (z - 4.0) / 4.5) ** 0.75
            return (s * (9.55 - u * width), 0.2 * math.sin(u * 5 * TAU) + 0.05 * u, z)
        sheet(leg, 30, 14, "velvet_red", Mc)
        nk.tube([Mc @ V(*leg(1.0, i / 14)) for i in range(15)], 0.06, "gold", sides=5)
        zt = (4.0 - ST) / (arch_z(6.4) - ST)
        tie = [Mc @ V(*(a + b for a, b in zip(leg(i / 10, zt), (0, -0.27, -0.18 * math.sin(PI * i / 10))))) for i in range(11)]
        nk.tube(tie, 0.09, "gold", sides=6)
        p = tie[-1]
        nk.cyl(0.04, 0.5, p - V(0, 0, 0.55), "gold", seg=6)
        nk.cyl(0.18, 0.42, p - V(0, 0, 0.95), "gold", seg=8, r2=0.06)

    def valance(u, v):
        x = -9.45 + 18.9 * u
        z = arch_z(x) - v * (0.75 + 0.35 * abs(math.sin(u * 7 * PI)))
        return (x, 0.16 * math.sin(u * 28 * TAU) * v - 0.12, z)
    sheet(valance, 168, 2, "velvet_red", Mc)
    nk.tube([Mc @ V(*valance(i / 84, 1.0)) for i in range(85)], 0.055, "gold", sides=4)
    xs = [-8.4, -5.1, -1.7, 1.7, 5.1, 8.4]
    for a, b in zip(xs, xs[1:]):
        z = min(arch_z(a), arch_z(b)) - 0.45
        bc.swag(a, b, -0.32, z, 0.95, "velvet_red" if abs(a + b) > 0.1 else "velvet_pink", M=Mc, depth=0.3, band=0.4)
    for x in xs:
        z = arch_z(x) - 0.7
        ico(Mc @ V(x, -0.45, z), 0.22, "gold")
        nk.cyl(0.15, 0.55, Mc @ V(x, -0.45, z - 0.72), "gold", seg=8, r2=0.05)


# ------------------------------------------------------------------ auditorium

def seat(M, cushion="velvet_red"):
    yaw = M.to_euler().z
    for s in (-1, 1):
        nk.box((0.07, 0.5, 0.62), M @ V(s * 0.3, 0.0, 0), "gold", yaw=yaw)
    nk.box((0.54, 0.48, 0.12), M @ V(0, 0, 0.36), cushion, yaw=yaw)
    back = [(-0.27, 0.5), (0.27, 0.5), (0.29, 0.94), (0.15, 1.08), (-0.15, 1.08), (-0.29, 0.94)]
    slab(back, 0.19, 0.28, cushion, M)
    nk.tube([M @ V(x, 0.23, z) for x, z in back[1:]] + [M @ V(back[0][0], 0.23, back[0][1])], 0.032, "gold", sides=4)


def auditorium():
    ROWS, PER = 8, 10
    centre_y = 8.0
    for row in range(ROWS):
        R = centre_y - (-9.6 - 1.55 * row)
        for side in (-1, 1):
            thetas = [side * (1.78 + 0.76 * j) / R for j in range(PER)]
            for j, th in enumerate(thetas):
                x, y = R * math.sin(th), centre_y - R * math.cos(th)
                ly = PI + th
                seat(LF(x, y, 0, ly), "velvet_pink" if row == 0 else "velvet_red")
                nk.mark("SEAT", "revue", W(x, y, 0), wy(ly), row=row, n=(j + 1) * side, seat_height=0.48)
            for a, b in ((0, 2), (3, 6), (7, 9)):
                th = (thetas[a] + thetas[b]) / 2
                x, y = R * math.sin(th), centre_y - R * math.cos(th)
                cbox(x, y, abs(thetas[b] - thetas[a]) * R + 0.68, 0.5, th)
        # aisle lamps on the row ends
        y = centre_y - R * math.cos(1.45 / R)
        for s in (-1, 1):
            ico(W(s * 1.3, y, 0.12), 0.07, "bulb")
    # side balustrades with gaps to the side passages
    for s in (-1, 1):
        for a, b in ((-24.0, -17.4), (-14.2, -11.2)):
            bc.balustrade(W(s * 12.4, a).xy, W(s * 12.4, b).xy)
            cbox(s * 12.4, (a + b) / 2, 0.42, b - a + 0.4)
        # poles with festoons
        poles = (-6.8, -14.2, -23.9)
        for y in poles:
            nk.cyl(0.11, 7.6, W(s * 12.4, y, 0), "gold", seg=8)
            nk.lathe([(0.2, 0), (0.08, 0.18), (0.2, 0.36), (0.02, 0.75)], W(s * 12.4, y, 7.6), "gold", seg=8)
            ccirc(s * 12.4, y, 0.2)
        for a, b in zip(poles, poles[1:]):
            bc.swag(0, abs(b - a), 0, 6.6, 1.0, "velvet_red", M=LF(s * 12.4, a, 0, -PI / 2), depth=0.15, band=0.25)
            lamps(catenary((s * 12.4, a, 7.5), (s * 12.4, b, 7.5), 0.7, 14), 0.5)
    for y, drop in ((-6.8, 0.8), (-14.2, 1.3), (-23.9, 1.1)):
        lamps(catenary((-12.4, y, 7.6), (0, y, 7.9), drop, 18), 0.55)
        lamps(catenary((0, y, 7.9), (12.4, y, 7.6), drop, 18), 0.55)
    # rope line at the back, open at the aisle and the sides
    for s in (-1, 1):
        for x in (2.0, 4.6, 7.2, 9.8):
            prop("rope_post", s * x, -23.9, 0, r=0.15)
        for a, b in ((2.0, 4.6), (4.6, 7.2), (7.2, 9.8)):
            nk.tube(catenary(W(s * a, -23.9, 0.95), W(s * b, -23.9, 0.95), 0.2, 8), 0.04, "velvet_red", sides=5)
        cbox(s * 5.9, -23.9, 7.9, 0.15)
    royal_box()
    nk.mark("SHOW", "cabaret", W(0, -12.4, 0), wy(PI))
    nk.mark("STAGE", "cabaret", W(0, 0, ST), wy(0))


def royal_box():
    x, y = -14.0, -8.4
    box((3.0, 4.2, 2.2), x, y, 0, "marble", bevel=0.15)
    box((3.2, 4.4, 0.22), x, y, 2.2, "gold", bevel=0.06)
    for k in (-1.3, 0, 1.3):
        nk.tube(bc.heart(0, 1.15, 0.36, LF(x + 1.54, y + k, 0, PI / 2)), 0.045, "neon_pink", sides=4)
    bc.swag(0, 4.4, 0, 2.2, 0.55, "velvet_red", M=LF(x + 1.62, y - 2.2, 0, PI / 2), depth=0.18, band=0.3)
    bc.balustrade(W(x + 1.35, y - 1.95).xy, W(x + 1.35, y + 1.95).xy, z=2.42)
    for s in (-1, 1):
        bc.balustrade(W(x - 1.3, y + s * 1.95).xy, W(x + 1.35, y + s * 1.95).xy, z=2.42)
        for dx in (-1.3, 1.3):
            nk.cyl(0.09, 3.0, W(x + dx, y + s * 1.95, 2.42), "gold", seg=8)

    def dome(u, v):
        a = u * TAU
        r = (1 - v) ** 0.6
        return tuple(W(x + 1.85 * r * math.cos(a), y + 2.55 * r * math.sin(a), 5.4 + 1.5 * v))
    sheet(dome, 24, 5, "roof_red")
    nk.tube([V(*dome(i / 24, 0)) for i in range(25)], 0.09, "gold", sides=5)
    lights_on([V(*dome(i / 36, 0.04)) for i in range(37)], 0.42)
    bc.crown(0, 6.9, 0.9, LF(x, y, 0, PI / 2))
    bc.curtain(-1.9, 1.9, 0.0, 2.42, 5.45, "velvet_purple", folds=7, amp=0.1, M=LF(x - 1.38, y, 0, PI / 2))
    for k, dy in enumerate((-1.05, 0.0, 1.05)):
        bc.gilt_chair(LF(x + 0.2, y + dy, 2.42, PI / 2), "velvet_pink" if k == 2 else "velvet_red")
    sign("GUEST", x + 1.68, y + 1.05, 2.95, PI / 2, 0.8, 0.28, style="gold")
    sign("Royal Box", x + 1.92, y, 1.6, PI / 2, 2.6, 0.55, style="gold", sub="two seats and a dangerous guest")
    cbox(x, y, 3.2, 4.4)


# ------------------------------------------------------------------ lighting rigs

def rigs():
    nk.mat_def("revue_beam", "#ffd9ee", 1.0, 0.0, "#ffb8e0", 0.4, 0.025)
    nk.mat_def("revue_beam_blue", "#cfd8ff", 1.0, 0.0, "#9fb0ff", 0.5, 0.03)
    for s, tag in ((-1, "l"), (1, "r")):
        x, y, h = s * 12.7, -19.4, 8.2
        for dx in (-0.22, 0.22):
            for dy in (-0.22, 0.22):
                nk.cyl(0.04, h, W(x + dx, y + dy, 0), "iron", seg=5, caps=False)
        for k in range(int(h / 0.6)):
            z = k * 0.6
            tube([(x - 0.22, y - 0.22, z), (x + 0.22, y - 0.22, z + 0.6)], 0.022, "iron")
            tube([(x + 0.22, y + 0.22, z), (x - 0.22, y + 0.22, z + 0.6)], 0.022, "iron")
            tube([(x - 0.22, y + 0.22, z), (x - 0.22, y - 0.22, z + 0.6)], 0.022, "iron")
            tube([(x + 0.22, y - 0.22, z), (x + 0.22, y + 0.22, z + 0.6)], 0.022, "iron")
        box((0.7, 1.8, 0.14), x, y, h, "iron")
        ccirc(x, y, 0.42)
        g = nk.group("sway_spot_" + tag, tuple(W(x, y, h)))
        for k, (tx, ty) in enumerate(((s * 1.6, -0.6), (-s * 3.4, 0.8))):
            c = V(x - s * 0.1, y - 0.55 + k * 1.1, h + 0.42)
            d = (V(tx, ty, ST) - c).normalized()
            loft([W(*(c - d * 0.3)), W(*(c + d * 0.25))], [0.2, 0.28], "black", sides=10, group=g, side=(0, 0, 1))
            loft([W(*(c + d * 0.255)), W(*(c + d * 0.27))], [0.22, 0.22], "window_warm", sides=10, group=g, side=(0, 0, 1))
            end = V(tx, ty, ST + 0.05)
            loft([W(*(c + d * 0.3)), W(*end)], [0.18, 0.8], "revue_beam", sides=12, group=g, side=(0, 0, 1), caps=False)
    # fly bar over the stage with cans
    tube([(-9.0, -1.6, 10.4), (9.0, -1.6, 10.4)], 0.07, "iron", sides=6)
    for i in range(9):
        x = -8 + i * 2
        nk.cyl(0.2, 0.42, W(x, -1.6, 9.92), "black", seg=8, r2=0.13)
        ico(W(x, -1.6, 9.9), 0.13, ("neon_pink", "window_warm", "neon_violet")[i % 3], scale=(1, 1, 0.5))
    # searchlights sweeping the sky behind the house
    for s, tag in ((-1, "l"), (1, "r")):
        x, y = s * 16.0, 14.4
        nk.cyl(0.75, 0.9, W(x, y, 0), "iron", seg=12)
        nk.torus(0.78, 0.06, W(x, y, 0.9), "gold", seg=16, sides=4)
        ccirc(x, y, 0.85)
        g = nk.group("spin_search_" + tag, tuple(W(x, y, 1.0)), speed=0.35 * s)
        base = W(x, y, 1.1)
        lean = W(s * 1, 0, 0) - W(0, 0, 0)
        tip = base + lean * 11 + V(0, 0, 32)
        d = (tip - base).normalized()
        loft([base - d * 0.1, base + d * 0.5], [0.4, 0.55], "chrome", sides=10, group=g)
        loft([base + d * 0.5, base + d * 0.52], [0.48, 0.48], "window_warm", sides=10, group=g)
        loft([base + d * 0.55, tip], [0.4, 1.9], "revue_beam_blue", sides=12, group=g, caps=False)


# ------------------------------------------------------------------ backstage Curtain Walk

def trunk(x, y, ly=0.0, mat="wood", z=0.0, s=1.0):
    M = LF(x, y, z, ly)
    yaw = wy(ly)
    nk.box((1.1 * s, 0.6 * s, 0.5 * s), M @ V(0, 0, 0), mat, yaw=yaw, bevel=0.05)
    loft([(-0.55 * s, 0, 0.5 * s), (0.55 * s, 0, 0.5 * s)], [(0.3 * s, 0.2 * s)] * 2, mat, sides=10, M=M)
    for dx in (-0.35 * s, 0.35 * s):
        loft([(dx - 0.04, 0, 0.5 * s), (dx + 0.04, 0, 0.5 * s)], [(0.315 * s, 0.215 * s)] * 2, "gold", sides=10, M=M, caps=False)
        nk.box((0.08, 0.62 * s, 0.5 * s), M @ V(dx, 0, 0), "gold", yaw=yaw)
    nk.box((0.14, 0.05, 0.16), M @ V(0, -0.31 * s, 0.36 * s), "gold", yaw=yaw)


def backstage():
    # dressing tables with bulb-framed mirrors against the stage house
    for i, x in enumerate((-8.0, -4.0, 0.0, 4.0, 8.0)):
        box((1.8, 0.7, 0.08), x, 6.82, 0.78, "marble")
        box((1.9, 0.1, 0.24), x, 7.17, 0.58, "gold")
        for dx in (-0.82, 0.82):
            nk.cyl(0.04, 0.78, W(x + dx, 7.1, 0), "gold", seg=6)
        M = LF(x, 6.5, 0, PI)
        oval = [(0.68 * math.cos(k / 20 * TAU), 1.9 + 0.85 * math.sin(k / 20 * TAU)) for k in range(20)]
        slab(oval, -0.05, 0.0, "chrome", M)
        nk.tube([M @ V(a, -0.07, b) for a, b in oval], 0.06, "gold", sides=5, closed=True)
        lights_on([M @ V(a * 1.17, -0.1, 1.9 + (b - 1.9) * 1.13) for a, b in oval + oval[:1]], 0.28, 0.06)
        bc.goods("bottles" if i % 2 == 0 else "wigs", LF(x, 6.85, 0.87, PI), 1.2)
        bc.gilt_chair(LF(x + 0.1, 7.75, 0, 0.0), ("velvet_pink", "velvet_red", "velvet_purple")[i % 3])
        cbox(x, 7.05, 1.95, 1.0)
        ccirc(x + 0.1, 7.75, 0.34)
    for x, m, z, s in ((-6.0, "wood", 0, 1.0), (-6.05, "velvet_purple", 0.7, 0.75), (2.0, "velvet_red", 0, 0.9),
                       (6.0, "wood", 0, 1.05)):
        trunk(x, 6.85, 0.05 * x, m, z, s)
    for x in (-6.0, 2.0, 6.0):
        cbox(x, 6.85, 1.2, 0.75)
    prop("barrel", -10.2, 7.0, 0, r=0.45)
    prop("crate", 10.1, 7.0, 0.4, r=0.5)
    # costume rails with gowns
    for s in (-1, 1):
        x0, x1 = s * 7.4, s * 10.6
        for x in (x0, x1):
            nk.cyl(0.035, 2.2, W(x, 11.0, 0), "gold", seg=6)
        tube([(x0, 11.0, 2.2), (x1, 11.0, 2.2)], 0.035, "gold", sides=6)
        for k in range(5):
            x = x0 + (x1 - x0) * (k + 0.5) / 5
            m = ("velvet_pink", "velvet_red", "cloth_white", "velvet_purple", "plush_pink")[(k + (s > 0)) % 5]
            nk.lathe([(0.34, 0.45), (0.26, 0.8), (0.1, 1.45), (0.17, 1.75), (0.07, 1.98)], W(x, 11.0, 0), m, seg=10)
            nk.torus(0.11, 0.02, W(x, 11.0, 1.45), "gold", seg=10, sides=4)
            tube([(x, 11.0, 1.98), (x, 11.0, 2.2)], 0.012, "gold")
        cbox((x0 + x1) / 2, 11.05, 3.4, 0.7)
    # outer curtain wall
    Mo = LF(0, 11.75)
    posts = [-12.0 + 4 * i for i in range(7)]
    for i, (a, b) in enumerate(zip(posts, posts[1:])):
        bc.curtain(a + 0.05, b - 0.05, 0.0, 0.05, 4.4, "velvet_red" if i % 2 == 0 else "velvet_purple", folds=6, amp=0.12, M=Mo)
        bc.swag(a, b, -0.18, 4.5, 0.4, "velvet_pink", M=Mo, depth=0.15, band=0.25)
    for x in posts:
        nk.cyl(0.08, 4.8, W(x, 11.75, 0), "gold", seg=8)
        ico(W(x, 11.75, 4.95), 0.17, "gold")
    tube([(-12, 11.75, 4.52), (12, 11.75, 4.52)], 0.05, "gold", sides=6)
    cbox(0, 11.8, 24.2, 0.5)
    # gallery of last night's applause
    for x, art in ((-4.0, "poster_luna"), (4.0, "poster_argent")):
        nk.billboard(art, W(x, 11.45, 2.35), wy(0), 1.9, 2.7)
        lamps([(x - 1.0, 11.35, 3.9), (x + 1.0, 11.35, 3.9)], 0.3, 0.055)
    for x in (-2.0, 0.0, 2.0):
        nk.lathe([(0.18, 0), (0.1, 0.2), (0.26, 0.6), (0.2, 0.62)], W(x, 11.1, 0), "gold", seg=8)
        bc.bush(W(x, 11.1, 0.7), 0.34, n=26, mats=("velvet_red", "blossom_pink", "leaf"), size=0.11)
        ccirc(x, 11.1, 0.35)
    sign("LAST NIGHT'S APPLAUSE REFUSED TO LEAVE", 0, 11.4, 3.55, 0, 3.8, 0.55, style="gold")
    # the switch
    nk.cyl(0.06, 1.1, W(11.3, 11.0, 0), "gold", seg=8)
    box((0.55, 0.16, 0.6), 11.3, 11.0, 1.05, "gold", bevel=0.03)
    tube([(11.3, 10.9, 1.3), (11.3, 10.68, 1.52)], 0.035, "chrome")
    ico(W(11.3, 10.66, 1.54), 0.08, "candy_red")
    sign("NO APPLAUSE. HUSH TOOK THE SOLO.", 11.3, 10.85, 2.0, 0, 1.6, 0.42, style="gold")
    ccirc(11.3, 11.0, 0.35)
    # entrance frames at both ends
    for s in (-1, 1):
        x = s * 12.4
        for y in (6.75, 11.7):
            nk.cyl(0.14, 4.0, W(x, y, 0), "gold", seg=8)
            ico(W(x, y, 4.15), 0.2, "window_warm")
            ccirc(x, y, 0.2)
        M = LF(x, 9.22, 0, s * PI / 2)
        arch_band(2.47, 3.9, 0.8, 0.2, 0.2, "gold", M, seg=14)
        box((0.14, 3.4, 0.7), x, 9.22, 4.65, "velvet_red")
        sign("Curtain Walk", x + s * 0.1, 9.22, 5.0, s * PI / 2, 3.2, 0.65, sub="the rope is velvet. backstage beckons.")
        lights_on([M @ V(2.45 * math.cos(PI * i / 24), -0.14, 3.9 + 0.78 * math.sin(PI * i / 24)) for i in range(25)], 0.36)
        bc.swag(-2.4, -0.9, 0.0, 4.0, 0.6, "velvet_red", M=M, depth=0.12)
        bc.swag(0.9, 2.4, 0.0, 4.0, 0.6, "velvet_red", M=M, depth=0.12)
    for x in (-9.0, -3.0, 3.0, 9.0):
        lamps(catenary((x - 3, 6.6, 4.9), (x + 3, 11.7, 4.8), 0.7, 12), 0.45)
        lamps(catenary((x - 3, 11.7, 4.8), (x + 3, 6.6, 4.9), 0.7, 12), 0.45)
    nk.mark("PHOTO", "revue_mirrors", W(-2.0, 9.6, 0), wy(0))


# ------------------------------------------------------------------ marquee

def neon_dancer(M, y):
    """A gowned dancer mid-twirl: dark silhouette edged in neon, with a gold fan."""
    body = [(-1.4, 5.7), (-0.75, 5.98), (-0.25, 5.68), (0.4, 6.0), (0.85, 5.9), (1.38, 6.25), (0.8, 6.75), (0.4, 7.35),
            (0.18, 7.75), (0.36, 8.25), (0.72, 8.85), (1.02, 9.68), (0.86, 9.76), (0.52, 9.05), (0.14, 8.58),
            (-0.04, 8.74), (-0.22, 8.58), (-0.72, 8.28), (-1.2, 8.58), (-1.28, 8.42), (-0.78, 7.98), (-0.34, 8.14),
            (-0.16, 7.72), (-0.5, 7.1), (-1.1, 6.35)]
    slab(body, y - 0.03, y + 0.1, "black", M)
    nk.tube([M @ V(x, y - 0.06, z) for x, z in body], 0.055, "neon_pink", sides=5, closed=True)
    for cx, cz, r in ((0.0, 9.05, 0.3), (0.27, 9.34, 0.19)):
        circ = [(cx + r * math.cos(i / 16 * TAU), cz + r * math.sin(i / 16 * TAU)) for i in range(16)]
        slab(circ, y - 0.04 - r * 0.05, y + 0.1, "black", M)
        nk.tube([M @ V(x, y - 0.07, z) for x, z in circ], 0.04, "neon_pink", sides=4, closed=True)
    for line in ([(-0.15, 7.7), (0.18, 7.75)], [(0.0, 7.7), (-0.35, 6.7), (-0.75, 6.0)], [(0.08, 7.7), (0.25, 6.8), (0.4, 6.0)]):
        nk.tube([M @ V(x, y - 0.07, z) for x, z in line], 0.035, "neon_violet", sides=4)
    tips = []
    for k in range(7):
        a = 0.3 + k * 0.4
        tips.append((-1.24 - 0.8 * math.cos(a), 8.52 + 0.8 * math.sin(a)))
        nk.tube([M @ V(-1.24, y - 0.08, 8.52), M @ V(tips[-1][0], y - 0.08, tips[-1][1])], 0.028, "neon_gold", sides=4)
    nk.tube([M @ V(x, y - 0.08, z) for x, z in tips], 0.035, "neon_gold", sides=4)


def marquee():
    nk.mat_def("revue_marquee", "#8c1457", 0.45, 0.2, "#c4156f", 0.35)
    y = -54.0
    M = LF(0, y)
    for s in (-1, 1):
        x = s * 8.2
        box((2.6, 2.3, 0.7), x, y, 0, "marble_dark", bevel=0.12)
        box((2.2, 1.9, 4.6), x, y, 0.7, "marble", bevel=0.08)
        box((2.6, 2.3, 0.3), x, y, 5.3, "gold", bevel=0.08)
        for yy in (-0.98, 0.98):
            for dx in (-0.92, 0.92):
                nk.cyl(0.1, 4.6, W(x + dx, y + yy, 0.7), "gold", seg=8)
            lamps([(x - 1.08, y + yy * 1.02, 0.8), (x - 1.08, y + yy * 1.02, 5.2)], 0.36)
            lamps([(x + 1.08, y + yy * 1.02, 0.8), (x + 1.08, y + yy * 1.02, 5.2)], 0.36)
        # lantern spire above each pillar
        nk.cyl(0.85, 5.4, W(x + s * 1.35, y, 5.6), "velvet_red", seg=12)
        for z in (5.6, 8.2, 11.0):
            nk.torus(0.9, 0.12, W(x + s * 1.35, y, z), "gold", seg=16, sides=5)
        for k in range(6):
            a = k / 6 * TAU
            lamps([(x + s * 1.35 + 0.9 * math.cos(a), y + 0.9 * math.sin(a), 5.8),
                   (x + s * 1.35 + 0.9 * math.cos(a), y + 0.9 * math.sin(a), 10.9)], 0.42)
        nk.lathe([(1.0, 0), (0.9, 0.7), (0.35, 1.4), (0.12, 2.1), (0.3, 2.45), (0.03, 3.6)], W(x + s * 1.35, y, 11.0),
                 "gold", seg=12)
        ico(W(x + s * 1.35, y, 14.8), 0.3, "neon_pink")
        cbox(x, y, 2.65, 2.35)
    shape = [(-9.2, 5.4), (9.2, 5.4), (9.7, 6.2), (9.7, 9.6), (9.0, 10.5), (6.0, 10.7), (4.8, 11.6), (2.6, 12.3),
             (0, 12.5), (-2.6, 12.3), (-4.8, 11.6), (-6.0, 10.7), (-9.0, 10.5), (-9.7, 9.6), (-9.7, 6.2)]
    slab(shape, -0.45, 0.45, "revue_marquee", M)
    closed = shape + shape[:1]
    for yy in (-0.5, 0.5):
        tube([(a, y + yy, b) for a, b in shape], 0.17, "gold", sides=6, closed=True)
        for k, mat in ((0.955, "bulb"), (0.885, "bulb")):
            lamps([(a * k, y + yy * 1.22, 8.5 + (b - 8.5) * k) for a, b in closed], 0.42, 0.11 if k > 0.9 else 0.075, mat)
        tube([(a * 0.83, y + yy * 1.05, 8.5 + (b - 8.5) * 0.8) for a, b in shape], 0.07, "neon_pink", sides=5, closed=True)
    # name boards, both faces
    for s, ly in ((-1, 0.0), (1, PI)):
        box((11.0, 0.1, 3.4), 0, y + s * 0.5, 6.55, "velvet_red")
        tube([(a, y + s * 0.58, b) for a, b in ((-5.5, 6.55), (5.5, 6.55), (5.5, 9.95), (-5.5, 9.95))], 0.09, "gold",
             sides=5, closed=True)
        lamps([(-5.5, y + s * 0.66, 6.4), (5.5, y + s * 0.66, 6.4)], 0.34, 0.07)
    sign("The Velvet Revue", 0, y - 0.62, 8.25, 0, 10.6, 3.2, sub="open-air cabaret · whenever twilight shows off")
    sign("LOVE THE SHOW, GO HOME ALONE, ROLL CREDITS.", 0, y + 0.62, 8.25, PI, 10.4, 1.6)
    bc.crown(0, 10.45, 1.7, LF(0, y - 0.62), gem="neon_pink")
    for x in (-3.1, 3.1):
        nk.tube(bc.heart(x, 10.7, 0.5, LF(0, y - 0.62)), 0.07, "neon_pink", sides=5)
    neon_dancer(LF(7.55, 0), y - 0.62)
    neon_dancer(LF(-7.55, 0) @ Matrix.Scale(-1, 4, V(1, 0, 0)), y - 0.62)
    # scalloped bulbs under the board
    for i in range(10):
        a, b = -7.0 + i * 1.4, -7.0 + (i + 1) * 1.4
        lamps(catenary((a, y - 0.4, 5.35), (b, y - 0.4, 5.35), 0.38, 8), 0.3, 0.055)
        bc.swag(a, b, -0.1, 5.4, 0.35, "velvet_red", M=M, depth=0.12, band=0.3)
    for k in range(9):
        a = PI * (0.12 + 0.76 * k / 8)
        loft([(2.2 * math.cos(a), 0.3, 12.0 + 0.9 * math.sin(a)), (4.6 * math.cos(a), 0.3, 12.0 + 3.2 * math.sin(a))],
             [0.1, 0.01], "gold", sides=4, M=M, caps=False)
        ico(M @ V(4.7 * math.cos(a), 0.3, 12.0 + 3.27 * math.sin(a)), 0.15, "bulb")
    # posters on the pillars
    nk.billboard("poster_princess", W(-8.2, y - 1.12, 2.9), wy(0), 1.65, 2.6)
    sign("PHONES SIT. THE BALLAD STANDS.", 8.2, y - 1.08, 3.4, 0, 1.75, 1.1, sub="EYES GO WHERE YOU SEND THEM.")
    nk.tube(bc.heart(0, 1.8, 0.55, LF(8.2, y - 1.1)), 0.06, "neon_pink", sides=5)


def arrival_arch():
    y = -90.0
    for s in (-1, 1):
        p = W(s * 4.7, y)
        nk.box((0.7, 0.7, 0.6), p, "marble_dark", yaw=wy(), bevel=0.08)
        nk.cyl(0.18, 4.6, p + V(0, 0, 0.6), "gold", seg=10)
        ico(p + V(0, 0, 5.5), 0.32, "window_warm")
        nk.collider_circle(p.x, p.y, 0.45)
    M = LF(0, y)
    for hs, rise in ((4.7, 2.0), (4.35, 1.65)):
        tube([(hs * math.cos(PI * i / 28), y, 5.0 + rise * math.sin(PI * i / 28)) for i in range(29)], 0.09, "gold", sides=6)
    lamps([(4.52 * math.cos(PI * i / 40), y - 0.1, 5.0 + 1.82 * math.sin(PI * i / 40)) for i in range(41)], 0.4)
    bc.garland(W(-4.7, y, 5.2), W(0, y, 7.1), 0.5, mats=("wisteria", "blossom_pink", "leaf"), per_m=11)
    bc.garland(W(0, y, 7.1), W(4.7, y, 5.2), 0.5, mats=("wisteria", "blossom_pink", "leaf"), per_m=11)
    box((4.6, 0.16, 1.0), 0, y, 5.0, "velvet_red")
    tube([(a, y - 0.1, b) for a, b in ((-2.3, 5.0), (2.3, 5.0), (2.3, 6.0), (-2.3, 6.0))], 0.05, "gold", closed=True)
    sign("The Velvet Revue", 0, y - 0.12, 5.5, 0, 4.4, 0.9, sub="Marci's house · for actual adults")
    sign("Later encore, better entrance.", 0, y + 0.12, 5.5, PI, 4.4, 0.9, sub="mind the ring road. it leads.")
    bc.crown(0, 7.2, 0.9, M, gem="neon_pink")


# ------------------------------------------------------------------ foyer, avenue, dressing

def board(x, y, ly, text, sub="", w=3.0):
    p = W(x, y)
    bc.board(p.x, p.y, wy(ly), text, sub, w=w, style="marquee", back="velvet_red")


def terrace(names, wall_x, y0, ly):
    """LanternTown houses side by side along the line x = wall_x, from y0 toward +y."""
    y = y0
    for n in names:
        w = bc.lt_size(n)[0]
        p = W(wall_x, y + w / 2)
        bc.lt_house(n, p.x, p.y, wy(ly))
        y += w


def foyer():
    # the theatre district: LanternTown terraces. Wig & Crown and Encore Perfume trade from two of them.
    terrace(("townhouse_blue", "shop_tailor_harlequin", "townhouse_rose"), -14.2, -50.8, PI / 2)
    terrace(("townhouse_blue", "townhouse_rose", "townhouse_blue"), 14.2, -50.8, -PI / 2)
    p = W(-14.2, -41.2)
    bc.dress_shop("wig_crown", "Wig & Crown", p.x, p.y, wy(PI / 2), "wigs", accent="velvet_pink", style="marquee",
                  sub="tools for a louder close-up", counters=((-1.1, 2.4),), awning=False, sign_z=3.7,
                  sign_w=4.6, sign_out=0.5)
    p = W(14.2, -42.5)
    bc.dress_shop("encore_perfume", "Encore Perfume", p.x, p.y, wy(-PI / 2), "bottles", accent="velvet_purple",
                  style="marquee", sub="Overture · Intermission · Taxi home", counters=((-1.0, 1.9),), sign_z=3.75,
                  sign_w=3.4, sign_out=0.45)
    for s in (-1, 1):   # ten LanternTown placements in all, to keep the zone near 1M instanced triangles
        terrace(("house_stone_grand",), s * 23.8, -16.5, -s * PI / 2)
        terrace(("townhouse_blue",), s * 14.0, -65.0, -s * PI / 2)
    for kind, name, x, y, ly, g, c1, sub in (
            ("powder_sweet", "Powder Sweet", -13.2, -30.5, PI / 2, "macarons", "velvet_pink", "rose puffs dueling bubbly sorbet"),
            ("orange_peel", "Orange Peel Bar", 13.2, -30.5, -PI / 2, "peel", "velvet_red", "zero-proof spritz. the tea notes it."),
            ("stage_door", "Stage Door Supper", 21.4, 3.0, -PI / 2, "cups", "velvet_purple", "salmon blin, cider, both stone sober.")):
        p = W(x, y)
        bc.stall(kind, name, p.x, p.y, wy(ly), g, c1=c1, style="marquee", sub=sub)
    # cafe terrace
    for x, y in ((-11.2, -48.8), (11.2, -48.8), (-17.2, -31.0), (17.2, -31.5)):
        prop("cafe_table", x, y, 0, r=0.55)
        for k in range(3):
            a = k * TAU / 3 + x
            p = W(x + 0.95 * math.cos(a), y + 0.95 * math.sin(a))
            bc.gilt_chair(frame(p, wy(a - PI / 2)), "velvet_pink")
            nk.collider_circle(p.x, p.y, 0.3)
    for x, y in ((-9.8, -35.5), (9.8, -35.5), (-9.8, -45.5), (9.8, -45.5)):
        prop("lamp_double", x, y, 0, r=0.3)
    for x, y in ((-10.0, -51.5), (10.0, -51.5), (-10.2, -26.0), (10.2, -26.0), (-14.5, -22.0), (14.5, -22.0),
                 (-14.2, 3.6), (14.2, 3.6)):
        p = W(x, y)
        bc.urn_tree(p.x, p.y, 1.1, mats=("leaf", "blossom_pink", "velvet_pink"))
    for s in (-1, 1):
        for x, y, nm in ((21.2, -22.0, "tree_blossom"),
                         (21.0, -12.0, "tree_wisteria"), (21.5, 13.5, "tree_blossom"), (11.0, 15.5, "tree_wisteria")):
            prop(nm, s * x, y, rng.uniform(0, TAU), r=0.5)
        prop("tree_blossom", s * 4.0, 15.8, rng.uniform(0, TAU), r=0.5)
        for y in (-17.5, -4.0):
            prop("lamp", s * 15.9, y, 0, r=0.3)
        for y in (-12.0, 6.5):
            if not (s > 0 and y > 0):
                prop("bench", s * 20.3, y, -s * PI / 2)
                cbox(s * 20.3, y, 1.9, 0.7, PI / 2)
    # hedged back boundary
    for i in range(-8, 9):
        prop("hedge", i * 2.4, 17.6, 0)
    cbox(0, 17.6, 40.5, 0.9)
    board(-8.0, -26.5, 0.35, "OVATIONS ARE A STANDING SPORT.", "THE SEATS HAVE SEEN WORSE LOVE.")
    board(8.0, -26.5, -0.35, "THE GLOVE IS WHERE BLOWN KISSES RETIRE.")
    board(-11.5, -52.4, 0.3, "COSTUME GOWN. NOT A HANDHOLD.", "FROM THE AISLE, THE GOWN IMPROVES.")
    # foyer festoons
    for y in (-30.0, -42.0):
        for s in (-1, 1):
            nk.cyl(0.09, 7.0, W(s * 8.6, y - 5.8, 0), "gold", seg=8)
            ico(W(s * 8.6, y - 5.8, 7.1), 0.18, "gold")
            ccirc(s * 8.6, y - 5.8, 0.2)
    for a, b in (((-8.6, -47.8), (8.6, -35.8)), ((8.6, -47.8), (-8.6, -35.8))):
        lamps(catenary((a[0], a[1], 7.0), (b[0], b[1], 7.0), 1.4, 30), 0.55)
    for s in (-1, 1):
        lamps(catenary((s * 8.6, -47.8, 7.0), (s * 8.6, -35.8, 7.0), 1.0, 20), 0.55)
        bc.garland(W(s * 8.6, -47.8, 6.8), W(s * 8.6, -35.8, 6.8), 1.5, mats=("wisteria", "blossom_pink", "leaf"), per_m=7)


def avenue():
    for s in (-1, 1):
        for y in (-60.0, -66.0, -80.0, -86.5):
            prop("lamp_double", s * 8.1, y, 0, r=0.3)
        for y in (-63.0, -77.0):
            prop("banner", s * 8.3, y, 0, r=0.25)
        for y, nm in ((-59.0, "tree_blossom"), (-70.5, "tree_wisteria"), (-82.5, "tree_blossom")):
            prop(nm, s * 10.4, y, rng.uniform(0, TAU), r=0.5)
        for y in (-68.5, -74.5):
            p = W(s * 9.8, y)
            bc.urn_tree(p.x, p.y, 1.0, mats=("leaf", "velvet_pink", "cloth_white"))
        for a, b in ((-57.5, -63.5), (-80.5, -86.5)):
            for y in (a, (a + b) / 2, b):
                prop("rope_post", s * 3.2, y, 0, r=0.15)
            for y0, y1 in ((a, (a + b) / 2), ((a + b) / 2, b)):
                nk.tube(catenary(W(s * 3.2, y0, 0.95), W(s * 3.2, y1, 0.95), 0.2, 8), 0.04, "velvet_red", sides=5)
            cbox(s * 3.2, (a + b) / 2, 0.15, a - b)
    for y in (-63.0, -77.0):
        lamps(catenary((-8.3, y, 5.4), (8.3, y, 5.4), 0.7, 26), 0.55)
    # poster hoarding
    x, y, ly = -11.6, -66.0, PI / 2 - 0.35
    M = LF(x, y, 0, ly)
    nk.billboard("zone_revue", M @ V(0, -0.1, 2.9), wy(ly), 4.2, 2.6)
    nk.box((4.6, 0.14, 3.0), M @ V(0, 0.04, 1.4), "velvet_purple", yaw=wy(ly))
    nk.tube([M @ V(a, -0.1, b) for a, b in ((-2.35, 1.4), (2.35, 1.4), (2.35, 4.4), (-2.35, 4.4))], 0.09, "gold",
            sides=5, closed=True)
    lights_on([M @ V(-2.35, -0.16, 4.6), M @ V(2.35, -0.16, 4.6)], 0.34, 0.07)
    for s in (-1, 1):
        nk.cyl(0.09, 1.5, M @ V(s * 1.9, 0.04, 0), "gold", seg=6)
    cbox(x, y, 4.7, 0.35, ly)
    board(-10.6, -76.8, 0.45, "Tonight: One More Bow returns", "you bought the look. that's plenty.", w=2.6)


def build():
    nk.reset()
    paving()
    stage()
    rigs()
    auditorium()
    backstage()
    marquee()
    arrival_arch()
    foyer()
    avenue()
    for s in (-1, 1):
        p = W(s * 14.2, -0.8)
        bc.pavilion(p.x, p.y, 2.0, 9.6, roof="roof_red")
        nk.collider_circle(p.x, p.y, 2.25)
        bc.adults_banner(W(s * 11.2, -52.0).x, W(s * 11.2, -52.0).y, wy(-s * 0.3), h=6.8, cloth="velvet_purple",
                         text="The Velvet Revue", sub="Adults Only")

    nk.mark("MASCOT", "princess", (PRINCESS[0], PRINCESS[1], 0), 0.85, zone="revue")
    p = W(5.8, -57.8)
    bc.lectern("revue", p.x, p.y, wy(0.3))
    nk.mark("PHOTO", "revue_marquee", W(-0.8, -64.5, 0), wy(PI))
    nk.mark("PHOTO", "revue_stage", W(3.8, -7.2, 0), wy(PI))

    for x, y, z, col, i, r in ((0, -57, 7.5, "#ff5fb0", 1.8, 18), (0, -50, 5, "#ffc477", 1.0, 14),
                               (-6.5, -6.5, 3.2, "#ffd7a0", 1.4, 12), (6.5, -6.5, 3.2, "#ffd7a0", 1.4, 12),
                               (0, -4.5, 8.5, "#ff9ad0", 2.2, 18), (0, 3.6, 6.5, "#9d6cff", 1.2, 12),
                               (0, -17, 7, "#ffc477", 1.2, 18), (0, 9.2, 3.6, "#ffcf8a", 1.2, 12),
                               (-13, -40, 4.5, "#ff9ad0", 1.1, 14), (13, -40, 4.5, "#b98aff", 1.1, 14),
                               (0, -33, 6, "#ffc477", 1.0, 16), (0, -88, 5.5, "#ff7ac0", 1.0, 14),
                               (0, -73, 5, "#ffc9e0", 0.9, 14), (-15, -6, 4, "#ff6aa8", 0.8, 10),
                               (18.5, 3, 3.5, "#ffc477", 0.8, 10)):
        nk.light(W(x, y, z), col, i, r)
    for x, y, z in ((0, -53.5, 11), (0, -1, 4), (0, -90, 6)):
        nk.emitter("sparkle", W(x, y, z))
    for x in (-6.0, 6.0):
        nk.emitter("mist", W(x, -4.6, ST + 0.1))
    for x, y, z in ((0, -70, 6), (0, -42, 6), (0, 0, 8)):
        nk.emitter("petals", W(x, y, z))
    for x, y in ((-18, 12), (18, 14), (-17, -16)):
        nk.emitter("fireflies", W(x, y, 1.6))

    def lane(i, pts):
        nk.path(f"lane_revue_{i}", [tuple(W(x, y)) for x, y in pts], closed=True)
    lane(1, ((1.0, -89.0), (-1.4, -80), (-1.6, -66), (-0.8, -54), (4.0, -47), (7.2, -39), (6.6, -28.5), (0, -27.0),
             (-6.6, -28.5), (-7.2, -40), (-5.8, -52), (-5.8, -60), (-5.9, -73), (-5.6, -84), (-2.4, -89.6)))
    lane(2, ((0, -23.0), (0, -14), (0, -8.0), (3.6, -6.9), (7.6, -6.1), (10.3, -7.2), (10.7, -12), (10.7, -20),
             (9.4, -22.6), (4.0, -22.6)))
    lane(3, ((-17.6, -26.8), (-18, -14), (-18, -1), (-17.4, 7.4), (-14, 9.4), (-10, 9.4), (0, 9.4), (10, 9.3), (14, 9.2),
             (17.4, 7.2), (18, 0), (18, -14), (17.6, -26.4), (11.0, -28.2), (6.0, -28.9), (0, -28.9), (-6.0, -28.9), (-11.0, -28.2)))


def L3(x, y, z):
    return tuple(W(x, y, z))


VIEWS = [
    (L3(0, -27.0, 6.0), L3(0, 0, 6.2)),
    (L3(-3, -86, 6.5), L3(0.5, -52, 6.5)),
    (L3(30, -78, 42), L3(0, -24, 0)),
    (L3(12.0, 9.0, 3.4), L3(-3, 8.6, 1.6)),
    (L3(8, -52, 6), L3(-6, -24, 3)),
    (L3(6, -52, 5.5), L3(-15, -40, 4)),
    (L3(-6, -49, 5.0), L3(15, -41, 4)),
    (L3(7.5, -11, 3.0), L3(-3, 0, 3.6)),
]

if __name__ == "__main__":
    build()
    bc.finish("revue", VIEWS)
