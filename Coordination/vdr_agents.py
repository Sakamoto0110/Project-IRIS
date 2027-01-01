"""Install or verify VDR discovery files in the common parent of the projects."""
import argparse
import hashlib
import json
from pathlib import Path
import re
import sys

HERE = Path(__file__).resolve().parent
# The two original pointers already work in the original location only.
LEGACY = {
    "AGENTS.md": "4d59aa74aab83eeecd98111351d01ce0da686e47e3e6a657cdbcfbb1114dafab",
    "CLAUDE.md": "8aad5ae0604428093c19aa311bbd50171fc1386a2639596386f48eff010f1dd8",
}


def digest(data):
    return hashlib.sha256(data).hexdigest()


def guides():
    folder = HERE / "AgentFiles"
    shared = (folder / "shared.md.in").read_text(encoding="utf-8").strip()
    launcher = (folder / "codex-vdr.cmd.in").read_text(encoding="ascii")
    return {"AGENTS.md": (shared + "\n").encode(),
            "CLAUDE.md": (shared + "\n\n@.resources/AGENTS.md\n").encode(),
            "codex-vdr.cmd": launcher.strip().replace("\n", "\r\n").encode("ascii") + b"\r\n"}


def direct(path):
    if path.is_symlink() or getattr(path, "is_junction", lambda: False)():
        raise ValueError(f"Review the linked path before proceeding: {path}")
    return path


def member(folder, name):
    path = folder
    for part in name.split("/"):
        if not re.fullmatch(r"[a-zA-Z0-9][a-zA-Z0-9_.-]*", part):
            raise ValueError(f"Invalid store path {name}")
        path = direct(path / part)
    return path


def offline_store():
    """Only the optional add-on contains this reviewed subset. Never merge stores."""
    catalog = HERE / "Store"
    manifest = HERE / "VDR-CONTENTS.json"
    if not manifest.exists() and not catalog.exists():
        return {}
    direct(catalog)
    record = json.loads(direct(manifest).read_text(encoding="utf-8"))
    if record["schema"] != "iris.offline-vdr/1" or not record["files"]:
        raise ValueError("Invalid offline VDR inventory")
    files = {}
    for name, expected in record["files"].items():
        data = member(catalog, name).read_bytes()
        if digest(data) != expected:
            raise ValueError(f"Damaged VDR file: {name}")
        files[name] = data
    return files


def compatible(path, expected):
    actual = path.read_bytes().replace(b"\r\n", b"\n")
    if actual == expected.replace(b"\r\n", b"\n"):
        return True
    if path.name not in LEGACY:
        return False
    if path.parent == (Path.home() / "dev").resolve() and digest(actual) == LEGACY[path.name]:
        return True
    # Allow a maintainer to merge the complete portable paragraph into a larger file.
    return expected.strip() in actual


def verify_store(store):
    for name in ("AGENTS.md", "CLAUDE.md", "manifest.json", "tools/vdr.py", "vdr.cmd"):
        if not member(store, name).is_file():
            raise ValueError(f"Missing VDR file {store / name}")
    data = json.loads((store / "manifest.json").read_text(encoding="utf-8-sig"))
    if data["schema_version"] != 1 or not data["categories"]:
        raise ValueError("Unexpected VDR catalog")


def prepare(root, *, install=False):
    root = direct(Path(root).expanduser().absolute()).resolve(strict=True)
    if not root.is_dir() or root == root.parent or (root / ".git").exists():
        raise ValueError("Choose the common parent of the projects outside their Git roots")
    store = direct(root / ".resources")
    payload = offline_store()
    targets = guides()
    pending = []
    # Preflight the entire set before creating any file. Preserve custom instructions.
    for name, content in targets.items():
        path = direct(root / name)
        if path.exists():
            if not path.is_file() or not compatible(path, content):
                raise ValueError(f"Existing instructions or launcher differ: {path}. "
                                 "Keep the original. Use --print to review the portable text.")
        else:
            pending.append(path)
    create_store = not store.exists()
    if not create_store:
        verify_store(store)
        for name, content in payload.items():
            path = member(store, name)
            if not path.is_file() or path.read_bytes() != content:
                raise ValueError(f"Another VDR store already exists at {store}. "
                                 "Use the IRIS repository's vdr_agents.py for a full checkout.")
    elif not install or not payload:
        raise ValueError(f"Missing {store}. Restore VDR or use the offline add-on.")
    else:
        verify_store(HERE / "Store")
    if not install and pending:
        raise ValueError("Missing discovery files: " + ", ".join(p.name for p in pending))
    if install and create_store:
        store.mkdir(exist_ok=False)
        for name, content in payload.items():
            path = member(store, name)
            path.parent.mkdir(parents=True, exist_ok=True)
            with path.open("xb") as target:
                target.write(content)
            if path.read_bytes() != content:
                raise ValueError(f"Review the partial VDR installation: {name}")
    if install:
        for path in pending:
            with path.open("xb") as target:
                target.write(targets[path.name])
            print(f"Created {path.name}")
    verify_store(store)
    for name, content in targets.items():
        if not compatible(direct(root / name), content):
            raise ValueError(f"Review the installed file: {name}")
    print("VDR discovery verified: AGENTS.md, CLAUDE.md, codex-vdr.cmd and .resources")
    print("Use codex-vdr.cmd from inside a member to include the shared parent in Codex CLI.")


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group(required=True)
    group.add_argument("--install", type=Path, metavar="PARENT", help="Create missing files only")
    group.add_argument("--check", type=Path, metavar="PARENT", help="Check the existing layout")
    group.add_argument("--print", dest="show", action="store_true", help="Preview the three files")
    args = parser.parse_args(argv)
    try:
        if args.show:
            for name, content in guides().items():
                print(f"--- {name} ---\n" + content.decode().replace("\r\n", "\n"))
        else:
            prepare(args.install or args.check, install=bool(args.install))
    except (OSError, ValueError, KeyError, TypeError) as exc:
        print(f"VDR setup stopped. {exc}", file=sys.stderr)
        return 1
    return 0


if __name__ == "__main__":
    sys.exit(main())
