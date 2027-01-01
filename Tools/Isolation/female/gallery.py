"""Build the local gallery and optionally finalize the result table."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from gallery_core import build

if __name__ == "__main__":
    build(Path(__file__).resolve().parent)
