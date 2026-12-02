"""Generate a small synthetic image dataset for testing the project pipeline.

Run with: python tools/make_dummy_dataset.py [target_dir] [images_per_class]
"""
import sys
from pathlib import Path
import numpy as np
from PIL import Image, ImageDraw

def make(target, n=300, size=96, seed=0):
    rng = np.random.default_rng(seed)
    for cls in ("good", "defect"):
        (Path(target) / cls).mkdir(parents=True, exist_ok=True)
        for i in range(n):
            img = Image.fromarray(rng.normal(150, 12, (size, size, 3)).clip(0, 255).astype("uint8"))
            d = ImageDraw.Draw(img); r = int(rng.integers(25, 38))
            d.ellipse([size//2-r, size//2-r, size//2+r, size//2+r], outline=(220, 200, 90), width=6)   # the ring
            if cls == "defect":                                                                         # the scratch
                x0, y0 = rng.integers(10, size-10, 2); d.line([x0, y0, x0+int(rng.integers(-25, 25)), y0+int(rng.integers(10, 30))], fill=(20, 20, 20), width=3)
            img.save(Path(target) / cls / f"{cls}_{i:04d}.png")

if __name__ == "__main__":
    root = Path(__file__).resolve().parents[1]
    make(sys.argv[1] if len(sys.argv) > 1 else root / "data" / "raw", int(sys.argv[2]) if len(sys.argv) > 2 else 300)
    print("dummy dataset created")
