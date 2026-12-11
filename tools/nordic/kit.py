"""
kit.py — Nordic palette + reusable voxel construction helpers.

Palette rule: stay inside the pack's cobalt-on-cream language. Nordic identity
comes from SHAPE (steep gabled roofs, board siding, chimneys, timber, granite,
a touch of snow) — not from new colours. Wood and grey stone are the only
secondary materials, used sparingly like the Aegean pack's terracotta/wood.
"""

from __future__ import annotations

import math

import numpy as np

from voxel import Mat, Model

VPC = 12  # voxels per grid cell edge (buildings/slabs)

# ── palette ───────────────────────────────────────────────────────────────
CREAM = Mat("cream", (245, 239, 228), 0.025)
CREAM2 = Mat("cream2", (235, 227, 212), 0.025)
WHITE = Mat("white", (252, 251, 247), 0.018)
SNOW = Mat("snow", (247, 250, 253), 0.015)
COBALT = Mat("cobalt", (33, 96, 178), 0.035)
COBALT2 = Mat("cobalt2", (26, 80, 156), 0.035)
COBALT3 = Mat("cobalt3", (48, 117, 199), 0.035)
NAVY = Mat("navy", (24, 62, 120), 0.03)
GLASS = Mat("glass", (92, 140, 190), 0.03)
GLASS_LIT = Mat("glass_lit", (255, 214, 120), 0.03, emissive=True)
FLAME = Mat("flame", (255, 205, 96), 0.02, emissive=True)

WOOD = Mat("wood", (176, 126, 80), 0.05)
WOOD2 = Mat("wood2", (156, 108, 66), 0.05)
WOOD_DK = Mat("wood_dk", (118, 80, 50), 0.05)
BIRCH = Mat("birch", (226, 206, 170), 0.04)

STONE = Mat("stone", (176, 176, 170), 0.05)
STONE2 = Mat("stone2", (156, 156, 151), 0.05)
STONE_LT = Mat("stone_lt", (203, 202, 194), 0.045)
STONE_DK = Mat("stone_dk", (128, 128, 124), 0.05)
IRON = Mat("iron", (64, 66, 72), 0.04)
IRON_LT = Mat("iron_lt", (96, 99, 106), 0.04)

SLAB = Mat("slab", (236, 224, 202), 0.04)
SLAB2 = Mat("slab2", (214, 196, 168), 0.04)
SLAB3 = Mat("slab3", (247, 242, 232), 0.03)

MOSS = Mat("moss", (112, 146, 84), 0.06)
MOSS2 = Mat("moss2", (90, 124, 68), 0.06)
FIR = Mat("fir", (58, 108, 82), 0.05)
FIR2 = Mat("fir2", (44, 88, 66), 0.05)
HAY = Mat("hay", (226, 194, 112), 0.05)
HAY2 = Mat("hay2", (204, 168, 88), 0.05)
WATER = Mat("water", (96, 196, 228), 0.03, bevel=0.3)
WATER2 = Mat("water2", (128, 214, 238), 0.03, bevel=0.3)
SOIL = Mat("soil", (122, 92, 64), 0.06)
SOIL2 = Mat("soil2", (104, 78, 54), 0.06)
CABBAGE = Mat("cabbage", (126, 172, 104), 0.05)
CABBAGE2 = Mat("cabbage2", (98, 146, 84), 0.05)
BERRY = Mat("berry", (196, 64, 82), 0.04)
WHEAT = Mat("wheat", (232, 204, 120), 0.05)
CARROT = Mat("carrot", (226, 132, 56), 0.04)
LEAF = Mat("leaf", (104, 154, 78), 0.05)
ROPE = Mat("rope", (196, 168, 120), 0.05)


# ── slabs / foundations ───────────────────────────────────────────────────
def slab(m: Model, x0, y0, x1, y1, h=2, block=3):
    """Cream flagstone slab, checkered in block×block tiles like the Aegean."""
    tones = [SLAB, SLAB2, SLAB3, SLAB]

    def pick(x, y):
        bx, by = x // block, y // block
        return tones[int((bx * 7 + by * 13 + (bx * by) % 5) % 4)]

    for x in range(x0, x1):
        for y in range(y0, y1):
            m.box(x, y, 0, x + 1, y + 1, h, pick(x, y))


def stone_plinth(m: Model, x0, y0, x1, y1, z0, h=1):
    for x in range(x0, x1):
        for y in range(y0, y1):
            t = STONE if (x // 2 + y // 2) % 2 else STONE_LT
            m.box(x, y, z0, x + 1, y + 1, z0 + h, t)


# ── walls ─────────────────────────────────────────────────────────────────
def board_walls(m: Model, x0, y0, x1, y1, z0, z1, a=CREAM, b=CREAM2, corner=WHITE):
    """Solid block with vertical board siding (alternating tones) + white
    corner boards. Interior is filled (hidden faces are culled anyway)."""
    for x in range(x0, x1):
        for y in range(y0, y1):
            mat = a if ((x + y) % 2 == 0) else b
            m.box(x, y, z0, x + 1, y + 1, z1, mat)
    for (cx, cy) in [(x0, y1 - 1), (x1 - 1, y1 - 1), (x1 - 1, y0)]:
        m.box(cx, cy, z0, cx + 1, cy + 1, z1, corner)


def window_y(m: Model, x, y_face, z, w=5, h=6, shutters=True, lit=False):
    """Window on a +y-facing wall (visible on the left). x..x+w, z..z+h."""
    glass = GLASS_LIT if lit else GLASS
    m.box(x, y_face, z, x + w, y_face + 1, z + h, WHITE)
    m.box(x + 1, y_face, z + 1, x + w - 1, y_face + 1, z + h - 1, None)
    m.box(x + 1, y_face - 1, z + 1, x + w - 1, y_face, z + h - 1, glass)
    if w >= 5:
        mid = x + w // 2
        m.box(mid, y_face - 1, z + 1, mid + 1, y_face, z + h - 1, WHITE)
    if h >= 6:
        zm = z + h // 2
        m.box(x + 1, y_face - 1, zm, x + w - 1, y_face, zm + 1, WHITE)
    m.box(x, y_face + 1, z, x + w, y_face + 2, z + 1, WHITE)  # sill
    if shutters:
        m.box(x - 1, y_face + 1, z, x, y_face + 2, z + h, COBALT)
        m.box(x + w, y_face + 1, z, x + w + 1, y_face + 2, z + h, COBALT)


def window_x(m: Model, x_face, y, z, w=5, h=6, shutters=True, lit=False):
    """Window on a +x-facing wall (visible on the right). y..y+w, z..z+h."""
    glass = GLASS_LIT if lit else GLASS
    m.box(x_face, y, z, x_face + 1, y + w, z + h, WHITE)
    m.box(x_face, y + 1, z + 1, x_face + 1, y + w - 1, z + h - 1, None)
    m.box(x_face - 1, y + 1, z + 1, x_face, y + w - 1, z + h - 1, glass)
    if w >= 5:
        mid = y + w // 2
        m.box(x_face - 1, mid, z + 1, x_face, mid + 1, z + h - 1, WHITE)
    if h >= 6:
        zm = z + h // 2
        m.box(x_face - 1, y + 1, zm, x_face, y + w - 1, zm + 1, WHITE)
    m.box(x_face + 1, y, z, x_face + 2, y + w, z + 1, WHITE)
    if shutters:
        m.box(x_face + 1, y - 1, z, x_face + 2, y, z + h, COBALT)
        m.box(x_face + 1, y + w, z, x_face + 2, y + w + 1, z + h, COBALT)


def door_y(m: Model, x, y_face, z, w=4, h=7, mat=COBALT):
    m.box(x - 1, y_face, z, x + w + 1, y_face + 1, z + h + 1, WHITE)
    m.box(x, y_face, z, x + w, y_face + 1, z + h, None)
    m.box(x, y_face - 1, z, x + w, y_face, z + h, mat)
    # plank lines + handle
    for i in range(x, x + w):
        if (i - x) % 2 == 1:
            m.box(i, y_face - 1, z, i + 1, y_face, z + h, COBALT2 if mat is COBALT else mat)
    m.put(x + w - 1, y_face, z + h // 2, IRON)
    # step
    m.box(x - 1, y_face + 1, z - 1, x + w + 1, y_face + 3, z, STONE_LT)


def door_x(m: Model, x_face, y, z, w=4, h=7, mat=COBALT):
    m.box(x_face, y - 1, z, x_face + 1, y + w + 1, z + h + 1, WHITE)
    m.box(x_face, y, z, x_face + 1, y + w, z + h, None)
    m.box(x_face - 1, y, z, x_face, y + w, z + h, mat)
    for i in range(y, y + w):
        if (i - y) % 2 == 1:
            m.box(x_face - 1, i, z, x_face, i + 1, z + h, COBALT2 if mat is COBALT else mat)
    m.put(x_face, y, z + h // 2, IRON)
    m.box(x_face + 1, y - 1, z - 1, x_face + 3, y + w + 1, z, STONE_LT)


# ── roofs ─────────────────────────────────────────────────────────────────
ROOF_ROWS = [COBALT, COBALT2]


def _gable_layer(m, axis, lo, hi, a0, a1, z, over, mat, gable, x_lo, x_hi):
    """One roof layer. `axis` is the ridge axis ('x' or 'y'); [lo, hi) is the
    span across the ridge; [a0, a1) the wall extent along it. Inside the walls
    the layer is solid (hidden anyway); in the overhang slices only the skin
    (the two outer voxels) is placed so the gable wall stays visible."""
    def put_box(b0, b1, c0, c1, mm):
        if axis == "x":
            m.box(b0, c0, z, b1, c1, z + 1, mm)
        else:
            m.box(c0, b0, z, c1, b1, z + 1, mm)
    put_box(a0, a1, lo, hi, mat)
    for (b0, b1) in [(a0 - over, a0), (a1, a1 + over)]:
        if b1 <= b0:
            continue
        if hi - lo <= 2:
            put_box(b0, b1, lo, hi, mat)
        else:
            put_box(b0, b1, lo, lo + 1, mat)
            put_box(b0, b1, hi - 1, hi, mat)
    g0, g1 = max(x_lo, lo + 1), min(x_hi, hi - 1)
    if g1 > g0:
        put_box(a0, a1, g0, g1, gable)


def gable_roof_x(m: Model, x0, y0, x1, y1, zb, over=1, gable=CREAM, trim=WHITE,
                 rows=None, ridge=SNOW, rise=1):
    """Gabled roof whose ridge runs along X over the wall block
    [x0,x1)×[y0,y1). Gable-end triangles are filled with `gable`. `rise` = z
    layers per 1-voxel inset (2 = steeper, more Nordic)."""
    rows = rows or ROOF_ROWS
    yl, yr = y0 - over, y1 + over
    k = 0
    z = zb
    while yr - yl > 0:
        for r in range(rise):
            last = (yr - yl) <= 2
            mat = ridge if (last and ridge) else rows[k % len(rows)]
            _gable_layer(m, "x", yl, yr, x0, x1, z, over, mat, gable, y0, y1)
            z += 1
        # bargeboards on the visible +x gable end
        m.box(x1 + over - 1, yl, z - rise, x1 + over, yl + 1, z, trim)
        m.box(x1 + over - 1, yr - 1, z - rise, x1 + over, yr, z, trim)
        yl += 1
        yr -= 1
        k += 1
    return z


def gable_roof_y(m: Model, x0, y0, x1, y1, zb, over=1, gable=CREAM, trim=WHITE,
                 rows=None, ridge=SNOW, rise=1):
    """Gabled roof whose ridge runs along Y."""
    rows = rows or ROOF_ROWS
    xl, xr = x0 - over, x1 + over
    k = 0
    z = zb
    while xr - xl > 0:
        for r in range(rise):
            last = (xr - xl) <= 2
            mat = ridge if (last and ridge) else rows[k % len(rows)]
            _gable_layer(m, "y", xl, xr, y0, y1, z, over, mat, gable, x0, x1)
            z += 1
        m.box(xl, y1 + over - 1, z - rise, xl + 1, y1 + over, z, trim)
        m.box(xr - 1, y1 + over - 1, z - rise, xr, y1 + over, z, trim)
        xl += 1
        xr -= 1
        k += 1
    return z


def hip_spire(m: Model, cx, cy, zb, r, mat_rows=None, rise=2, tip=None):
    """Square pyramid spire centred on (cx, cy) (half-size r)."""
    mat_rows = mat_rows or ROOF_ROWS
    z = zb
    k = 0
    while r >= 0:
        for _ in range(rise):
            m.box(cx - r, cy - r, z, cx + r + 1, cy + r + 1, z + 1, mat_rows[k % len(mat_rows)])
            z += 1
        r -= 1
        k += 1
    if tip is not None:
        m.box(cx, cy, z, cx + 1, cy + 1, z + 3, tip)
        z += 3
    return z


def chimney(m: Model, x, y, z0, z1, w=3):
    for zz in range(z0, z1):
        for i in range(w):
            for j in range(w):
                m.put(x + i, y + j, zz, STONE if (zz + i + j) % 3 else STONE2)
    m.box(x - 1 + 1, y, z1, x + w, y + w, z1 + 1, STONE_DK)
    m.box(x, y, z1 + 1, x + w, y + w, z1 + 2, SNOW)


# ── misc shapes ───────────────────────────────────────────────────────────
def cyl(m: Model, cx, cy, z0, z1, r, mat, hollow=False, inner=None):
    for x in range(int(cx - r - 1), int(cx + r + 2)):
        for y in range(int(cy - r - 1), int(cy + r + 2)):
            d = math.hypot(x + 0.5 - cx, y + 0.5 - cy)
            if d <= r:
                if hollow and d <= r - 1.2:
                    if inner is not None:
                        m.box(x, y, z0, x + 1, y + 1, z1, inner)
                    continue
                m.box(x, y, z0, x + 1, y + 1, z1, mat)


def blob(m: Model, cx, cy, cz, rx, ry, rz, mats, seed=1, rough=0.18, flat_bottom=True):
    """Noisy ellipsoid — used for rocks/boulders."""
    rng = np.random.default_rng(seed)
    X, Y, Z = m.g.shape
    xs, ys, zs = np.meshgrid(np.arange(X), np.arange(Y), np.arange(Z), indexing="ij")
    dx = (xs + 0.5 - cx) / rx
    dy = (ys + 0.5 - cy) / ry
    dz = (zs + 0.5 - cz) / rz
    # low-frequency angular noise
    ang = np.arctan2(dy, dx)
    el = np.arctan2(dz, np.hypot(dx, dy))
    ph = rng.uniform(0, 6.28, 6)
    noise = (np.sin(ang * 3 + ph[0]) * np.cos(el * 2 + ph[1]) +
             0.6 * np.sin(ang * 5 + ph[2]) * np.sin(el * 3 + ph[3]) +
             0.4 * np.cos(ang * 2 + el * 4 + ph[4]))
    rr = np.sqrt(dx * dx + dy * dy + dz * dz)
    mask = rr <= 1.0 + rough * noise / 2.0
    if flat_bottom:
        mask &= zs >= 0
    ids = [m.mat(mm) for mm in mats]
    h = ((xs * 7 + ys * 13 + zs * 5 + (xs // 2) * 3) % len(ids))
    sel = np.array(ids)[h]
    m.g[mask] = sel[mask]
    return mask
