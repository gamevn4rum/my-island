#!/usr/bin/env python3
"""
optimize_assets.py — cap every shipped PNG at the resolution the game can
actually display, then re-quantize. Theme-agnostic: it walks the whole
manifest (neutral set + every theme), so new themes are covered for free.

Why: the loader pre-renders each asset at  display size × ceil(maxZoom × DPR)
(assetLoader.js DISPLAY_SUPERSAMPLE; 3.0 × 3 = 9 on the densest phones) and
never samples the source above that. Many PNGs were exported far bigger — a
1×1 prop at sizeScale 0.5 is drawn 32 px wide but shipped 500–800 px wide —
so first-time visitors downloaded and decoded pixels nobody ever sees.

Display width is derived exactly like src/assets/imageToAsset.js:
  - terrain (tileLike)   : composited into a cell-wide tile -> cell iso width
  - object  fitCell      : iso width × sizeScale
  - object  w/ slab base : trimmed width × (iso width × sizeScale / base width)
  - object  otherwise    : iso width × sizeScale
Required source width = display width × SUPERSAMPLE (9). Images already within
10% of that are left byte-for-byte untouched, so the script is idempotent.

    node tools/asset_manifest_dump.mjs > %TEMP%/m.json
    python tools/optimize_assets.py %TEMP%/m.json            # dry run
    python tools/optimize_assets.py %TEMP%/m.json --write    # apply
"""

from __future__ import annotations

import argparse
import json
import math
import sys
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
ASSETS = ROOT / "assets"
TILE_W = 64            # CONFIG.tile.w
SUPERSAMPLE = 9        # ceil(maxZoom 3.0 × DPR 3)
SLACK = 1.10


def detect_base_width(img: Image.Image, footprint=None):
    """Port of imageToAsset.js detectVisualBase on the trimmed image."""
    a = img.getchannel("A")
    bbox = a.point(lambda v: 255 if v > 12 else 0).getbbox()
    if not bbox:
        return None, img.width
    a = a.crop(bbox)
    w, h = a.size
    px = a.load()
    best = 0
    for y in range(int(h * 0.75), h):
        l = r = -1
        for x in range(w):
            if px[x, y] > 12:
                l = x
                break
        for x in range(w - 1, -1, -1):
            if px[x, y] > 12:
                r = x
                break
        if r >= 0 and r - l + 1 > best:
            best = r - l + 1
    if best < w * 0.5:
        return None, w
    if footprint and footprint["w"] != footprint["d"]:
        # detectRectBase: horizontal extent of a deeper band (non-square slabs).
        y0 = max(0, int(min(h * 0.75, h - w * 0.6)))
        band = a.crop((0, y0, w, h)).point(lambda v: 255 if v > 12 else 0).getbbox()
        if band and band[2] - band[0] >= w * 0.5:
            return band[2] - band[0], w
    return best, w


def required_width(entry, img):
    fp = entry["footprint"]
    iso_w = (fp["w"] + fp["d"]) * TILE_W / 2
    if entry["kind"] == "terrain":
        # Ground tiles are composited into a cell-wide canvas; the source's
        # top diamond spans (almost) its full width.
        return iso_w * SUPERSAMPLE
    target = iso_w * entry["sizeScale"]
    if entry["tileLike"]:
        return target * SUPERSAMPLE
    if entry["fitCell"] or entry["flatBase"]:
        return target * SUPERSAMPLE
    base, trimmed_w = detect_base_width(img, fp)
    if base:
        return trimmed_w * (target / base) * SUPERSAMPLE
    return target * SUPERSAMPLE


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("manifest_json", type=Path)
    ap.add_argument("--write", action="store_true")
    args = ap.parse_args(argv)
    entries = json.loads(args.manifest_json.read_text(encoding="utf-8-sig"))

    before = after = 0
    for e in entries:
        path = ASSETS / e["filename"]
        if not path.exists():
            continue
        size0 = path.stat().st_size
        before += size0
        img = Image.open(path).convert("RGBA")
        need = math.ceil(required_width(e, img))
        if img.width <= need * SLACK:
            after += size0
            continue
        s = need / img.width
        new = (max(1, round(img.width * s)), max(1, round(img.height * s)))
        out = img.convert("RGBa").resize(new, Image.LANCZOS).convert("RGBA")
        out = out.quantize(colors=256, method=Image.Quantize.FASTOCTREE, dither=Image.Dither.NONE)
        if args.write:
            out.save(path, format="PNG", optimize=True)
            size1 = path.stat().st_size
        else:
            tmp = ROOT / ".optimize_tmp.png"
            out.save(tmp, format="PNG", optimize=True)
            size1 = tmp.stat().st_size
            tmp.unlink()
        after += size1
        print(f"  {e['filename']:34s} {img.width:5d} -> {new[0]:4d}px  "
              f"{size0/1024:6.1f} -> {size1/1024:6.1f} KB")
    print(f"total {before/1024/1024:.2f} MB -> {after/1024/1024:.2f} MB"
          f"{'' if args.write else '  (dry run)'}")


if __name__ == "__main__":
    main(sys.argv[1:])
