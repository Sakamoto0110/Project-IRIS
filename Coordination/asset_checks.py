"""Check reviewed VDR catalog entries and consumer copies without running other projects."""
import hashlib
import json
from pathlib import Path, PurePosixPath
import re


def relative(value):
    path = PurePosixPath(value)
    if (not path.parts or path.is_absolute() or ".." in path.parts or ":" in value
            or "\\" in value or str(path) != value):
        raise ValueError(f"Invalid VDR path {value}")
    return path


def inside(root, path):
    resolved = (root / path).resolve()
    if not resolved.is_relative_to(root):
        raise ValueError(f"VDR path escapes its root: {path}")
    return resolved


class AssetChecks:
    """The reviewed pins travel with IRIS. Either side can be checked independently."""

    def __init__(self, registry, projects, edges):
        self.commit = registry["commit"]
        self.repository = registry["repository"]
        if (self.repository != "Sakamoto0110/vD-Resources"
                or not re.fullmatch("[0-9a-f]{40}", self.commit)):
            raise ValueError("Invalid VDR source")
        self.pins = registry["assets"]
        self.notices = set()
        self.roots = {}
        self.copies = {"vdr": {}}
        self.public = []
        for alias, pin in self.pins.items():
            path = relative(pin["path"])
            if path in self.copies["vdr"] or not re.fullmatch("[0-9a-f]{64}", pin["sha256"]):
                raise ValueError(f"Invalid asset pin for {alias}")
            self.copies["vdr"][path] = alias
            if "notice" in pin:
                notice = pin["notice"]
                if notice not in self.pins or not self.pins[notice]["path"].endswith(".txt"):
                    raise ValueError(f"Missing text notice for {alias}")
                self.notices.add(notice)
        for edge in edges:
            if edge["from"] != "vdr" or edge["state"] != "observed":
                continue
            owner = edge["to"]
            if owner in self.copies or not edge.get("copies"):
                raise ValueError(f"Expected one VDR copy list for {owner}")
            files = self.copies[owner] = {}
            if not edge.get("localOnly"):
                self.public.append(owner)
            for alias, paths in edge["copies"].items():
                if alias not in self.pins or not isinstance(paths, list) or not paths:
                    raise ValueError(f"Invalid asset selection for {owner}: {alias}")
                for value in paths:
                    path = relative(value)
                    if path in files:
                        raise ValueError(f"Duplicate asset in {owner}: {value}")
                    files[path] = alias
                    notice = self.pins[alias].get("notice")
                    if notice:
                        companion = path.with_name(relative(self.pins[notice]["path"]).name)
                        if files.setdefault(companion, notice) != notice:
                            raise ValueError(f"Conflicting notice in {owner}: {companion}")
        if not self.public:
            raise ValueError("No public VDR consumers")
        for owner in self.copies:
            prefix, path = projects[owner]["root"].split("/", 1)
            if prefix != "dev":
                raise ValueError(f"Expected a sibling checkout for {owner}")
            self.roots[owner] = relative(path)

    def check_manifest(self, store):
        manifest = json.loads(inside(store, "manifest.json").read_text(encoding="utf-8-sig"))
        if manifest["schema_version"] != 1:
            raise ValueError("Unsupported VDR manifest")
        items = [item for group in manifest["categories"].values() for item in group["items"]]
        for alias, pin in self.pins.items():
            selected = [item for item in items if alias in item["aliases"]]
            notice = self.pins[pin["notice"]]["path"] if "notice" in pin else None
            if (len(selected) != 1 or selected[0].get("license_file") != notice
                    or any(selected[0].get(key) != pin.get(key)
                           for key in ("path", "sha256", "license"))):
                raise ValueError(f"VDR catalog changed for {alias}. Review the pin and terms.")

    def verify(self, root, target=None, *, all_projects=False):
        root = Path(root).resolve()
        owners = list(self.copies) if all_projects else self.public
        if target is not None:
            owners = [target]
        total = normalized = 0
        for owner in owners:
            if owner not in self.copies:
                raise ValueError(f"No VDR checks for {owner}. Choose from {', '.join(self.copies)}")
            folder = inside(root, self.roots[owner])
            if owner == "vdr":
                self.check_manifest(folder)
            for path, alias in self.copies[owner].items():
                file = inside(folder, path)
                if not file.is_file():
                    raise ValueError(f"{owner}: missing {path} ({alias})")
                data = file.read_bytes()
                expected = self.pins[alias]["sha256"]
                if hashlib.sha256(data).hexdigest() != expected:
                    # Git can expand line endings in license text on Windows.
                    if (alias not in self.notices
                            or hashlib.sha256(data.replace(b"\r\n", b"\n")).hexdigest() != expected):
                        raise ValueError(f"{owner}: SHA-256 mismatch for {path} ({alias})")
                    print(f"  {owner}: {path} matches after CRLF to LF conversion in memory")
                    normalized += 1
                total += 1
            print(f"{owner} | files verified: {len(self.copies[owner])}")
        print(f"VDR reference {self.commit[:12]} | files: {total}, byte-identical: {total - normalized}, "
              f"notices with line-ending differences: {normalized}")
        return total
