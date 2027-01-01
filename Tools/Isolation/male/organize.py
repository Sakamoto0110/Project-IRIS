"""Initialize the pilot and its single-field selection folders."""
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from organize_core import organize

if __name__ == "__main__":
    organize(Path(__file__).resolve().parent.name)
