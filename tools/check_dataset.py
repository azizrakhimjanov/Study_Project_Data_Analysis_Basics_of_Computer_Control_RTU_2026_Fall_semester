"""Count the images available in each dataset class."""
import sys
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))   # so "import config" works when run from VS Code
import config

EXT = {".jpg", ".jpeg", ".png", ".bmp", ".tif", ".tiff"}
if not config.DATA_DIR.exists():
    sys.exit(f"{config.DATA_DIR} does not exist")
total = 0
for cls in sorted(p for p in config.DATA_DIR.iterdir() if p.is_dir()):
    n = sum(1 for f in cls.rglob("*") if f.suffix.lower() in EXT)
    total += n; print(f"{cls.name:<25} {n:>6} images")
print(f"{'TOTAL':<25} {total:>6}  ->", "OK (>= 1000)" if total >= 1000 else "TOO FEW: assignment requires at least 1000 objects")
