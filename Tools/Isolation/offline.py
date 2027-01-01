"""Argument handling and report publication shared by the local isolation tools."""

import argparse
import hashlib
import json
import os
from pathlib import Path
from tempfile import NamedTemporaryFile


def inputs(*flags, approvals=False, table_digest=False, stage_only=False):
    parser = argparse.ArgumentParser(description="Work with one trusted local Iris study.")
    parser.add_argument("stage", type=Path, help="Local run state for this cohort")
    if not stage_only:
        parser.add_argument("root", type=Path, help="Working copy of isolation or isolation-male")
    for flag in flags:
        parser.add_argument("--" + flag, action="store_true")
    if approvals:
        parser.add_argument("approved", nargs="*", help="Accepted three-digit study numbers")
    if table_digest:
        parser.add_argument("--source-sha256", required=True, help="Approved digest of the initial results.csv")
    args = parser.parse_args()
    if not __debug__:
        parser.error("Keep Python assertions enabled for study validation.")
    for name in ("stage",) if stage_only else ("stage", "root"):
        path = getattr(args, name).resolve()
        if not path.is_dir():
            parser.error(f"Expected an existing {name} directory at {path}")
        setattr(args, name, path)
    if not stage_only and (args.stage == args.root or args.stage.is_relative_to(args.root)
                           or args.root.is_relative_to(args.stage)):
        parser.error("Use separate directories for run state and the study.")
    return args


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def publish(stage, root, name, text):
    """Replace only an unchanged output previously published by this stage."""
    target = root / name
    marker = stage / ("owner-" + name + ".json")
    if target.is_symlink() or target.parent != root:
        raise ValueError(f"Invalid output path {target}")
    if target.exists():
        if not marker.exists() or read(marker) != {
            "path": str(target),
            "sha256": hashlib.sha256(target.read_bytes()).hexdigest(),
        }:
            raise FileExistsError(f"Preserve the existing file before rebuilding {target}")
    data = text.encode("utf-8")
    with NamedTemporaryFile(dir=root, delete=False, suffix=".pending") as draft:
        draft.write(data)
    os.replace(draft.name, target)
    marker.write_text(json.dumps({"path": str(target), "sha256": hashlib.sha256(data).hexdigest()}),
                      encoding="utf-8")
