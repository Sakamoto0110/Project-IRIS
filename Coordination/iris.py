"""Read the Iris map, stage local tools or open the character workshop."""
import argparse
import hashlib
import importlib.util
import json
import os
import shutil
import subprocess
import sys
import tempfile
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from zipfile import ZipFile, BadZipFile

from asset_checks import AssetChecks
import vdr_agents

HERE = Path(__file__).resolve().parent
ROOTS = {"iris": HERE.parent, "dev": HERE.parent.parent, "pictures": Path.home() / "Pictures",
         "programs": Path(os.environ.get("ProgramFiles", "C:/Program Files"))}


def require(ok, message):
    if not ok:
        raise ValueError(message)


def local(value):
    prefix, tail = value.split("/", 1)
    root = ROOTS[prefix].resolve()
    result = (root / tail).resolve()
    require(result.is_relative_to(root), f"Path outside {prefix}")
    return result


def read(path):
    return json.loads(path.read_text(encoding="utf-8-sig"))


def manifest(name):
    data = read(HERE / (name + ".json"))
    require(data["schema"] == f"iris.{name}/1", f"Unsupported {name} schema")
    return data


def amount(value):
    number = Decimal(str(value))
    require(number.is_finite() and number >= 0 and number == number.quantize(Decimal("0.01")),
            "Use a nonnegative USD amount with up to two decimal places")
    return format(number, ".2f")


def validate_provider(provider):
    require(provider["availability"] in ("available", "unavailable", "unknown"), "Bad availability")
    require(provider["use"] in ("paused", "eligible"), "Bad use policy")
    b = provider["balance"]
    if b is None:
        return
    require(b["currency"] == "USD" and b["source"] in ("owner", "billing-overview"), "Bad balance source")
    at = datetime.fromisoformat(b["observedAt"])
    require(at.utcoffset() is not None, "Record the observation time with a UTC offset")
    amount(b["amount"])
    if b.get("nextExpiry"):
        exp = b["nextExpiry"]
        require(date.fromisoformat(exp["date"]) >= at.date(), "Expiry precedes observation")
        require(Decimal(amount(exp["amount"])) <= Decimal(b["amount"]), "Expiry exceeds balance")


def provider_state():
    path = HERE / "provider.local.json"
    if path.exists():
        original = path.read_bytes()
        provider = json.loads(original.decode("utf-8-sig"))
    else:
        original = None
        provider = manifest("resources")["providers"]["openai"]
    validate_provider(provider)
    return path, original, provider


def update_api(options):
    """Record an explicit observation or owner decision, never a payment or dispatch."""
    path, original, provider = provider_state()
    now = datetime.now().astimezone().isoformat(timespec="seconds")
    require(bool(options.expires) == bool(options.expiring), "Supply both --expires and --expiring")
    if options.balance is None:
        require(not (options.source or options.expires), "Provide --balance with observation details")
    else:
        balance = {"currency": "USD", "amount": amount(options.balance),
                   "source": options.source or "owner", "observedAt": now, "nextExpiry": None}
        if options.expires:
            balance["nextExpiry"] = {"amount": amount(options.expiring), "date": options.expires}
        provider["balance"] = balance
    for field in ("availability", "use"):
        value = getattr(options, field)
        if value:
            provider[field] = value
            provider[field + "Source"] = "Owner instruction recorded at " + now
    validate_provider(provider)
    if any((options.availability, options.use, options.balance)):
        temp = None
        try:
            with tempfile.NamedTemporaryFile(mode="w", encoding="utf-8", dir=HERE,
                                             suffix=".tmp", delete=False) as out:
                temp = Path(out.name)
                json.dump(provider, out, ensure_ascii=False, indent=2)
                out.write("\n")
            require((path.read_bytes() if path.exists() else None) == original,
                    "Concurrent edit detected. Re-read before updating.")
            temp.replace(path)
        finally:
            if temp and temp.exists():
                temp.unlink()
    return provider


def show_api(provider):
    b = provider["balance"]
    print(f"OpenAI Images | availability {provider['availability']} | use {provider['use']}")
    if b is None:
        print("No local credit observation. No live inquiry or spending authorization.")
        return
    print(f"Last observation USD {b['amount']} | {b['source']} | {b['observedAt']}")
    expiry = b.get("nextExpiry")
    if expiry:
        print(f"Next expiry at observation: USD {expiry['amount']} on {expiry['date']}")
    print("Shared organization credit. No live inquiry or spending authorization.")


class Map:
    def __init__(self):
        registry = manifest("projects")
        self.projects = registry["projects"]
        self.workspaces = registry["workspaces"]
        self.resources = manifest("resources")
        self.tools = self.resources["tools"]
        self.artifacts = self.resources["artifacts"]
        self.edges = manifest("relations")["relations"]
        self.plans = manifest("pipelines")["pipelines"]
        _, _, self.provider = provider_state()
        self.resources["providers"]["openai"] = self.provider
        self.validate()
        self.assets = AssetChecks(manifest("assets"), self.projects, self.edges)

    def scope(self, project):
        record = self.projects[project]
        shared = [] if record.get("status") == "context-only" else self.resources["sharedTools"]
        return set(record["tools"] + shared)

    def validate(self):
        validate_provider(self.provider)
        known = set(self.projects) | set(self.workspaces)
        for key, project in self.projects.items():
            require(self.scope(key) <= self.tools.keys(), f"Unknown tool in {key}")
            if "workspace" in project:
                require(project["workspace"] in self.workspaces, f"Unknown parent of {key}")
        for name in self.resources["disabledTools"]:
            require(name in self.tools, f"Unknown disabled tool {name}")
        for key, tools in self.resources["disabledByProject"].items():
            require(set(tools) <= self.scope(key), f"Unknown local restriction in {key}")
        for key, spec in self.tools.items():
            require(sum(prop in spec for prop in ("command", "module", "provider", "manual", "path", "paths")) == 1,
                    f"Expected one locator for {key}")
            if "provider" in spec:
                require(spec["provider"] in self.resources["providers"], f"Unknown provider for {key}")
        for edge in self.edges:
            require({edge["from"], edge["to"]} <= known, f"Unknown endpoint in {edge}")
            require(edge["state"] in ("observed", "review", "derived", "historical", "proposed"),
                    "Unknown relationship state")
        for key, plan in self.plans.items():
            require(plan["stage"] in ("documented", "deferred") and plan["steps"], key)
            for step in plan["steps"]:
                owner = step["project"]
                require(self.projects[owner].get("status") != "context-only", f"{owner} has no active route")
                require(set(step["tools"]) <= self.scope(owner), f"{key}: tool outside {owner} scope")
                require(set(step["inputs"]) <= self.artifacts.keys(), f"{key}: unknown input")

    def tool_status(self, owner, name):
        r = self.resources
        if self.projects[owner].get("status") == "context-only":
            return "context only"
        if name in r["disabledTools"] or name in r["disabledByProject"].get(owner, []):
            return "disabled"
        spec = self.tools[name]
        if "provider" in spec:
            p = r["providers"][spec["provider"]]
            if p["use"] == "paused" or p["availability"] == "unavailable":
                return "paused" if p["use"] == "paused" else "unavailable"
            return "review current availability, credit and authorized job scope"
        if "manual" in spec:
            return "review " + spec["manual"]
        if "command" in spec:
            return "found" if shutil.which(spec["command"]) else "missing"
        if "module" in spec:
            return "found" if importlib.util.find_spec(spec["module"]) else "missing"
        paths = spec.get("paths") or [spec["path"]]
        if not all(local(path).exists() for path in paths):
            return "missing"
        if "selector" in spec:
            selected = read(local(spec["selector"]))["sdkId"]
            if not selected or read(local(spec["path"]))["sdkId"] != selected:
                return "wrong SDK"
        return "found"

    def project(self, key):
        p = self.projects[key]
        print(p["label"], "|", local(p["root"]))
        print(p["role"])
        if key == "vdr":
            print(f"  https://github.com/{self.assets.repository}/tree/{self.assets.commit}")
            print("  Use plan asset-review before adoption and assets <project> to verify copies.")
        for tool in sorted(self.scope(key)):
            print(f"  {tool}: {self.tool_status(key, tool)}")
        for e in self.edges:
            if {key, p.get("workspace")} & {e["from"], e["to"]}:
                print(f"  {e['from']} -> {e['to']} [{e['state']}] {e['delivers']}")

    def plan(self, name):
        route = self.plans[name]
        print(f"{name} | {route['stage']} | {route['goal']}")
        blocked = route["stage"] == "deferred"
        review = False
        for i, step in enumerate(route["steps"], 1):
            key = step["project"]
            print(f"  {i}. {key} | {step['action']}")
            project = self.projects[key]
            if not (local(project["root"]) / project["anchor"]).is_file():
                print("     missing project anchor")
                blocked = True
            for tool in step["tools"]:
                status = self.tool_status(key, tool)
                if status.startswith("review"):
                    review = True
                elif status != "found":
                    blocked = True
                print(f"     {tool}: {status}")
            for asset in step["inputs"]:
                exists = local(self.artifacts[asset]["path"]).exists()
                print(f"     {asset}: {'found' if exists else 'missing'}")
                blocked |= not exists
        print("Acceptance:", route["acceptance"])
        state = "DEFERRED" if route["stage"] == "deferred" else "BLOCKED" if blocked else "REVIEW" if review else "INPUTS FOUND"
        print(state + " | Planning only. No step executed.")
        return 2 if blocked else 3 if review else 0

    def check(self):
        """Read local proof only. Membership and package pins are consumer specific."""
        files = 0
        for key, record in self.projects.items():
            require((local(record["root"]) / record["anchor"]).is_file(), f"Missing {key} anchor")
        for edge in self.edges:
            require(local(edge["proof"]).is_file(), "Missing proof " + edge["proof"])
        for name, spec in self.artifacts.items():
            require(local(spec["path"]).is_file(), f"Missing artifact {name}")
        self.assets.verify(ROOTS["dev"], all_projects=True)
        vdr_agents.prepare(ROOTS["dev"])
        for wid, workspace in self.workspaces.items():
            root = local(workspace["root"])
            workplace = read(root / workspace["contract"])
            composition = read(root / workspace["composition"])
            members = {k for k, p in self.projects.items() if p.get("workspace") == wid}
            require(workplace["id"] == wid and members == {x["profileId"] for x in workplace["members"]},
                    f"Review members of {wid}")
            require(members == {x["id"] for x in composition["sources"]}, f"Review composition of {wid}")
            for row in composition["sources"]:
                require(local(self.projects[row["id"]]["root"]) == (root / row["folder"]).resolve(),
                        "Folder mismatch " + row["id"])
            for dep in composition["dependencies"]:
                require(any(e["from"] == dep["requires"] and e["to"] == dep["consumer"]
                            and e["state"] == "observed" for e in self.edges), f"Missing relation {dep}")
            for package in composition["packages"]:
                path = (root / package["manifest"]).resolve()
                require(path.is_relative_to(root), "Unexpected package root")
                tools = self.scope(package["consumer"])
                require(any("path" in self.tools[t] and local(self.tools[t]["path"]) == path for t in tools),
                        f"Review {package['consumer']} package placement")
                require(hashlib.sha256(path.read_bytes()).hexdigest() == package["sha256"], f"Pin drift {path}")
                files += 1
        for name, spec in self.tools.items():
            if "selector" in spec:
                require(read(local(spec["selector"]))["sdkId"] == read(local(spec["path"]))["sdkId"],
                        f"Review {name} selector")
        mapping = local(self.artifacts["lumen-player"]["path"])
        actor = read(mapping)
        model = mapping.with_suffix(".glb")
        require(actor["schema"] == "iris-pixie/1" and actor["id"] == mapping.parent.name and
                actor["model"] == model.relative_to(local(self.projects["lumen"]["root"])).as_posix(),
                "Player identity mismatch")
        require(hashlib.sha256(model.read_bytes()).hexdigest() == actor["runtime"]["sha256"],
                "Installed player model differs from its mapping")
        identical = True
        with ZipFile(local(self.artifacts["violeta-package"]["path"])) as package:
            for path in (mapping, model):
                with package.open(actor["model"].rsplit("/", 1)[0] + "/" + path.name) as item:
                    same = hashlib.file_digest(item, "sha256").digest() == hashlib.sha256(path.read_bytes()).digest()
                    print(f"Archive vs installed {path.name}: " + ("identical" if same else "different, review revision"))
                    identical &= same
        require(identical, "Review the workshop and installed versions before reusing this delivery")
        print(f"OK | {len(self.projects)} entries, {len(self.edges)} relations, {len(self.plans)} plans, "
              f"{files} package pins, {len(self.artifacts)} artifact references and installed actor integrity")
        print("No build, runtime qualification or service probe performed.")


def workshop(options):
    """Use local study data when present and keep sources in this checkout."""
    folder = ROOTS["iris"] / "Tools" / "Procedural-01"
    study = ROOTS["pictures"] / "Catgirls" / "Iris" / "Procedural-01"
    library = study / "artifacts"
    if not library.is_dir():
        library = ROOTS["iris"] / ".local" / "actors"
    command = [sys.executable, "-B", str(folder / "app.py"), "--root", str(options.root or library)]
    if options.headless:
        command.append("--headless")
    env = os.environ.copy()
    texture = study / "reference" / "Sunburst" / "violeta-amethyst-up-2x-tta.png"
    if texture.is_file():
        env.setdefault("IRIS_SUNBURST", str(texture))
    return subprocess.call(command, env=env)


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    commands = parser.add_subparsers(dest="command")
    commands.add_parser("status", help="Show the local resource summary and pipeline names")
    commands.add_parser("check", help="Validate the map against local workspaces and installed assets")
    commands.add_parser("tools", help="List tool groups and their instructions")
    ui = commands.add_parser("workshop", help="Open the local character workshop")
    ui.add_argument("--headless", action="store_true", help="Print the URL without opening a browser")
    ui.add_argument("--root", type=Path, help="Override the local actor library")
    copy = commands.add_parser("stage", help="Copy tracked tool sources into a local working directory")
    copy.add_argument("destination", type=Path)
    copy.add_argument("--dry-run", action="store_true")
    commands.add_parser("project").add_argument("id")
    commands.add_parser("plan").add_argument("id")
    assets = commands.add_parser("assets", help="Verify VDR assets and notices without changing files")
    assets.add_argument("id", nargs="?", help="One receiver or vdr. Defaults to all public receivers.")
    assets.add_argument("--root", type=Path, default=ROOTS["dev"], help="Parent of the checkouts")
    api = commands.add_parser("api", help="Record an observation or owner decision locally")
    api.add_argument("--availability", choices=["available", "unavailable", "unknown"])
    api.add_argument("--use", choices=["paused", "eligible"])
    api.add_argument("--balance", help="Observed balance in USD")
    api.add_argument("--source", choices=["owner", "billing-overview"])
    api.add_argument("--expires", help="Next expiry as YYYY-MM-DD")
    api.add_argument("--expiring", help="Amount expiring on the given date")
    options = parser.parse_args()
    if options.command == "tools":
        for guide in sorted((ROOTS["iris"] / "Tools").glob("*/README.md")):
            print(guide.read_text(encoding="utf-8-sig").splitlines()[0].lstrip("# "), "|", guide)
        return 0
    if options.command == "workshop":
        return workshop(options)
    if options.command == "stage":
        from stage import stage
        stage(options.destination, options.dry_run)
        return 0
    if options.command == "api":
        show_api(update_api(options))
        return 0
    board = Map()
    if options.command == "check":
        board.check()
    elif options.command == "assets":
        board.assets.verify(options.root, options.id)
    elif options.command == "project":
        board.project(options.id)
    elif options.command == "plan":
        return board.plan(options.id)
    else:
        show_api(board.provider)
        print(f"Local free space {shutil.disk_usage(HERE).free / 2**30:.1f} GiB")
        print("Entries:", ", ".join(board.projects))
        print("Plans:", ", ".join(board.plans))
        print("Use project <id> or plan <id> for the current local scope.")
    return 0


if __name__ == "__main__":
    try:
        sys.exit(main())
    except (KeyError, OSError, ValueError, TypeError, InvalidOperation, BadZipFile, subprocess.CalledProcessError) as exc:
        print(f"Review required: {exc}", file=sys.stderr)
        sys.exit(1)
