"""Refresh the male gallery until stopped or all local work has finished."""
import json
from pathlib import Path
from subprocess import run
import sys
from time import sleep

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline import inputs

args = inputs()
stage = args.stage
progress = stage / "enhance/progress.jsonl"
while not (stage / "end-gallery").exists():
    run([sys.executable, "-B", str(Path(__file__).with_name("gallery.py")),
         str(stage), str(args.root)], check=True)
    if (stage / "api-done.txt").exists() and progress.exists():
        lines = progress.read_text("utf-8").splitlines()
        if lines and json.loads(lines[-1]).get("state") == "complete":
            break
    sleep(15)
