"""
build.py — render the Nordic voxel models to PNGs.

    python tools/nordic/build.py                 # all models -> assets/raw_pending/nord_<id>.png
    python tools/nordic/build.py house well      # just these
    python tools/nordic/build.py --out DIR ...   # custom output dir (previews)

Then trim + quantize as usual:
    python tools/process_assets.py --pending --quantize 256
"""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))

import numpy as np  # noqa: E402
from PIL import Image  # noqa: E402

from models import MODELS  # noqa: E402
from voxel import A, render  # noqa: E402

ROOT = HERE.parents[1]


AEGEAN_FILES = {
    "garden_bed": "newAsset/gmk_garden_bed.png",
    "crop_patch": "newAsset/gmk_crop_patch.png",
    "veg_garden": "newAsset/gmk_veg_garden.png",
}


def ref_width(name):
    ref = ROOT / "assets" / AEGEAN_FILES.get(name, f"gmk_{name}.png")
    return Image.open(ref).width if ref.exists() else 700


def auto_ss(m, name):
    """Pick the downsample factor so the PNG lands at about the same width as
    its Aegean twin (same resolution band -> same in-game sharpness)."""
    xs, ys, _ = np.nonzero(m.g)
    est = (xs.max() - xs.min() + ys.max() - ys.min() + 2) * A
    return int(min(8, max(2, round(est / ref_width(name)))))


def main(argv):
    ap = argparse.ArgumentParser()
    ap.add_argument("names", nargs="*")
    ap.add_argument("--out", type=Path, default=ROOT / "assets" / "raw_pending")
    args = ap.parse_args(argv)
    names = args.names or sorted(MODELS)
    args.out.mkdir(parents=True, exist_ok=True)
    for name in names:
        if name not in MODELS:
            print(f"  ! unknown model {name}")
            continue
        t = time.time()
        m, ss = MODELS[name]()
        if ss is None:
            ss = auto_ss(m, name)
        im = render(m, ss=ss)
        # Coarse-voxel models (rocks) can't reach their twin's resolution even
        # at the minimum downsample; upscale so they share its sharpness band.
        target = ref_width(name)
        if im.width < target * 0.8:
            k = target / im.width
            im = im.resize((round(im.width * k), round(im.height * k)), Image.LANCZOS)
        dest = args.out / f"nord_{name}.png"
        im.save(dest)
        print(f"  ok nord_{name:18s} {im.width}x{im.height}  {time.time() - t:5.1f}s")


if __name__ == "__main__":
    main(sys.argv[1:])
