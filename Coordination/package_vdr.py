"""Build the optional five-asset VDR companion from the reviewed public Git revision."""
import argparse
import hashlib
import json
from pathlib import Path
import subprocess
import sys
import tempfile
from zipfile import ZipFile, ZipInfo, ZIP_DEFLATED

from asset_checks import AssetChecks
from vdr_agents import digest, member

HERE = Path(__file__).resolve().parent
TEMPLATES = HERE / "AgentFiles"
NAME = "Project-IRIS-1.0.0-VDR"
TOOLS = ("vdr.py", "gen_manifest.py", "materials.py", "packtags.py")


def read(name):
    return json.loads((HERE / name).read_text(encoding="utf-8"))


def encoded(value):
    return (json.dumps(value, ensure_ascii=False, indent=2) + "\n").encode()


def checked_replace(text, old, new):
    if text.count(old) != 1:
        raise ValueError(f"Review the upstream implementation of {old!r}")
    return text.replace(old, new)


def adapt(name, source):
    """Keep VDR's own resolver and copy logic. Limit operations to the offline selection."""
    text = source.decode("utf-8")
    if name == "gen_manifest.py":
        text = checked_replace(text, "from PIL import Image\n", "")
        text = checked_replace(text, "            with Image.open(abspath) as im:",
                               "            from PIL import Image\n            with Image.open(abspath) as im:")
    if name == "vdr.py":
        text = checked_replace(text, "    args = build_parser().parse_args()", '''    commands = ("get", "search", "exists", "info", "list", "tags", "sets", "cp")
    if len(sys.argv) == 1 or sys.argv[1] not in commands:
        print("IRIS offline VDR | available commands: " + ", ".join(commands))
        return 0 if len(sys.argv) == 1 or sys.argv[1] in ("--help", "-h") else 2
    args = build_parser().parse_args()''')
    return text.encode()


def public_records():
    registry = read("assets.json")
    projects = read("projects.json")["projects"]
    edges = [row for row in read("relations.json")["relations"]
             if row["from"] == "vdr" and row["state"] == "observed" and not row.get("localOnly")]
    public = {name: {"root": projects[name]["root"]} for name in ["vdr", *(r["to"] for r in edges)]}
    return {"registry": registry, "projects": public, "edges": edges}


def make_store(repo, store, records):
    registry = records["registry"]
    checks = AssetChecks(registry, records["projects"], records["edges"])
    if len(checks.pins) != 5 or sum(len(checks.copies[p]) for p in checks.public) != 21:
        raise ValueError("Review the selection before building another release")

    def blob(path):
        return subprocess.check_output(["git", "-C", str(repo), "show", f"{checks.commit}:{path}"])

    def put(path, data):
        file = member(store, path)
        file.parent.mkdir(exist_ok=True, parents=True)
        with file.open("xb") as out:
            out.write(data)

    catalog = json.loads(blob("manifest.json"))
    paths = {pin["path"]: pin["sha256"] for pin in checks.pins.values()}
    categories = {}
    raw = {}
    for category, group in catalog["categories"].items():
        items = [item for item in group["items"] if item["path"] in paths]
        if items:
            categories[category] = {"description": group["description"], "items": items}
        for item in items:
            if item["derivation"] != "copy" or not item["source"].startswith("raw/"):
                raise ValueError("Review the source of " + item["path"])
            raw[item["source"]] = paths[item["path"]]
    # Read only the pinned Git blobs. Never package the working tree, caches or vendor folders.
    for path, expected in {**paths, **raw}.items():
        data = blob(path)
        if digest(data) != expected:
            raise ValueError(f"Unexpected source content: {path}")
        put(path, data)
    raw_items = [item for item in catalog["raw"]["items"] if item["path"] in raw]
    if len(raw_items) != 5:
        raise ValueError("Missing VDR source records")
    subset = {"schema_version": 1, "generated": catalog["generated"], "categories": categories,
              "raw": {"description": catalog["raw"]["description"], "items": raw_items},
              "sources": {"description": "", "items": []},
              "layout": {"categories": sorted(categories)}, "packs": {"description": "", "items": []}}
    put("manifest.json", encoded(subset))
    # The upstream validator loads this tag dictionary even when no packs are selected.
    put("packs/vocabulary.json", blob("packs/vocabulary.json"))
    for name in TOOLS:
        put("tools/" + name, adapt(name, blob("tools/" + name)))
    for name in ("vdr", "vdr.cmd"):
        launcher = blob(name).replace(b'python "', b'python -B "').replace(b'py "', b'py -B "')
        if name.endswith(".cmd"):
            launcher = launcher.replace(b"\r\n", b"\n").replace(b"\n", b"\r\n")
        put(name, launcher)
    put("AGENTS.md", (TEMPLATES / "store.md.in").read_bytes())
    put("CLAUDE.md", b"@AGENTS.md\n")
    put("README.md", b"# IRIS offline VDR\n\nSee [the five assets](MANIFEST.md) and [usage](AGENTS.md).\n")
    put("LICENSE", (HERE.parent / "LICENSE").read_bytes())
    # Render the subset with VDR's own generator. No installation or network is needed at runtime.
    script = """import json, sys
sys.path.insert(0, 'tools')
import gen_manifest as g
doc = json.loads(open('manifest.json', encoding='utf-8').read())
errors = g.validate(doc)
if errors:
    raise ValueError(errors)
with open('MANIFEST.md', 'x', encoding='utf-8', newline='\\n') as out:
    out.write(g.render_md(doc) + '\\n')
"""
    subprocess.run([sys.executable, "-I", "-B", "-c", script], cwd=store, check=True)
    subprocess.run([sys.executable, "-B", "tools/gen_manifest.py", "--check"], cwd=store, check=True)
    checks.check_manifest(store)
    for command in (["get", "neko-purple-light"], ["get", "inter-regular.ttf"]):
        subprocess.run([sys.executable, "-B", "-S", "tools/vdr.py", *command], cwd=store, check=True)


def build(repo, output):
    output.mkdir(exist_ok=True, parents=True)
    archive = output / (NAME + ".zip")
    checksum = output / (NAME + ".sha256")
    if archive.exists() or checksum.exists():
        raise ValueError("Choose a new output directory for this build")
    records = public_records()
    with tempfile.TemporaryDirectory(prefix="iris-vdr-") as temp:
        stage = Path(temp)
        store = stage / "Store"
        make_store(repo, store, records)
        files = {p.relative_to(store).as_posix(): digest(p.read_bytes())
                 for p in sorted(store.rglob("*")) if p.is_file()}
        allowed = {"manifest.json", "MANIFEST.md", "README.md", "AGENTS.md", "CLAUDE.md",
                   "LICENSE", "packs/vocabulary.json", "vdr", "vdr.cmd",
                   "raw/inter/Inter-Regular.ttf", "raw/inter/LICENSE.txt",
                   "raw/neko-logo/Neko_Logo_Purple.ico", "raw/neko-logo/Neko_Logo_PurpleLight.ico",
                   "raw/neko-logo/Neko_Logo_PurpleLight.png"}
        allowed.update("tools/" + name for name in TOOLS)
        allowed.update(pin["path"] for pin in records["registry"]["assets"].values())
        if set(files) != allowed:
            raise ValueError(f"Review the offline store inventory: {sorted(files)}")
        (stage / "VDR-CONTENTS.json").write_bytes(encoded({
            "schema": "iris.offline-vdr/1", "commit": records["registry"]["commit"], "files": files}))
        (stage / "receivers.json").write_bytes(encoded(records))
        for src in (HERE / "vdr_agents.py", HERE / "asset_checks.py", HERE.parent / "LICENSE",
                    TEMPLATES / "README.md", TEMPLATES / "check_copies.py"):
            (stage / src.name).write_bytes(src.read_bytes())
        (stage / "AgentFiles").mkdir()
        for name in ("shared.md.in", "codex-vdr.cmd.in"):
            (stage / "AgentFiles" / name).write_bytes((TEMPLATES / name).read_bytes())
        with ZipFile(archive, "x") as package:
            for file in sorted(stage.rglob("*")):
                if file.is_file():
                    info = ZipInfo(file.relative_to(stage).as_posix(), date_time=(2027, 1, 1, 0, 0, 0))
                    info.external_attr = (0o100755 if file.name == "vdr" else 0o100644) << 16
                    package.writestr(info, file.read_bytes(), compress_type=ZIP_DEFLATED, compresslevel=9)
    with archive.open("rb") as stream:
        sha = hashlib.file_digest(stream, "sha256").hexdigest()
    with checksum.open("x", encoding="ascii", newline="\n") as out:
        out.write(f"{sha}  {archive.name}\n")
    print(f"{sha}  {archive.name} ({archive.stat().st_size} bytes)")


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("repository", type=Path, help="Local Git checkout of vD-Resources")
    parser.add_argument("output", type=Path, help="New output location")
    args = parser.parse_args()
    build(args.repository, args.output)
