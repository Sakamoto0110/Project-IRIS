"""Restore the reviewed public sources in independent, detached Git checkouts."""
import argparse
import hashlib
import json
import os
from pathlib import Path
import re
import subprocess
import sys

HERE = Path(__file__).resolve().parent
SOURCES = json.loads((HERE / "sources.json").read_text(encoding="utf-8"))
FAMILIES = ("CatgirlsWorkspace", "PixieEngineWorkspace", "Lumen", "NekoLib")


def require(condition, message):
    if not condition:
        raise ValueError(message)


def git(where, *args):
    # LFS content is a separate transfer, particularly for the game.
    env = dict(os.environ, GIT_LFS_SKIP_SMUDGE="1", GIT_TERMINAL_PROMPT="0")
    for name in ("GIT_DIR", "GIT_WORK_TREE", "GIT_INDEX_FILE", "GIT_OBJECT_DIRECTORY",
                 "GIT_ALTERNATE_OBJECT_DIRECTORIES", "GIT_COMMON_DIR"):
        env.pop(name, None)
    return subprocess.check_output(["git", "--no-optional-locks", "-C", str(where), *args],
                                   env=env, encoding="utf-8").strip()


def selection(only):
    for family in only or FAMILIES:
        if family == "VDR":
            store = json.loads((HERE / "assets.json").read_text(encoding="utf-8"))
            require(store["schema"] == "iris.assets/1"
                    and store["repository"] == "Sakamoto0110/vD-Resources"
                    and re.fullmatch("[0-9a-f]{40}", store["commit"]), "Invalid VDR selection")
            yield Path(".resources"), store["commit"]
            continue
        root = SOURCES["roots"][family]
        for name, commit in [(family, root["commit"]), *root.get("members", {}).items()]:
            require(re.fullmatch("[A-Za-z][A-Za-z0-9]+", name), f"Unexpected repository {name}")
            require(re.fullmatch("[0-9a-f]{40}", commit), f"Invalid commit for {name}")
            yield Path(family) if name == family else Path(family, name), commit


def verify_composition(folder):
    entry = SOURCES["roots"].get(folder.name, {})
    if "members" in entry:
        composition = json.loads((folder / "composition.json").read_text(encoding="utf-8-sig"))
        actual = {item["folder"]: item["commit"] for item in composition["sources"]}
        require(actual == entry["members"] and len(actual) == len(composition["sources"]),
                f"{folder.name} composition differs from sources.json")


def change(name, commit):
    spec = SOURCES["changes"][name]
    require(commit == spec["base"], f"Wrong base for {name}")
    patch = HERE.parent / "Continuity" / "Changes" / (name + ".patch")
    require(hashlib.sha256(patch.read_bytes()).hexdigest() == spec["sha256"],
            f"Patch digest mismatch for {name}")
    return spec, str(patch)


def apply_change(folder, commit):
    """Stage the reviewed patch in a freshly restored, clean member."""
    spec, patch = change(folder.name, commit)
    git(folder, "apply", "--check", "--index", "--whitespace=nowarn", patch)
    git(folder, "apply", "--index", "--whitespace=nowarn", patch)
    require(git(folder, "write-tree") == spec["tree"], f"Tree mismatch for {folder.name}")


def acquire(folder, commit, with_changes):
    folder.mkdir(parents=True, exist_ok=False)
    git(folder, "init", "--quiet")
    repository = "vD-Resources" if folder.name == ".resources" else folder.name
    git(folder, "remote", "add", "origin", f"https://github.com/Sakamoto0110/{repository}.git")
    git(folder, "fetch", "--quiet", "--depth=1", "--no-tags", "origin", commit)
    git(folder, "checkout", "--quiet", "--detach", commit)
    verify_composition(folder)
    if with_changes:
        apply_change(folder, commit)


def inspect(folder, commit, with_changes):
    require((folder / ".git").exists(), f"Missing checkout {folder}")
    require(Path(git(folder, "rev-parse", "--show-toplevel")).resolve() == folder.resolve(),
            f"Unexpected checkout {folder}")
    require(git(folder, "rev-parse", "HEAD") == commit, f"Different HEAD in {folder.name}")
    verify_composition(folder)
    expected = change(folder.name, commit)[0]["tree"] if with_changes else "HEAD"
    # Reject both staged and unstaged changes outside the selected source tree.
    git(folder, "diff", "--quiet", "--cached", expected, "--")
    git(folder, "diff", "--quiet", "--")
    unknown = git(folder, "ls-files", "--others", "--exclude-standard")
    require(not unknown, f"Untracked paths in {folder.name}. Review git status.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    mode = parser.add_mutually_exclusive_group()
    mode.add_argument("--restore", type=Path, metavar="NEW_DIRECTORY")
    mode.add_argument("--check", type=Path, metavar="EXISTING_DIRECTORY")
    parser.add_argument("--only", choices=(*FAMILIES, "VDR"))
    parser.add_argument("--with-vdr", action="store_true",
                        help="Include the separate public vD-Resources checkout in .resources")
    parser.add_argument("--local-pixie", action="store_true",
                        help="Include the two reviewed work-in-progress patches in a new restoration")
    args = parser.parse_args(argv)
    if args.local_pixie and args.only not in (None, "PixieEngineWorkspace"):
        parser.error("--local-pixie requires the Pixie workspace")
    root = args.restore or args.check
    current = "Source inventory"
    try:
        families = [args.only] if args.only else list(FAMILIES)
        if args.with_vdr and "VDR" not in families:
            families.append("VDR")
        entries = list(selection(families))
        if args.local_pixie:
            for name, commit in entries:
                if name.name in SOURCES["changes"]:
                    change(name.name, commit)
        if args.restore:
            root.mkdir(parents=True, exist_ok=False)
        for name, commit in entries:
            current = name.as_posix()
            changes = args.local_pixie and name.name in SOURCES["changes"]
            print(current, commit, "+ staged changes" if changes else "", flush=True)
            if root:
                if args.restore:
                    acquire(root / name, commit, changes)
                inspect(root / name, commit, changes)
        if root and "VDR" in families:
            from vdr_agents import prepare
            current = "VDR agent discovery"
            prepare(root, install=bool(args.restore))
    except (OSError, subprocess.CalledProcessError, KeyError, ValueError) as exc:
        print(f"{current} failed. {exc}", file=sys.stderr)
        print("Keep any partial checkout. Inspect git status before trying a new directory.",
              file=sys.stderr)
        return 1
    noun = "source" if len(entries) == 1 else "sources"
    print(f"{len(entries)} {noun} {'verified' if root else 'listed'}. "
          "LFS objects, SDKs, dependencies, builds and runtime behavior require separate checks.")
    return 0


if __name__ == "__main__":
    sys.exit(main())
