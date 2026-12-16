"""Bundled adapters are regular Python files, just like an external model."""
from pathlib import Path

ROOT = Path(__file__).parent
ADAPTERS = {
    "top-band": ROOT / "top_band.py",
    "text-regions": ROOT / "text_regions.py",
    "tesseract": ROOT / "tesseract_rules.py",
}
