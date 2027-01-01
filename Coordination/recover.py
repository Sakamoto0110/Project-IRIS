"""Recover Project IRIS from an extracted release kit, without contacting a remote."""
import argparse
import hashlib
import importlib.util
import json
import os
from pathlib import Path
import re
import stat
import subprocess
import sys
from zipfile import BadZipFile, ZipFile


KIT = Path(__file__).resolve().parent
PAYLOAD = {
    "LICENSE", "README.md", "recover.py", "snapshot.json", "Project-IRIS.bundle",
    "Sources-and-Lumen-LFS.zip", "CatgirlsStudio-legacy.patch", "CatgirlsStudio-legacy.zip",
}
ORIGIN = "https://github.com/Sakamoto0110/Project-IRIS.git"


def require(condition, message):
    if not condition:
        raise ValueError(message)


def digest(path):
    with path.open("rb") as stream:
        return hashlib.file_digest(stream, "sha256").hexdigest()


def check_kit(kit):
    manifest = kit / "CONTENTS.sha256"
    require(manifest.is_file(), "Extract the complete Offline ZIP first. Missing CONTENTS.sha256.")
    seen = set()
    for line in manifest.read_text(encoding="ascii").splitlines():
        expected, name = line.split("  ", 1)
        require(name in PAYLOAD and name not in seen and re.fullmatch("[a-f0-9]{64}", expected),
                "Unexpected or duplicate entry in CONTENTS.sha256")
        source = kit / name
        require(source.is_file() and not source.is_symlink() and digest(source) == expected,
                f"Missing or damaged kit file {name}")
        seen.add(name)
    require(seen == PAYLOAD, "Incomplete CONTENTS.sha256")
    snapshot = json.loads((kit / "snapshot.json").read_text(encoding="utf-8"))
    require(snapshot["schema"] == "iris.offline/1", "Unsupported offline kit format")
    return snapshot


def check_names(archive, roots):
    """Only accept ordinary files and directories below known top-level repositories."""
    seen = set()
    for entry in archive.infolist():
        require(entry.orig_filename == entry.filename, "Non-canonical archive member")
        name = entry.filename.removesuffix("/")
        parts = name.split("/")
        require(parts[0] in roots and all(p and p not in (".", "..") and
                not p.endswith((" ", ".")) and not re.search(r'[\\:<>"|?*]', p) for p in parts)
                and not stat.S_ISLNK(entry.external_attr >> 16), f"Invalid archive path {name}")
        require(name.casefold() not in seen, f"Duplicate archive path {name}")
        seen.add(name.casefold())


def local_environment():
    # Isolate the recovery process from a caller's index, Git directory and remote settings.
    for name in list(os.environ):
        if name.startswith("GIT_"):
            del os.environ[name]
    os.environ.update(GIT_ALLOW_PROTOCOL="file", GIT_TERMINAL_PROMPT="0",
                      GIT_CONFIG_NOSYSTEM="1", GIT_CONFIG_GLOBAL=os.devnull,
                      GIT_LFS_SKIP_SMUDGE="1")


def git(folder, *args):
    return subprocess.check_output(["git", "-C", str(folder), *args], encoding="utf-8").strip()


def hydrate(game, expected):
    git(game, "lfs", "install", "--local")
    git(game, "lfs", "checkout")
    git(game, "lfs", "fsck")
    lines = git(game, "-c", "core.quotePath=false", "lfs", "ls-files", "--long").splitlines()
    require(len(lines) == expected["files"], "Unexpected Lumen LFS file count")
    verified = set()
    for line in lines:
        row = re.fullmatch(r"([0-9a-f]{64}) \* (.+)", line)
        require(row, f"Missing LFS content or unresolved pointer: {line}")
        oid, name = row.groups()
        path = game / name
        require(path.resolve().is_relative_to(game.resolve()) and digest(path) == oid,
                f"Incorrect Lumen file {name}")
        verified.add(oid)
    require(len(verified) == expected["objects"], "Unexpected number of Lumen LFS objects")
    print(f"Verified {len(lines)} Lumen files from {len(verified)} LFS objects.", flush=True)


def recover(kit, root, snapshot, with_changes):
    require(not root.exists() and not root.is_symlink(),
            f"Destination already exists. Choose a new folder: {root}")
    local_environment()
    print(git(kit, "--version"), git(kit, "lfs", "version"), flush=True)
    with ZipFile(kit / "Sources-and-Lumen-LFS.zip") as archive:
        check_names(archive, snapshot["sources"]["roots"])
        root.mkdir(parents=True, exist_ok=False)
        print(f"Extracting the source checkouts to {root}", flush=True)
        archive.extractall(root)
    iris = root / "Project-IRIS"
    git(root, "clone", "--quiet", "--branch", "main", str(kit / "Project-IRIS.bundle"), str(iris))
    require(git(iris, "rev-parse", "HEAD") == snapshot["irisCommit"], "Unexpected IRIS revision")
    git(iris, "remote", "set-url", "origin", ORIGIN)
    git(iris, "fsck", "--full", "--no-dangling")
    spec = importlib.util.spec_from_file_location("iris_sources", iris / "Coordination/restore.py")
    sources = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(sources)
    require(sources.SOURCES == snapshot["sources"], "Bundle and kit disagree on project versions")
    hydrate(root / "Lumen", snapshot["lumenLfs"])
    entries = list(sources.selection(None))
    for relative, commit in entries:
        folder = root / relative
        git(folder, "fsck", "--full", "--no-dangling")
        # Refresh timestamps from this extraction without replacing or staging source files.
        git(folder, "-c", "core.safecrlf=false", "update-index", "--refresh")
        sources.inspect(folder, commit, False)
        print(f"Verified {relative} at {commit[:12]}", flush=True)
    if with_changes:
        for relative, commit in entries:
            if relative.name in sources.SOURCES["changes"]:
                folder = root / relative
                sources.apply_change(folder, commit)
                sources.inspect(folder, commit, True)
                print(f"Staged and verified {relative.name} changes.", flush=True)
    print(f"Recovered Project IRIS and {len(entries)} source checkouts.")
    print(f"Open {iris / 'Docs/Continuity/README.md'}")
    print("Toolchains, external SDKs, builds and application tests are separate.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("destination", type=Path, nargs="?", help="A new directory outside the kit")
    parser.add_argument("--local-pixie", action="store_true", help="Stage both Pixie development patches")
    parser.add_argument("--verify-only", action="store_true", help="Check the kit files without restoring")
    args = parser.parse_args(argv)
    if args.verify_only and (args.destination or args.local_pixie):
        parser.error("Use --verify-only by itself.")
    if not args.verify_only and not args.destination:
        parser.error("Supply a new destination or use --verify-only.")
    if sys.version_info < (3, 12):
        parser.error("Use Python 3.12 or newer.")
    try:
        print("Checking the release payload...", flush=True)
        snapshot = check_kit(KIT)
        print(f"Kit verified: {snapshot['version']} at {snapshot['irisCommit']}", flush=True)
        if not args.verify_only:
            recover(KIT, args.destination.expanduser().absolute(), snapshot, args.local_pixie)
    except (OSError, ValueError, KeyError, BadZipFile, subprocess.CalledProcessError) as exc:
        print(f"Recovery stopped. {exc}", file=sys.stderr)
        print("Keep any partial output. Check the kit and prerequisites before retrying in a new folder.",
              file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
