"""
models.py — one builder per Nordic asset (bare id → builder).

Each builder returns (Model, ss). `ss` is the supersample/downsample factor;
None lets build.py pick it so the PNG lands at the same width as the Aegean
twin. Every model mirrors its Aegean counterpart's COMPOSITION (orientation,
slab or no slab, overall proportions) so it lands at the same in-game size —
the loader scales by the slab's widest row, or by image width for slab-less
props. Visible faces: +x (screen right), +y (screen left), top.
"""

from __future__ import annotations

import math

import numpy as np

from kit import *  # noqa: F401,F403
from voxel import Model

MODELS = {}


def model(name):
    def deco(fn):
        MODELS[name] = fn
        return fn
    return deco


# ═══════════════════════════ shared details ══════════════════════════════
def snow_top(m, zmin=0, keep=1.0, seed=3, skip=()):
    """Turn the top voxel of every column at/above zmin into snow."""
    rng = np.random.default_rng(seed)
    X, Y, Z = m.g.shape
    skip_ids = {m._ids[s.name] for s in skip if s.name in m._ids}
    sid = m.mat(SNOW)
    for x in range(X):
        for y in range(Y):
            col = np.nonzero(m.g[x, y])[0]
            if col.size == 0:
                continue
            z = col[-1]
            if z >= zmin and m.g[x, y, z] not in skip_ids and rng.random() < keep:
                m.g[x, y, z] = sid


def moss_top(m, zmin=0, keep=0.5, seed=5):
    rng = np.random.default_rng(seed)
    X, Y, Z = m.g.shape
    a, b = m.mat(MOSS), m.mat(MOSS2)
    for x in range(X):
        for y in range(Y):
            col = np.nonzero(m.g[x, y])[0]
            if col.size and col[-1] >= zmin:
                # patchy: correlated in 2×2 blocks
                r = np.random.default_rng(seed + (x // 2) * 31 + (y // 2) * 17).random()
                if r < keep:
                    m.g[x, y, col[-1]] = a if rng.random() < 0.6 else b
                    if col.size > 1 and r < keep * 0.5 and col[-1] - 1 >= 0:
                        # drip moss down the visible side a little
                        pass


def lantern(m, x, y, z, s=4, cap=COBALT, lit=True):
    """Iron-framed lantern s×s×(s+1) with a pyramid cap. Returns top z."""
    h = s + 1
    m.box(x, y, z, x + s, y + s, z + 1, IRON)
    m.box(x, y, z + 1, x + s, y + s, z + h - 1, FLAME if lit else GLASS)
    for cx in (x, x + s - 1):
        for cy in (y, y + s - 1):
            m.box(cx, cy, z + 1, cx + 1, cy + 1, z + h - 1, IRON)
    m.box(x - 1, y - 1, z + h - 1, x + s + 1, y + s + 1, z + h, cap)
    m.box(x, y, z + h, x + s, y + s, z + h + 1, cap)
    m.box(x + 1, y + 1, z + h + 1, x + s - 1, y + s - 1, z + h + 2, cap)
    m.box(x + s // 2 - (1 if s % 2 == 0 else 0), y + s // 2 - (1 if s % 2 == 0 else 0),
          z + h + 2, x + s // 2 + 1, y + s // 2 + 1, z + h + 3, IRON)
    return z + h + 3


def fir(m, cx, cy, z0, r=3, h=9, snow=True):  # noqa: C901
    """Little stepped fir tree centred on (cx, cy)."""
    m.box(cx, cy, z0, cx + 1, cy + 1, z0 + 2, WOOD_DK)
    z = z0 + 1
    tiers = max(2, h // 3)
    for t in range(tiers):
        rr = max(0, r - t)
        for dz in range(3 if t < tiers - 1 else 2):
            q = max(0, rr - (1 if dz == 2 else 0))
            m.box(cx - q, cy - q, z, cx + q + 1, cy + q + 1, z + 1, FIR if (dz + t) % 2 == 0 else FIR2)
            z += 1
    m.box(cx, cy, z, cx + 1, cy + 1, z + 1, SNOW if snow else FIR2)
    return z + 1


def fir_pot(m, x, y, z, small=False):
    """Wooden planter with a snowy fir. Footprint 4×4."""
    m.box(x, y, z, x + 4, y + 4, z + 3, WOOD)
    m.box(x, y, z + 2, x + 4, y + 4, z + 3, WOOD2)
    m.box(x + 1, y + 1, z + 3, x + 3, y + 3, z + 4, SOIL)
    fir(m, x + 1, y + 2, z + 3, r=1 if small else 2, h=6 if small else 8, snow=False)


def log_end(m, x, y, z, d, axis="y", bark=WOOD2, core=BIRCH):
    """A 2×2 log running `d` voxels along axis with a pale cut end on +side."""
    if axis == "y":
        m.box(x, y, z, x + 2, y + d, z + 2, bark)
        m.box(x, y + d - 1, z, x + 2, y + d, z + 2, core)
    else:
        m.box(x, y, z, x + d, y + 2, z + 2, bark)
        m.box(x + d - 1, y, z, x + d, y + 2, z + 2, core)


def granite(m, x0, y0, z0, x1, y1, z1, seed=0):
    """Irregular coursed granite blocks (dry-stone)."""
    tones = [STONE, STONE2, STONE_LT, STONE, STONE_DK]
    for z in range(z0, z1):
        off = ((z - z0) * 2 + seed) % 3
        for x in range(x0, x1):
            for y in range(y0, y1):
                k = ((x + y + off) // 3) * 7 + (z - z0) * 3 + seed
                m.put(x, y, z, tones[k % len(tones)])


def bucket(m, x, y, z, r=2.6, h=5, water=True):
    cx, cy = x + r, y + r
    cyl(m, cx, cy, z, z + h, r, WOOD, hollow=True, inner=None)
    cyl(m, cx, cy, z, z + 1, r, WOOD2)
    for bz in (z + 1, z + h - 2):
        cyl(m, cx, cy, bz, bz + 1, r + 0.35, IRON, hollow=True)
    if water:
        cyl(m, cx, cy, z, z + h - 1, r - 1.1, WATER)


# ═══════════════════════════ BUILDINGS ═══════════════════════════════════
@model("house")
def house():
    m = Model(24, 24, 40)
    slab(m, 0, 0, 24, 24)
    x0, y0, x1, y1 = 4, 4, 20, 19
    stone_plinth(m, x0, y0, x1, y1, 2)
    board_walls(m, x0, y0, x1, y1, 3, 14)
    window_y(m, 5, y1 - 1, 6)
    door_y(m, 13, y1 - 1, 3)
    window_x(m, x1 - 1, 6, 6)
    window_x(m, x1 - 1, 12, 6)
    top = gable_roof_x(m, x0, y0, x1, y1, 14, over=1)
    chimney(m, 7, 7, 14, top + 1)
    fir_pot(m, 6, 20, 2)
    log_end(m, 20, 7, 2, 3, axis="x")
    log_end(m, 20, 9, 2, 3, axis="x")
    log_end(m, 20, 8, 4, 3, axis="x")
    return m, None


@model("cube_house")
def cube_house():
    """A-frame cabin: the steep roof runs down to the plinth."""
    m = Model(24, 24, 40)
    slab(m, 0, 0, 24, 24)
    x0, y0, x1, y1 = 3, 4, 21, 20
    stone_plinth(m, x0, y0, x1, y1, 2)
    m.box(x0, y0, 3, x1, y1, 5, CREAM)
    top = gable_roof_x(m, x0, y0 + 1, x1, y1 - 1, 5, over=1, rise=2)
    # gable front (+x) : board face with big window + door
    gx = x1 - 1
    for y in range(y0, y1):
        for z in range(3, top):
            if m.get(gx, y, z) == m._ids["cream"]:
                m.put(gx, y, z, CREAM if y % 2 else CREAM2)
    window_x(m, gx, 9, 12, w=6, h=6, shutters=False, lit=True)
    door_x(m, gx, 10, 3, w=4, h=7)
    # porch deck
    m.box(x1, y0 + 2, 2, x1 + 2, y1 - 2, 3, WOOD)
    fir_pot(m, 3, 20, 2, small=True)
    return m, None


@model("two_story")
def two_story():
    m = Model(36, 36, 60)
    slab(m, 0, 0, 36, 36)
    x0, y0, x1, y1 = 5, 5, 30, 27
    stone_plinth(m, x0, y0, x1, y1, 2)
    board_walls(m, x0, y0, x1, y1, 3, 24)
    # floor band between storeys
    m.box(x0, y1 - 1, 13, x1, y1 + 1, 14, WHITE)
    m.box(x1 - 1, y0, 13, x1 + 1, y1, 14, WHITE)
    for wx in (7, 14):
        window_y(m, wx, y1 - 1, 15)
    window_y(m, 22, y1 - 1, 15)
    window_y(m, 7, y1 - 1, 5)
    door_y(m, 16, y1 - 1, 3)
    window_y(m, 23, y1 - 1, 5)
    for wy in (8, 16):
        window_x(m, x1 - 1, wy, 5)
        window_x(m, x1 - 1, wy, 15)
    # balcony over the door
    m.box(13, y1, 13, 24, y1 + 4, 14, WOOD)
    for bx in range(13, 24, 2):
        m.box(bx, y1 + 3, 14, bx + 1, y1 + 4, 17, COBALT)
    m.box(13, y1 + 3, 17, 24, y1 + 4, 18, WHITE)
    m.box(13, y1, 14, 14, y1 + 4, 18, WHITE)
    m.box(23, y1, 14, 24, y1 + 4, 18, WHITE)
    top = gable_roof_x(m, x0, y0, x1, y1, 24, over=1)
    # dormer on the visible slope
    m.box(15, y1 - 4, 25, 22, y1 + 1, 31, CREAM)
    window_y(m, 16, y1, 26, w=5, h=5, shutters=False)
    gable_roof_y(m, 15, y1 - 6, 22, y1 + 1, 31, over=1)
    chimney(m, 9, 9, 24, top + 2)
    fir_pot(m, 4, 30, 2)
    fir_pot(m, 31, 8, 2, small=True)
    return m, None


@model("terrace_house")
def terrace_house():
    """Bryggen-style row of three narrow gabled houses facing +y (left)."""
    m = Model(36, 24, 48)
    slab(m, 0, 0, 36, 24)
    y0, y1 = 3, 19
    units = [(3, 13, 22, CREAM, CREAM2), (13, 23, 18, WHITE, CREAM), (23, 33, 24, CREAM, CREAM2)]
    for i, (x0, x1, h, a, b) in enumerate(units):
        stone_plinth(m, x0, y0, x1, y1, 2)
        board_walls(m, x0, y0, x1, y1, 3, h, a=a, b=b)
        gable_roof_y(m, x0, y0, x1, y1, h, over=1)
        # loft hatch in the gable
        m.box(x0 + 4, y1 - 1, h + 1, x0 + 6, y1, h + 3, NAVY)
        window_y(m, x0 + 3, y1 - 1, h - 7, w=4, h=5, shutters=False)
        if i == 1:
            door_y(m, x0 + 3, y1 - 1, 3, w=4, h=7)
        else:
            window_y(m, x0 + 3, y1 - 1, 5, w=4, h=5, shutters=False)
            m.box(x0 + 2, y1, 4, x0 + 8, y1 + 1, 5, COBALT)  # window box
    window_x(m, 32, 6, 6)
    window_x(m, 32, 12, 6)
    window_x(m, 32, 7, 15, w=5, h=5, shutters=False)
    fir_pot(m, 31, 19, 2, small=True)
    return m, None


@model("pergola_house")
def pergola_house():
    """House with a covered timber porch on the visible corner."""
    m = Model(36, 36, 50)
    slab(m, 0, 0, 36, 36)
    x0, y0, x1, y1 = 4, 4, 24, 24
    stone_plinth(m, x0, y0, x1, y1, 2)
    board_walls(m, x0, y0, x1, y1, 3, 16)
    window_y(m, 6, y1 - 1, 6)
    door_y(m, 14, y1 - 1, 3)
    window_x(m, x1 - 1, 7, 6)
    window_x(m, x1 - 1, 15, 6)
    top = gable_roof_y(m, x0, y0, x1, y1, 16, over=1)
    chimney(m, 16, 8, 16, top + 1)
    # porch: deck + posts + lean-to roof wrapping the front corner
    m.box(x0, y1, 2, x1 + 7, y1 + 7, 3, WOOD)
    m.box(x1, y0 + 2, 2, x1 + 7, y1, 3, WOOD)
    for (px, py) in [(x0 + 1, y1 + 5), (x0 + 10, y1 + 5), (x1 + 5, y1 + 5), (x1 + 5, y0 + 9), (x1 + 5, y0 + 2)]:
        m.box(px, py, 3, px + 2, py + 2, 12, WOOD_DK)
    # roof slats (pergola) with cobalt cloth strips
    for i in range(x0, x1 + 7, 3):
        m.box(i, y1, 12, i + 1, y1 + 7, 13, WOOD2)
    for j in range(y0 + 2, y1 + 7, 3):
        m.box(x1, j, 12, x1 + 7, j + 1, 13, WOOD2)
    m.box(x0, y1 + 5, 12, x1 + 7, y1 + 7, 13, WOOD)
    m.box(x1 + 5, y0 + 2, 12, x1 + 7, y1 + 7, 13, WOOD)
    m.box(x0, y1 + 1, 13, x1 + 7, y1 + 3, 14, COBALT)
    m.box(x1 + 1, y0 + 2, 13, x1 + 3, y1 + 3, 14, COBALT)
    # bench + firewood under the porch
    m.box(x1 + 1, y0 + 4, 3, x1 + 3, y0 + 12, 5, COBALT2)
    for k in range(3):
        log_end(m, x0 + 3 + k * 2, y1 + 1, 3, 3)
    log_end(m, x0 + 4, y1 + 1, 5, 3)
    fir_pot(m, 30, 30, 2, small=True)
    return m, None


@model("villa")
def villa():
    """Manor: L-shaped two-storey house with a corner tower."""
    m = Model(48, 48, 70)
    slab(m, 0, 0, 48, 48)
    # main wing (ridge along x)
    stone_plinth(m, 4, 4, 40, 22, 2)
    board_walls(m, 4, 4, 40, 22, 3, 22)
    gable_roof_x(m, 4, 4, 40, 22, 22, over=1)
    # side wing (ridge along y) towards the viewer
    stone_plinth(m, 24, 22, 40, 42, 2)
    board_walls(m, 24, 22, 40, 42, 3, 20)
    gable_roof_y(m, 24, 22, 40, 42, 20, over=1)
    m.box(4, 21, 12, 24, 23, 13, WHITE)
    m.box(39, 4, 12, 41, 42, 13, WHITE)
    for wx in (6, 12, 18):
        window_y(m, wx, 21, 4)
        window_y(m, wx, 21, 14)
    door_y(m, 29, 41, 3, w=5, h=8)
    window_y(m, 26, 41, 13, w=4, h=5, shutters=False)
    window_y(m, 34, 41, 13, w=4, h=5, shutters=False)
    for wy in (7, 14, 26, 34):
        window_x(m, 39, wy, 4)
        window_x(m, 39, wy, 13)
    # corner tower in the L
    stone_plinth(m, 10, 22, 18, 30, 2)
    board_walls(m, 10, 22, 18, 30, 3, 30, a=WHITE, b=CREAM)
    window_y(m, 12, 29, 22, w=4, h=5, shutters=False)
    window_x(m, 17, 24, 22, w=4, h=5, shutters=False)
    hip_spire(m, 13, 25, 30, 5, rise=2, tip=IRON)
    chimney(m, 30, 8, 22, 42)
    # garden: fence + firs on the open quarter
    for x in range(4, 23, 2):
        m.box(x, 44, 2, x + 1, 45, 6, WHITE)
    m.box(4, 44, 4, 23, 45, 5, COBALT)
    for y in range(31, 45, 2):
        m.box(22, y, 2, 23, y + 1, 6, WHITE)
    m.box(22, 31, 4, 23, 45, 5, COBALT)
    fir(m, 7, 38, 2, r=3, h=12)
    fir(m, 16, 37, 2, r=2, h=9)
    fir(m, 44, 10, 2, r=2, h=9)
    return m, None


@model("altar")
def altar():
    """Rune stone shrine on a stepped granite base, flanked by lanterns."""
    m = Model(24, 24, 46)
    slab(m, 0, 0, 24, 24)
    granite(m, 5, 5, 2, 19, 19, 4)
    granite(m, 7, 7, 4, 17, 17, 6, seed=2)
    # the stone: tall, slightly tapering, rounded top
    for z in range(6, 40):
        t = 0 if z < 31 else (1 if z < 36 else 2)
        m.box(9 + t, 10, z, 15 - t, 14, z + 1, STONE_LT if (z // 3) % 2 else STONE)
    # cobalt-painted runic band snaking down the +y face
    path = [(10, 33), (11, 32), (12, 31), (13, 30), (13, 29), (13, 28), (12, 27), (11, 26), (10, 25),
            (10, 24), (10, 23), (11, 22), (12, 21), (13, 20), (13, 19), (13, 18), (12, 17), (11, 16),
            (10, 15), (10, 14), (10, 13), (11, 12), (12, 11), (13, 10), (13, 9), (12, 8)]
    for (x, z) in path:
        m.put(x, 14, z, COBALT)
    for (x, z) in [(11, 21), (12, 16), (11, 11)]:
        m.put(x, 14, z, NAVY)
    for (y, z) in [(11, 24), (12, 21), (11, 18), (12, 15), (11, 12), (12, 9)]:
        m.put(15 - 0, y, z, COBALT)
    snow_top(m, zmin=38)
    for (lx, ly) in [(4, 18), (18, 4)]:
        m.box(lx, ly, 2, lx + 3, ly + 3, 4, STONE_DK)
        m.box(lx + 1, ly + 1, 4, lx + 2, ly + 2, 9, IRON)
        lantern(m, lx, ly, 9, s=3)
    fir_pot(m, 17, 18, 2, small=True)
    return m, None


@model("tower_chapel")
def tower_chapel():
    """Slim bell tower: white base, open belfry, steep cobalt spire."""
    m = Model(24, 24, 80)
    slab(m, 0, 0, 24, 24)
    x0, y0, x1, y1 = 6, 6, 18, 18
    stone_plinth(m, x0, y0, x1, y1, 2)
    board_walls(m, x0, y0, x1, y1, 3, 34, a=WHITE, b=CREAM)
    door_y(m, 10, y1 - 1, 3, w=4, h=8)
    window_y(m, 10, y1 - 1, 17, w=4, h=6, shutters=False)
    window_x(m, x1 - 1, 10, 17, w=4, h=6, shutters=False)
    # belfry: open arches with a bell
    m.box(x0, y0, 34, x1, y1, 35, WHITE)
    for (cx, cy) in [(x0, y0), (x1 - 2, y0), (x0, y1 - 2), (x1 - 2, y1 - 2)]:
        m.box(cx, cy, 35, cx + 2, cy + 2, 43, CREAM)
    m.box(10, 10, 36, 14, 14, 40, IRON_LT)
    m.box(11, 11, 40, 13, 13, 42, IRON)
    m.box(x0 - 1, y0 - 1, 43, x1 + 1, y1 + 1, 44, WHITE)
    top = hip_spire(m, 11, 11, 44, 6, rise=2, tip=IRON)
    m.box(10, 11, top - 2, 13, 12, top - 1, IRON)
    fir_pot(m, 2, 19, 2, small=True)
    fir_pot(m, 19, 2, 2, small=True)
    return m, None


@model("main_chapel")
def main_chapel():
    """White Nordic church: long nave with a west tower and tall spire."""
    m = Model(36, 36, 90)
    slab(m, 0, 0, 36, 36)
    # nave along y, towards the viewer
    x0, y0, x1, y1 = 12, 4, 26, 32
    stone_plinth(m, x0, y0, x1, y1, 2)
    board_walls(m, x0, y0, x1, y1, 3, 18, a=WHITE, b=CREAM)
    for wy in (8, 15, 22):
        window_x(m, x1 - 1, wy, 7, w=4, h=8, shutters=False)
    gable_roof_y(m, x0, y0, x1, y1, 18, over=1)
    # front gable: door + round-ish window
    door_y(m, 17, y1 - 1, 3, w=4, h=9)
    m.box(18, y1 - 1, 20, 20, y1, 24, GLASS)
    m.box(17, y1 - 1, 21, 21, y1, 23, GLASS)
    # tower at the back
    tx0, ty0, tx1, ty1 = 14, 2, 24, 12
    board_walls(m, tx0, ty0, tx1, ty1, 3, 34, a=WHITE, b=CREAM)
    window_x(m, tx1 - 1, 5, 25, w=4, h=6, shutters=False)
    m.box(tx0 - 1, ty0 - 1, 34, tx1 + 1, ty1 + 1, 35, WHITE)
    top = hip_spire(m, 18, 6, 35, 5, rise=3, tip=IRON)
    m.box(17, 6, top - 2, 20, 7, top - 1, IRON)
    # side porch
    m.box(x1, 24, 2, x1 + 4, 30, 10, WHITE)
    door_x(m, x1 + 3, 25, 3, w=4, h=6)
    gable_roof_y(m, x1, 24, x1 + 4, 30, 10, over=1)
    fir_pot(m, 4, 28, 2)
    fir_pot(m, 29, 4, 2, small=True)
    fir(m, 5, 8, 2, r=3, h=12)
    return m, None


@model("windmill")
def windmill():
    """Smock mill: stout tapered cream tower, cobalt cap, four lattice sails
    in the plane facing +x (screen right), like the Aegean mill's sails."""
    m = Model(34, 34, 64)
    slab(m, 0, 0, 26, 26)
    stone_plinth(m, 4, 4, 22, 22, 2, h=2)
    cx = cy = 13
    for z in range(4, 36):
        r = 8.6 - (z - 4) * 0.07
        cyl(m, cx, cy, z, z + 1, r, CREAM if z % 2 == 0 else CREAM2)
    for z in (13, 24):
        cyl(m, cx, cy, z, z + 1, 9.0 - (z - 4) * 0.07, WHITE)
    door_y(m, 11, 21, 4, w=4, h=7)
    window_y(m, 11, 20, 15, w=4, h=5, shutters=True)
    window_x(m, 20, 11, 26, w=4, h=5, shutters=False)
    for k, z in enumerate(range(36, 43)):
        cyl(m, cx, cy, z, z + 1, max(1.2, 7.4 - k * 1.0), COBALT if k % 2 == 0 else COBALT2)
    m.box(cx - 1, cy - 1, 43, cx + 1, cy + 1, 45, IRON)
    snow_top(m, zmin=40, skip=(IRON,))
    # windshaft out of the cap towards +x, sails in the plane x = 25..26
    hy, hz = cy, 37
    m.box(20, hy - 1, hz - 1, 27, hy + 1, hz + 1, WOOD_DK)
    for ang in (45, 135, 225, 315):
        a = math.radians(ang)
        dy, dz = math.cos(a), math.sin(a)
        ny, nz = -dz, dy                       # perpendicular, in-plane
        for t in np.arange(1.0, 21.0, 0.35):
            py, pz = hy + dy * t, hz + dz * t
            m.box(25, int(round(py)), int(round(pz)), 27, int(round(py)) + 1, int(round(pz)) + 1, WOOD_DK)
            if t < 5:
                continue
            for w in np.arange(0.6, 5.2, 0.35):
                qy, qz = py + ny * w, pz + nz * w
                frame = (int(t) % 4 == 0) or w > 4.6 or t > 20.2
                m.put(25, int(round(qy)), int(round(qz)), WHITE if frame else COBALT3)
    fir_pot(m, 2, 21, 2, small=True)
    return m, None


# ═══════════════════════════ WATER ═══════════════════════════════════════
def _water_strip(m, x0, y0, x1, y1, z0, z1):
    for x in range(x0, x1):
        for y in range(y0, y1):
            m.box(x, y, z0, x + 1, y + 1, z1, WATER2 if (x * 5 + y * 3) % 11 == 0 else WATER)


@model("small_bridge")
def small_bridge():
    """Timber footbridge over a channel, stone abutments, cobalt rails."""
    m = Model(48, 24, 30)
    slab(m, 0, 0, 12, 24, h=3)
    slab(m, 36, 0, 48, 24, h=3)
    granite(m, 12, 0, 0, 36, 24, 1)
    _water_strip(m, 12, 0, 36, 24, 1, 2)
    granite(m, 12, 0, 0, 36, 2, 3, seed=1)
    granite(m, 12, 22, 0, 36, 24, 3, seed=2)
    _water_strip(m, 12, 2, 36, 22, 1, 2)
    # arched deck along x
    for x in range(4, 44):
        t = (x - 24) / 20.0
        z = 3 + int(round(4.5 * (1 - t * t)))
        m.box(x, 7, z, x + 1, 17, z + 1, WOOD if x % 2 else WOOD2)
        m.box(x, 7, z - 1, x + 1, 17, z, WOOD_DK)
        if x % 5 == 4 or x in (4, 43):
            for y in (7, 16):
                m.box(x, y, z + 1, x + 1, y + 1, z + 6, WHITE)
                m.put(x, y, z + 6, SNOW)
        for y in (7, 16):
            m.box(x, y, z + 4, x + 1, y + 1, z + 5, COBALT)
            m.box(x, y, z + 2, x + 1, y + 1, z + 3, COBALT2)
    # piers in the water
    for px in (16, 30):
        for y in (8, 14):
            m.box(px, y, 1, px + 2, y + 2, 7, WOOD_DK)
    return m, None


@model("well")
def well():
    m = Model(20, 20, 44)
    cx = cy = 10
    cyl(m, cx, cy, 0, 9, 8.6, STONE, hollow=True)
    for z in range(0, 9):
        for x in range(20):
            for y in range(20):
                if m.g[x, y, z] and ((x + y + (z // 2) * 3) // 3) % 3 == 0:
                    m.g[x, y, z] = m.mat(STONE_LT)
    cyl(m, cx, cy, 8, 9, 8.6, STONE_LT, hollow=True)
    cyl(m, cx, cy, 0, 7, 7.5, WATER)
    for p in [(1, 9), (17, 9)]:
        m.box(p[0], p[1], 9, p[0] + 2, p[1] + 2, 21, WOOD_DK)
    m.box(1, 9, 18, 19, 11, 19, WOOD)            # crank beam
    m.box(18, 10, 16, 20, 11, 19, IRON)
    m.box(9, 10, 14, 10, 11, 18, ROPE)
    bucket(m, 7, 8, 10, r=2.2, h=4)
    gable_roof_x(m, 0, 6, 20, 14, 21, over=1, gable=WOOD, rows=[COBALT, COBALT2])
    return m, None


def _bed_box(m, x0, y0, x1, y1, h, crop):
    """Raised timber planter filling the whole cell (fitCell/flatBase art)."""
    for x in range(x0, x1):
        for y in range(y0, y1):
            m.box(x, y, 0, x + 1, y + 1, h, WOOD if (x + y) % 4 < 2 else WOOD2)
    m.box(x0 + 1, y0 + 1, h - 1, x1 - 1, y1 - 1, h, SOIL)
    for x in range(x0 + 1, x1 - 1):
        if x % 2 == 0:
            m.box(x, y0 + 1, h - 1, x + 1, y1 - 1, h, SOIL2)
    # corner posts
    for (px, py) in [(x0, y0), (x1 - 1, y0), (x0, y1 - 1), (x1 - 1, y1 - 1)]:
        m.box(px, py, 0, px + 1, py + 1, h + 1, WOOD_DK)
    crop(m, x0 + 1, y0 + 1, x1 - 1, y1 - 1, h)


@model("garden_bed")
def garden_bed():
    m = Model(20, 20, 20)

    def crop(m, x0, y0, x1, y1, z):
        for i, x in enumerate(range(x0 + 1, x1 - 1, 4)):
            for j, y in enumerate(range(y0 + 1, y1 - 1, 4)):
                m.box(x, y, z, x + 3, y + 3, z + 2, CABBAGE2)
                m.box(x, y + 1, z + 2, x + 3, y + 2, z + 3, CABBAGE)
                m.box(x + 1, y, z + 2, x + 2, y + 3, z + 3, CABBAGE)
                if (i + j) % 3 == 0:
                    m.put(x + 1, y + 1, z + 3, BERRY)
    _bed_box(m, 0, 0, 20, 20, 4, crop)
    return m, None


@model("crop_patch")
def crop_patch():
    m = Model(20, 20, 24)

    def crop(m, x0, y0, x1, y1, z):
        rng = np.random.default_rng(2)
        for x in range(x0, x1):
            for y in range(y0, y1):
                if (x + y) % 2 == 0:
                    h = int(rng.integers(5, 9))
                    m.box(x, y, z, x + 1, y + 1, z + h - 2, LEAF if h < 7 else HAY2)
                    m.box(x, y, z + h - 2, x + 1, y + 1, z + h, WHEAT)
    _bed_box(m, 0, 0, 20, 20, 3, crop)
    return m, None


@model("veg_garden")
def veg_garden():
    m = Model(24, 24, 20)

    def crop(m, x0, y0, x1, y1, z):
        for row, y in enumerate(range(y0 + 1, y1 - 1, 4)):
            for x in range(x0 + 1, x1 - 2, 3):
                if row % 3 == 0:      # carrots: orange shoulders + feathery tops
                    m.put(x, y + 1, z, CARROT)
                    m.box(x, y + 1, z + 1, x + 1, y + 2, z + 4, LEAF)
                    m.put(x + 1, y + 1, z + 3, LEAF)
                elif row % 3 == 1:    # cabbages
                    m.box(x, y, z, x + 2, y + 2, z + 2, CABBAGE)
                    m.put(x, y, z + 2, CABBAGE2)
                else:                 # berry bushes
                    m.box(x, y, z, x + 2, y + 2, z + 3, LEAF)
                    m.put(x + 1, y + 1, z + 3, BERRY)
                    m.put(x, y + 1, z + 2, BERRY)
    _bed_box(m, 0, 0, 24, 24, 3, crop)
    # a cobalt watering can at the corner
    m.box(19, 20, 3, 22, 23, 6, COBALT)
    m.box(22, 21, 5, 24, 22, 6, COBALT2)
    return m, None


# ═══════════════════════════ PROPS ═══════════════════════════════════════
@model("low_wall")
def low_wall():
    m = Model(30, 12, 16)
    slab(m, 0, 0, 30, 12, h=1, block=2)
    granite(m, 1, 2, 1, 29, 6, 4)
    for x in range(1, 29):
        for y in range(2, 6):
            m.box(x, y, 4, x + 1, y + 1, 7, CREAM if (x // 2) % 2 else CREAM2)
    granite(m, 1, 2, 1, 29, 6, 4)
    m.box(1, 2, 7, 29, 6, 8, WHITE)
    m.box(0, 1, 8, 30, 7, 9, COBALT)
    m.box(0, 1, 9, 30, 7, 10, SNOW)
    fir_pot(m, 24, 7, 1, small=True)
    return m, None


@model("blue_railing")
def blue_railing():
    m = Model(20, 3, 14)
    for px in (0, 9, 18):
        m.box(px, 0, 0, px + 2, 2, 12, COBALT)
        m.box(px, 0, 12, px + 2, 2, 13, WHITE)
        m.box(px, 0, 13, px + 2, 2, 14, SNOW)
    m.box(0, 0, 3, 20, 1, 4, COBALT2)
    m.box(0, 0, 9, 20, 1, 11, COBALT3)
    for x in range(3, 18, 2):
        if x in (9, 10):
            continue
        m.box(x, 0, 4, x + 1, 1, 9, WHITE)
    return m, None


@model("corner_wall")
def corner_wall():
    m = Model(24, 24, 18)
    slab(m, 0, 0, 24, 24, h=2)
    granite(m, 0, 0, 2, 24, 3, 4)
    granite(m, 0, 0, 2, 3, 24, 4, seed=1)
    for x in range(0, 24):
        for y in range(0, 3):
            m.box(x, y, 4, x + 1, y + 1, 14, CREAM if x % 2 else CREAM2)
    for y in range(0, 24):
        for x in range(0, 3):
            m.box(x, y, 4, x + 1, y + 1, 14, CREAM if y % 2 else CREAM2)
    m.box(0, 0, 4, 3, 3, 14, WHITE)
    window_y(m, 10, 2, 6, w=5, h=6)
    window_x(m, 2, 10, 6, w=5, h=6)
    m.box(0, 0, 14, 24, 3, 15, COBALT)
    m.box(0, 0, 14, 3, 24, 15, COBALT)
    m.box(0, 0, 15, 24, 3, 16, SNOW)
    m.box(0, 0, 15, 3, 24, 16, SNOW)
    fir_pot(m, 19, 4, 2, small=True)
    fir_pot(m, 4, 19, 2, small=True)
    return m, None


@model("gate_fence")
def gate_fence():
    m = Model(22, 3, 18)
    for px in (0, 19):
        m.box(px, 0, 0, px + 3, 3, 11, WOOD_DK)
        m.box(px, 0, 11, px + 3, 3, 12, WHITE)
        m.box(px, 0, 12, px + 3, 3, 13, SNOW)
    # gate: vertical cobalt boards with white rails + diagonal brace
    for x in range(3, 19):
        top = 10 if x in (3, 18) else 9 - (1 if (x % 4) in (1, 2) else 0)
        m.box(x, 1, 1, x + 1, 2, top, COBALT if x % 2 else COBALT2)
    for z in (2, 7):
        m.box(3, 2, z, 19, 3, z + 1, WHITE)
    for i in range(16):
        m.put(3 + i, 2, 3 + int(i * 4 / 15), WHITE)
    m.box(16, 2, 4, 17, 3, 6, IRON)
    return m, None


@model("archway")
def archway():
    """Lychgate: two posts and a little cobalt gable roof (opening faces +x),
    standing on a cell-sized flagstone slab. The slab is what the loader
    measures, so the gate snaps to its cell like the walls do."""
    n, o = 14, 3  # slab size (voxels); x offset that centres the gate on it
    m = Model(n, n, 32)
    slab(m, 0, 0, n, n, h=1, block=2)
    for py in (0, n - 3):
        m.box(1 + o, py, 1, 6 + o, py + 3, 3, STONE)
        m.box(2 + o, py, 3, 5 + o, py + 3, 21, WOOD_DK if py else WOOD2)
        m.box(2 + o, py, 3, 5 + o, py + 3, 4, WOOD)
    m.box(2 + o, 0, 19, 5 + o, n, 21, WOOD)
    # knee braces
    for i in range(3):
        m.put(3 + o, 3 + i, 18 - i, WOOD2)
        m.put(3 + o, n - 4 - i, 18 - i, WOOD2)
    gable_roof_y(m, 1 + o, 0, 6 + o, n, 21, over=1, gable=WOOD, rows=[COBALT, COBALT2])
    # hanging lantern in the opening
    m.box(3 + o, n // 2, 16, 4 + o, n // 2 + 1, 19, IRON)
    lantern(m, 2 + o, n // 2 - 1, 12, s=3)
    return m, None


@model("lantern_post")
def lantern_post():
    m = Model(8, 8, 40)
    m.box(0, 0, 0, 8, 8, 2, STONE_LT)
    m.box(1, 1, 2, 7, 7, 3, STONE)
    m.box(3, 3, 3, 5, 5, 27, IRON)
    m.box(2, 2, 3, 6, 6, 6, IRON_LT)
    m.box(2, 2, 26, 6, 6, 27, IRON)
    lantern(m, 1, 1, 27, s=6)
    snow_top(m, zmin=34, keep=1.0, skip=(IRON,))
    return m, None


@model("stone_lantern")
def stone_lantern():
    m = Model(12, 12, 44)
    granite(m, 0, 0, 0, 12, 12, 3)
    granite(m, 2, 2, 3, 10, 10, 6, seed=1)
    m.box(4, 4, 6, 8, 8, 27, STONE_LT)
    m.box(4, 4, 12, 8, 8, 13, STONE)
    m.box(4, 4, 20, 8, 8, 21, STONE)
    m.box(2, 2, 27, 10, 10, 29, STONE)
    m.box(3, 3, 29, 9, 9, 35, FLAME)
    for (cx, cy) in [(3, 3), (8, 3), (3, 8), (8, 8)]:
        m.box(cx, cy, 29, cx + 1, cy + 1, 35, STONE_LT)
    m.box(1, 1, 35, 11, 11, 36, COBALT)
    m.box(2, 2, 36, 10, 10, 37, COBALT2)
    m.box(3, 3, 37, 9, 9, 38, COBALT)
    m.box(4, 4, 38, 8, 8, 39, COBALT2)
    m.box(5, 5, 39, 7, 7, 41, STONE_LT)
    snow_top(m, zmin=36)
    return m, None


@model("hanging_lantern")
def hanging_lantern():
    m = Model(16, 8, 34)
    m.box(-1, -1, 0, 8, 8, 2, STONE_LT)
    m.box(0, 0, 2, 6, 6, 3, STONE)
    m.box(1, 1, 2, 5, 5, 31, WOOD2)
    for z in range(2, 31, 6):
        m.box(1, 1, z, 5, 5, z + 1, WOOD_DK)
    m.box(1, 1, 31, 5, 5, 32, WHITE)
    m.box(1, 1, 32, 5, 5, 33, SNOW)
    m.box(5, 2, 27, 15, 4, 29, WOOD_DK)          # arm along +x
    for i in range(6):
        m.put(5 + i, 3, 21 + i, IRON)            # brace
    m.box(12, 2, 23, 13, 3, 27, IRON)            # chain
    lantern(m, 10, 1, 13, s=5)
    return m, None


@model("bench")
def bench():
    m = Model(18, 8, 14)
    for lx in (1, 15):
        m.box(lx, 1, 0, lx + 2, 7, 5, WOOD_DK)
        m.box(lx, 0, 5, lx + 2, 2, 12, WOOD_DK)
        m.box(lx, 0, 8, lx + 2, 8, 9, WOOD_DK)    # armrest
    for y in range(1, 7, 2):
        m.box(0, y, 5, 18, y + 1, 6, COBALT if y % 4 == 1 else COBALT2)
    m.box(0, 2, 5, 18, 3, 6, COBALT3)
    m.box(0, 4, 5, 18, 5, 6, COBALT)
    m.box(0, 6, 5, 18, 7, 6, COBALT2)
    for z in (8, 10):
        m.box(0, 0, z, 18, 1, z + 1, COBALT if z == 10 else COBALT2)
    # folded white blanket
    m.box(3, 2, 6, 7, 6, 7, WHITE)
    m.box(3, 3, 7, 6, 6, 8, CREAM)
    return m, None


@model("signpost")
def signpost():
    m = Model(14, 14, 28)
    m.box(3, 3, 0, 9, 9, 2, STONE_LT)
    m.box(4, 4, 2, 8, 8, 3, STONE)
    m.box(5, 5, 3, 7, 7, 25, WOOD2)
    m.box(5, 5, 25, 7, 7, 26, WHITE)
    m.box(5, 5, 26, 7, 7, 27, SNOW)
    # board 1 points +x (right), board 2 points +y (left)
    m.box(4, 7, 18, 14, 8, 23, COBALT)
    m.box(13, 7, 19, 14, 8, 22, COBALT3)
    m.box(6, 7, 20, 12, 8, 21, WHITE)
    m.box(7, 4, 11, 8, 14, 16, COBALT2)
    m.box(7, 13, 12, 8, 14, 15, COBALT3)
    m.box(7, 6, 13, 8, 12, 14, WHITE)
    return m, None


@model("banner")
def banner():
    """Pole with a cobalt Nordic-cross banner."""
    m = Model(16, 6, 32)
    m.box(0, 0, 0, 6, 6, 2, STONE_LT)
    m.box(1, 1, 2, 5, 5, 3, STONE)
    m.box(2, 2, 3, 4, 4, 29, WHITE)
    m.box(2, 2, 29, 4, 4, 31, IRON)
    m.box(4, 2, 27, 16, 3, 28, WOOD_DK)          # crossbar
    for x in range(5, 16):
        for z in range(10, 27):
            cross = (x in (8, 9)) or (z in (19, 20))
            m.put(x, 2, z, WHITE if cross else COBALT)
    for x in range(5, 16, 3):                     # tassel scallops
        m.put(x, 2, 9, COBALT2)
        m.put(x + 1, 2, 9, COBALT2)
    return m, None


@model("crate")
def crate():
    m = Model(16, 16, 16)
    for x in range(16):
        for y in range(16):
            band = ((x if y == 15 else y) // 3) % 2
            m.box(x, y, 0, x + 1, y + 1, 14, WOOD if band else WOOD2)
    # dark frame on every edge
    for (a, b) in [(0, 0), (14, 0), (0, 14), (14, 14)]:
        m.box(a, b, 0, a + 2, b + 2, 15, WOOD_DK)
    for z in (0, 13):
        for (x0, y0, x1, y1) in [(0, 0, 16, 2), (0, 14, 16, 16), (0, 0, 2, 16), (14, 0, 16, 16)]:
            m.box(x0, y0, z, x1, y1, z + 2, WOOD_DK)
    # diagonal brace on both visible faces
    for i in range(10):
        m.put(3 + i, 16 - 1, 2 + i, WOOD_DK)
        m.put(15, 3 + i, 2 + i, WOOD_DK)
    # lid planks + a cobalt stencilled band
    for y in range(2, 14, 4):
        m.box(2, y, 14, 14, y + 3, 15, BIRCH if y % 8 == 2 else WOOD)
    m.box(2, 15, 6, 14, 16, 8, COBALT)
    m.box(15, 2, 6, 16, 14, 8, COBALT)
    return m, None


@model("hay_bale")
def hay_bale():
    m = Model(16, 16, 18)
    cyl(m, 8, 8, 0, 14, 7.6, HAY)
    for z in range(0, 14):
        for x in range(16):
            for y in range(16):
                if m.g[x, y, z] and (x * 3 + y * 5 + z * 7) % 4 == 0:
                    m.g[x, y, z] = m.mat(HAY2)
    for z in (4, 9):
        cyl(m, 8, 8, z, z + 1, 7.9, ROPE, hollow=True)
    cyl(m, 8, 8, 14, 15, 6.0, HAY)
    return m, None


@model("storage_box")
def storage_box():
    """Painted sea chest: cobalt body, white rosemåling hint, iron bands."""
    m = Model(20, 13, 16)
    m.box(0, 0, 0, 20, 13, 9, COBALT)
    m.box(0, 0, 0, 20, 13, 1, NAVY)
    # domed lid
    m.box(0, 0, 9, 20, 13, 11, COBALT2)
    m.box(0, 1, 11, 20, 12, 12, COBALT2)
    m.box(0, 3, 12, 20, 10, 13, COBALT)
    for bx in (2, 17):
        m.box(bx, 0, 0, bx + 1, 13, 13, IRON)
    for (x, z) in [(6, 5), (7, 6), (8, 5), (7, 4), (12, 5), (13, 6), (14, 5), (13, 4), (10, 7), (10, 3)]:
        m.put(x, 12, z, WHITE)
    for (y, z) in [(4, 5), (5, 6), (6, 5), (5, 4), (8, 5), (9, 4)]:
        m.put(19, y, z, WHITE)
    m.box(9, 12, 7, 11, 13, 10, IRON_LT)
    return m, None


def _log4(m, x, y, z, d, bark=WOOD2):
    """4×4 log along +y; the cut end on the visible +y face shows a dark bark
    ring around a pale core, like the Aegean pile's framed log ends."""
    m.box(x, y, z, x + 4, y + d, z + 4, bark)
    m.box(x + 1, y, z + 3, x + 3, y + d, z + 4, WOOD)
    e = y + d - 1
    m.box(x, e, z, x + 4, e + 1, z + 4, WOOD_DK)
    m.box(x + 1, e, z + 1, x + 3, e + 1, z + 3, BIRCH)
    for (cx, cz) in [(x, z), (x + 3, z), (x, z + 3), (x + 3, z + 3)]:
        m.put(cx, e, cz, None)


@model("wood_pile")
def wood_pile():
    m = Model(22, 16, 18)
    m.box(0, 0, 0, 22, 14, 1, WOOD_DK)
    for row in range(4):
        n = 5 - row
        for i in range(n):
            x = row * 2 + i * 4 + 1
            _log4(m, x, 0, 1 + row * 4, 14, bark=WOOD2 if (i + row) % 2 else WOOD)
    m.box(7, 0, 16, 15, 13, 17, SNOW)
    return m, None


@model("water_bucket")
def water_bucket():
    m = Model(16, 16, 16)
    cx = cy = 8
    cyl(m, cx, cy, 0, 13, 7.6, WOOD, hollow=True)
    for x in range(16):
        for y in range(16):
            if (x + y) % 3 == 0:
                m.paint(x, y, 1, x + 1, y + 1, 13, WOOD2)
    cyl(m, cx, cy, 0, 1, 7.6, WOOD_DK)
    for z in (2, 9):
        cyl(m, cx, cy, z, z + 2, 7.9, COBALT, hollow=True)
    cyl(m, cx, cy, 1, 11, 6.3, WATER)
    m.put(6, 7, 10, WATER2); m.put(9, 9, 10, WATER2)
    return m, None


@model("pottery_jar")
def pottery_jar():
    """Scandinavian stoneware crock: cream glaze, cobalt bands, two lugs."""
    m = Model(18, 18, 28)
    prof = [4.4, 5.4, 6.1, 6.6, 6.9, 7.0, 7.0, 6.9, 6.7, 6.4, 6.0, 5.5, 5.0, 4.5,
            4.0, 3.6, 3.3, 3.1, 3.0, 3.0, 3.0, 3.0, 3.1, 3.3, 3.6, 3.9]
    for z, r in enumerate(prof):
        band = z in (3, 12, 24)
        cyl(m, 8, 8, z, z + 1, r, COBALT if band else CREAM)
    cyl(m, 8, 8, 21, 26, 2.2, None)
    cyl(m, 8, 8, 20, 21, 2.2, NAVY)
    for (x, y) in [(14, 7), (1, 7)]:
        m.box(x, y, 14, x + 1, y + 2, 22, CREAM2)
        m.box(x + (1 if x > 8 else -1), y, 15, x + (2 if x > 8 else 0), y + 2, 21, CREAM2)
    return m, None


@model("terracotta_pot")
def terracotta_pot():
    """Wooden planter with a snowy fir sapling."""
    m = Model(14, 14, 22)
    m.box(0, 0, 0, 14, 14, 7, WOOD)
    for i in range(0, 14, 2):
        m.box(i, 13, 0, i + 1, 14, 7, WOOD2)
        m.box(13, i, 0, 14, i + 1, 7, WOOD2)
    m.box(0, 0, 2, 14, 14, 3, COBALT)
    m.box(0, 0, 6, 14, 14, 7, WOOD_DK)
    m.box(1, 1, 6, 13, 13, 7, SOIL)
    fir(m, 7, 7, 7, r=4, h=13)
    return m, None


@model("stone_basin")
def stone_basin():
    m = Model(20, 20, 10)
    for x in range(20):
        for y in range(20):
            d = max(abs(x - 9.5), abs(y - 9.5)) + 0.35 * min(abs(x - 9.5), abs(y - 9.5))
            if d < 11.2:
                m.box(x, y, 0, x + 1, y + 1, 6, STONE if (x // 3 + y // 3) % 2 else STONE_LT)
                if d < 8.0:
                    m.box(x, y, 3, x + 1, y + 1, 6, None)
                    m.box(x, y, 2, x + 1, y + 1, 4, WATER2 if (x * 7 + y * 3) % 13 == 0 else WATER)
    return m, None


def _rock(name, dims, blobs, snow_z=None, moss=False, seed=1):
    """Chunky rock on a COARSE grid: big voxels = the Aegean's cuboid facets."""
    def build():
        m = Model(*dims)
        for i, (cx, cy, cz, rx, ry, rz) in enumerate(blobs):
            blob(m, cx, cy, cz, rx, ry, rz, [STONE, STONE_LT, STONE2, STONE_LT, STONE],
                 seed=seed + i, rough=0.10)
        if moss:
            moss_top(m, zmin=1, keep=0.5, seed=seed)
        if snow_z is not None:
            snow_top(m, zmin=snow_z, skip=(MOSS, MOSS2))
        return m, None
    MODELS[name] = build


_rock("rocks", (11, 11, 8), [(4, 4.5, 0, 3.6, 3.6, 5.5), (7.5, 7, 0, 3, 3, 3.6), (2.6, 8, 0, 2, 2, 2.4)], snow_z=4, seed=3)
_rock("large_rock", (12, 12, 11), [(6, 6, 0, 5.6, 5.6, 9), (8.5, 8.5, 0, 3, 3, 4)], snow_z=7, seed=7)
_rock("mossy_stone", (12, 12, 10), [(5.5, 5.5, 0, 5.2, 5.2, 8.5), (8.5, 8.5, 0, 3.2, 3.2, 4.5)], snow_z=9, moss=True, seed=11)
_rock("boulder", (13, 13, 11), [(6.5, 6.5, 0, 6.4, 6.4, 9.5)], snow_z=7, seed=13)


@model("flat_stone")
def flat_stone():
    m = Model(12, 12, 3)
    for x in range(12):
        for y in range(12):
            d = math.hypot(x - 5.5, y - 5.5) + 0.8 * math.sin(x * 1.3 + y * 0.7)
            if d < 6.0:
                tone = [STONE_LT, STONE, STONE_LT, STONE2][(x * 3 + y * 5 + (x * y) % 3) % 4]
                m.box(x, y, 0, x + 1, y + 1, 2 if d < 4.5 else 1, tone)
    return m, None


@model("pebbles")
def pebbles():
    m = Model(24, 24, 6)
    rng = np.random.default_rng(4)
    for x in range(24):
        for y in range(24):
            d = math.hypot(x - 11.5, y - 11.5) + 1.5 * math.sin(x * 0.7 + y * 1.1)
            if d < 11:
                m.box(x, y, 0, x + 1, y + 1, 1, SNOW if ((x // 3) + (y // 3)) % 3 else WHITE)
    placed = 0
    while placed < 22:
        x, y = (int(v) for v in rng.integers(2, 21, 2))
        if math.hypot(x - 11.5, y - 11.5) > 9:
            continue
        s = int(rng.integers(2, 4))
        mat = [STONE, STONE2, STONE_LT, STONE_DK][int(rng.integers(0, 4))]
        m.box(x, y, 1, x + s, y + s, 2 + (s > 2), mat)
        placed += 1
    return m, None


@model("stone_pile")
def stone_pile():
    """Cairn (varde): stacked flat stones, chunky like the Aegean pile."""
    m = Model(9, 9, 18)
    stack = [(0, 0, 9, 9, 3, STONE), (1, 1, 8, 8, 3, STONE_LT), (1, 2, 7, 8, 3, STONE2),
             (2, 2, 7, 7, 3, STONE_LT), (2, 3, 6, 7, 2, STONE), (3, 3, 6, 6, 2, STONE_LT)]
    z = 0
    for (x0, y0, x1, y1, h, mat) in stack:
        m.box(x0, y0, z, x1, y1, z + h, mat)
        # round the corners
        for (cx, cy) in [(x0, y0), (x1 - 1, y0), (x0, y1 - 1), (x1 - 1, y1 - 1)]:
            m.box(cx, cy, z, cx + 1, cy + 1, z + h, None)
        z += h
    m.box(3, 3, z, 6, 6, z + 1, SNOW)
    m.box(4, 4, z + 1, 5, 5, z + 2, SNOW)
    return m, None

