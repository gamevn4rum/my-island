"""
voxel.py — offline isometric voxel renderer for the Nordic asset set.

Renders a voxel Model to a transparent PNG in the same visual language as the
Aegean pack: 2:1 orthographic projection (camera elevation 30°, so a cube's
vertical edge is ~1.22× its half-width), soft per-voxel bevels, mottled
per-voxel colour jitter, ambient occlusion and soft self-shadowing from an
upper-left sun.

Everything is rasterised at a fixed supersampled scale (A/B/C below, all
integers so neighbouring voxels tile with no seams) and then downsampled by
`ss`, which also anti-aliases the edges. Only numpy + Pillow are required.

This is a dev tool: it never ships to the browser.
"""

from __future__ import annotations

import numpy as np
from PIL import Image

# ── Projection (supersampled pixels) ─────────────────────────────────────
# sx = (x - y) * A ;  sy = (x + y) * B - z * C
# A : B = 2 : 1 keeps the game's 2:1 diamond. C / A = 11/9 ≈ 1.222 matches
# the 30°-elevation camera the Aegean art was rendered with (cos30/cos45).
A, B, C = 36, 18, 44

# ── Lighting ──────────────────────────────────────────────────────────────
_L = np.array([0.30, 0.55, 0.78])
LIGHT = _L / np.linalg.norm(_L)          # towards the sun (upper left, front)
AMBIENT = 0.60
DIFFUSE = 0.44
EXPOSURE = 1.05
AO_LEVELS = np.array([0.58, 0.72, 0.86, 1.0], dtype=np.float32)

# Face types: 0 = top (+z), 1 = right (+x), 2 = left (+y)
NORMALS = np.array([[0, 0, 1], [1, 0, 0], [0, 1, 0]])
# Tangents for the two face parameters (p1, p2) per face type.
T1 = np.array([[1, 0, 0], [0, 1, 0], [1, 0, 0]])
T2 = np.array([[0, 1, 0], [0, 0, -1], [0, 0, -1]])
# 3D position of the face's (p1=0, p2=0) corner, relative to voxel (x,y,z).
CORNER0 = np.array([[0, 0, 1], [1, 0, 1], [0, 1, 1]])
# Edge lengths in supersampled px for (p1, p2) per type (bevel widths).
EDGE_LEN = np.array([[40.2, 40.2], [40.2, C], [40.2, C]], dtype=np.float32)


# ── Materials ─────────────────────────────────────────────────────────────
class Mat:
    __slots__ = ("name", "rgb", "jitter", "emissive", "bevel")

    def __init__(self, name, rgb, jitter=0.035, emissive=False, bevel=1.0):
        self.name = name
        self.rgb = np.array(rgb, dtype=np.float32) / 255.0
        self.jitter = jitter
        self.emissive = emissive
        self.bevel = bevel


class Model:
    """A dense voxel grid of material indices (0 = empty)."""

    def __init__(self, X, Y, Z):
        self.g = np.zeros((X, Y, Z), dtype=np.int16)
        self.mats: list[Mat | None] = [None]
        self._ids: dict[str, int] = {}

    # material registry ------------------------------------------------------
    def mat(self, m: Mat) -> int:
        if m.name not in self._ids:
            self._ids[m.name] = len(self.mats)
            self.mats.append(m)
        return self._ids[m.name]

    # primitive edits (half-open boxes, clipped to the grid) -----------------
    def _clip(self, x0, y0, z0, x1, y1, z1):
        X, Y, Z = self.g.shape
        return (max(0, x0), max(0, y0), max(0, z0),
                min(X, x1), min(Y, y1), min(Z, z1))

    def box(self, x0, y0, z0, x1, y1, z1, m: Mat | None):
        x0, y0, z0, x1, y1, z1 = self._clip(x0, y0, z0, x1, y1, z1)
        if x1 <= x0 or y1 <= y0 or z1 <= z0:
            return
        self.g[x0:x1, y0:y1, z0:z1] = 0 if m is None else self.mat(m)

    def put(self, x, y, z, m: Mat | None):
        X, Y, Z = self.g.shape
        if 0 <= x < X and 0 <= y < Y and 0 <= z < Z:
            self.g[x, y, z] = 0 if m is None else self.mat(m)

    def get(self, x, y, z):
        X, Y, Z = self.g.shape
        if 0 <= x < X and 0 <= y < Y and 0 <= z < Z:
            return self.g[x, y, z]
        return 0

    def paint(self, x0, y0, z0, x1, y1, z1, m: Mat):
        """Recolour only the voxels that already exist inside the box."""
        x0, y0, z0, x1, y1, z1 = self._clip(x0, y0, z0, x1, y1, z1)
        if x1 <= x0 or y1 <= y0 or z1 <= z0:
            return
        sub = self.g[x0:x1, y0:y1, z0:z1]
        sub[sub > 0] = self.mat(m)

    def where(self, fn, m: Mat | None, x0=0, y0=0, z0=0, x1=None, y1=None, z1=None):
        """Set every cell in the box for which fn(x, y, z) is true."""
        X, Y, Z = self.g.shape
        x1 = X if x1 is None else x1
        y1 = Y if y1 is None else y1
        z1 = Z if z1 is None else z1
        x0, y0, z0, x1, y1, z1 = self._clip(x0, y0, z0, x1, y1, z1)
        xs, ys, zs = np.meshgrid(np.arange(x0, x1), np.arange(y0, y1),
                                 np.arange(z0, z1), indexing="ij")
        mask = fn(xs, ys, zs)
        sub = self.g[x0:x1, y0:y1, z0:z1]
        sub[mask] = 0 if m is None else self.mat(m)


# ── helpers ───────────────────────────────────────────────────────────────
def _hash(*arrs):
    h = np.full(arrs[0].shape, 2166136261, dtype=np.uint64)
    for a in arrs:
        h = (h ^ (a.astype(np.int64).astype(np.uint64) & np.uint64(0xFFFFFFFF))) * np.uint64(16777619)
        h &= np.uint64(0xFFFFFFFF)
    h ^= h >> np.uint64(13)
    h = (h * np.uint64(0x5bd1e995)) & np.uint64(0xFFFFFFFF)
    h ^= h >> np.uint64(15)
    return (h & np.uint64(0xFFFF)).astype(np.float32) / 65535.0


def _template(t):
    """Integer pixel offsets (relative to the face origin) covered by a face."""
    if t == 0:
        xs = np.arange(-A, A + 1)
        ys = np.arange(0, 2 * B + 1)
    else:
        xs = np.arange(-A, 1) if t == 1 else np.arange(0, A + 1)
        ys = np.arange(0, B + C + 1)
    dx, dy = np.meshgrid(xs, ys, indexing="xy")
    p1, p2 = _params(t, dx + 0.5, dy + 0.5)
    e = 1e-6
    keep = (p1 >= -e) & (p1 <= 1 + e) & (p2 >= -e) & (p2 <= 1 + e)
    return dx[keep].astype(np.int32), dy[keep].astype(np.int32)


def _params(t, px, py):
    if t == 0:
        u = (px / A + py / B) * 0.5
        v = (py / B - px / A) * 0.5
        return u, v
    s = (-px / A) if t == 1 else (px / A)
    w = (py - s * B) / C
    return s, w


_TEMPLATES = [_template(t) for t in range(3)]


def _origin(t, x, y, z):
    """Screen position (integer, supersampled) of face (p1=0,p2=0) corner."""
    if t == 0:
        return (x - y) * A, (x + y) * B - (z + 1) * C
    if t == 1:
        return (x + 1 - y) * A, (x + 1 + y) * B - (z + 1) * C
    return (x - y - 1) * A, (x + y + 1) * B - (z + 1) * C


# ── Renderer ──────────────────────────────────────────────────────────────
def render(model: Model, ss: int = 3, shadows: bool = True, seed: int = 7) -> Image.Image:
    g = model.g
    occ = g > 0
    X, Y, Z = g.shape
    P = np.pad(occ, 2)  # index (x+2, y+2, z+2)

    def O(x, y, z):
        return P[x + 2, y + 2, z + 2]

    vx, vy, vz = np.nonzero(occ)
    F_x, F_y, F_z, F_t = [], [], [], []
    for t in range(3):
        n = NORMALS[t]
        vis = ~O(vx + n[0], vy + n[1], vz + n[2])
        F_x.append(vx[vis]); F_y.append(vy[vis]); F_z.append(vz[vis])
        F_t.append(np.full(vis.sum(), t, dtype=np.int32))
    fx = np.concatenate(F_x); fy = np.concatenate(F_y)
    fz = np.concatenate(F_z); ft = np.concatenate(F_t)
    nF = fx.size
    if nF == 0:
        return Image.new("RGBA", (1, 1))

    # Painter's order: back-to-front by x + y + z (ties never overlap).
    order = np.argsort(fx + fy + fz, kind="stable")
    fx, fy, fz, ft = fx[order], fy[order], fz[order], ft[order]

    ox = np.empty(nF, np.int64); oy = np.empty(nF, np.int64)
    for t in range(3):
        m = ft == t
        ox[m], oy[m] = _origin(t, fx[m], fy[m], fz[m])

    pad = 6 * ss
    minx = int(ox.min()) - A - pad
    maxx = int(ox.max()) + A + pad
    miny = int(oy.min()) - pad
    maxy = int(oy.max()) + 2 * B + C + pad
    W = maxx - minx + 1
    H = maxy - miny + 1
    # Round up so the downsample divides evenly.
    W += (-W) % ss
    H += (-H) % ss
    ox -= minx
    oy -= miny

    # ── coverage: frontmost face rank per pixel ─────────────────────────────
    rank = np.full(W * H, -1, dtype=np.int32)
    ranks = np.arange(nF, dtype=np.int32)
    CH = 1500
    for t in range(3):
        tdx, tdy = _TEMPLATES[t]
        idx = np.nonzero(ft == t)[0]
        for i in range(0, idx.size, CH):
            sel = idx[i:i + CH]
            px = ox[sel, None] + tdx[None, :]
            py = oy[sel, None] + tdy[None, :]
            pix = (py * W + px).ravel()
            np.maximum.at(rank, pix, np.repeat(ranks[sel], tdx.size))

    # ── per-face attributes ────────────────────────────────────────────────
    n = NORMALS[ft]; t1 = T1[ft]; t2 = T2[ft]
    fp = np.stack([fx, fy, fz], 1)
    front = fp + n

    ao = np.empty((nF, 4), np.float32)
    corners = [(0, 0), (1, 0), (0, 1), (1, 1)]
    for k, (i, j) in enumerate(corners):
        d1 = t1 * (2 * i - 1)
        d2 = t2 * (2 * j - 1)
        s1 = O(*(front + d1).T)
        s2 = O(*(front + d2).T)
        cc = O(*(front + d1 + d2).T)
        lvl = np.where(s1 & s2, 0, 3 - (s1.astype(int) + s2 + cc))
        ao[:, k] = AO_LEVELS[lvl]

    # edge classes for the 4 edges: p1=0, p1=1, p2=0, p2=1
    # 0 = seam (coplanar neighbour), 1 = convex (open), 2 = concave
    edge = np.empty((nF, 4), np.int8)
    for k, d in enumerate([-t1, t1, -t2, t2]):
        inpl = O(*(fp + d).T)
        frnt = O(*(fp + d + n).T)
        edge[:, k] = np.where(frnt, 2, np.where(inpl, 0, 1))
    # Colour changes across a seam read as a slightly stronger groove.
    same = np.ones((nF, 4), bool)
    gpad = np.pad(g, 2)
    gid = gpad[fx + 2, fy + 2, fz + 2]
    for k, d in enumerate([-t1, t1, -t2, t2]):
        q = fp + d + 2
        same[:, k] = gpad[q[:, 0], q[:, 1], q[:, 2]] == gid

    # soft shadows at the 4 corners
    vis = np.ones((nF, 4), np.float32)
    if shadows:
        rng = np.random.default_rng(seed)
        dirs = [LIGHT]
        for _ in range(3):
            j = LIGHT + rng.normal(0, 0.07, 3)
            dirs.append(j / np.linalg.norm(j))
        maxd = float(np.sqrt(X * X + Y * Y + Z * Z)) + 2
        c0 = CORNER0[ft].astype(np.float32) + fp
        for k, (i, j) in enumerate(corners):
            p0 = c0 + t1 * i + t2 * j
            # nudge into the face and off the surface
            p0 = p0 + (t1 * (0.5 - i) + t2 * (0.5 - j)) * 0.12 + n * 0.04
            acc = np.zeros(nF, np.float32)
            for dvec in dirs:
                hit = np.zeros(nF, bool)
                step = 0.45
                dist = 0.3
                while dist < maxd:
                    q = p0 + dvec * dist
                    qi = np.floor(q).astype(np.int64)
                    inb = ((qi[:, 0] >= 0) & (qi[:, 0] < X) & (qi[:, 1] >= 0) &
                           (qi[:, 1] < Y) & (qi[:, 2] >= 0) & (qi[:, 2] < Z))
                    live = inb & ~hit
                    if not live.any():
                        if not inb.any():
                            break
                    if live.any():
                        li = qi[live]
                        hit[live] |= occ[li[:, 0], li[:, 1], li[:, 2]]
                    dist += step
                acc += ~hit
            vis[:, k] = acc / len(dirs)

    # per-face material
    mats = model.mats
    rgb_table = np.zeros((len(mats), 3), np.float32)
    jit_table = np.zeros(len(mats), np.float32)
    emi_table = np.zeros(len(mats), bool)
    bev_table = np.ones(len(mats), np.float32)
    for i, m in enumerate(mats):
        if m is None:
            continue
        rgb_table[i] = m.rgb; jit_table[i] = m.jitter
        emi_table[i] = m.emissive; bev_table[i] = m.bevel
    fmat = gid
    vj = (_hash(fx, fy, fz) - 0.5) * 2.0  # per voxel [-1, 1]
    ndl = (NORMALS @ LIGHT).astype(np.float32)[ft]

    # ── shade covered pixels ──────────────────────────────────────────────
    out = np.zeros((H * W, 4), np.float32)
    cov = np.nonzero(rank >= 0)[0]
    CHP = 1_500_000
    for i in range(0, cov.size, CHP):
        pix = cov[i:i + CHP]
        f = rank[pix]
        t = ft[f]
        px = (pix % W).astype(np.float32) + 0.5 - ox[f]
        py = (pix // W).astype(np.float32) + 0.5 - oy[f]
        p1 = np.empty(pix.size, np.float32); p2 = np.empty(pix.size, np.float32)
        for tt in range(3):
            m = t == tt
            p1[m], p2[m] = _params(tt, px[m], py[m])
        p1 = np.clip(p1, 0, 1); p2 = np.clip(p2, 0, 1)

        def bil(arr):
            a = arr[f]
            return (a[:, 0] * (1 - p1) * (1 - p2) + a[:, 1] * p1 * (1 - p2) +
                    a[:, 2] * (1 - p1) * p2 + a[:, 3] * p1 * p2)

        aof = bil(ao)
        shf = bil(vis)
        light = (AMBIENT + DIFFUSE * ndl[f] * shf) * EXPOSURE
        light *= aof

        # bevel / grooves
        L1 = EDGE_LEN[t, 0]; L2 = EDGE_LEN[t, 1]
        dists = np.stack([p1 * L1, (1 - p1) * L1, p2 * L2, (1 - p2) * L2], 1)
        bw = 3.2 * ss / 3.0 + 1.6
        fall = np.clip(1.0 - dists / bw, 0, 1) ** 1.5
        ecls = edge[f]
        esame = same[f]
        seam_amt = np.where(esame, 0.09, 0.18)
        amt = np.where(ecls == 0, -seam_amt, np.where(ecls == 1, 0.10, -0.05))
        # the bottom edge of side faces catches no light
        sidebottom = (t[:, None] > 0) & (np.arange(4)[None, :] == 3) & (ecls == 1)
        amt = np.where(sidebottom, -0.06, amt)
        bev = 1.0 + (amt * fall).sum(1) * bev_table[fmat[f]]

        # mottled sub-voxel texture: 3×3 sub-cells per face
        sub = _hash(f.astype(np.int64), np.floor(p1 * 2.999).astype(np.int64),
                    np.floor(p2 * 2.999).astype(np.int64), t.astype(np.int64) + 11)
        jit = jit_table[fmat[f]]
        tone = 1.0 + jit * (vj[f] * 0.9 + (sub - 0.5) * 0.9)

        base = rgb_table[fmat[f]]
        col = base * (light * bev * tone)[:, None]
        emi = emi_table[fmat[f]]
        if emi.any():
            col[emi] = base[emi] * (1.0 + 0.10 * (sub[emi] - 0.5))[:, None] * \
                       (1.08 if True else 1)
        out[pix, :3] = np.clip(col, 0, 1)
        out[pix, 3] = 1.0

    img = (out.reshape(H, W, 4) * 255 + 0.5).astype(np.uint8)
    im = Image.fromarray(img, "RGBA")
    if ss > 1:
        im = im.convert("RGBa").resize((W // ss, H // ss), Image.LANCZOS).convert("RGBA")
    bbox = im.getchannel("A").point(lambda v: 255 if v > 6 else 0).getbbox()
    if bbox:
        x0, y0, x1, y1 = bbox
        im = im.crop((max(0, x0 - 2), max(0, y0 - 2), min(im.width, x1 + 2), min(im.height, y1 + 2)))
    return im
