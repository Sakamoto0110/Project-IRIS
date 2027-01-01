"""Local, read-only evidence collection against a verified Pixie DevOps test bundle."""
import argparse
import base64
import contextlib
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import queue
import struct
import subprocess
import sys
import threading
import time

from mirror import package
from routes import CASES, HZ, plans

PROTOCOL = "2025-06-18"
REQUIRED = {"world.hello", "world.pause", "world.reset", "world.stats", "world.step",
            "world.key", "world.cursor", "world.scroll", "world.mouse_button", "world.capture"}
BRIDGE_BYSTANDERS = {"reference": "assets/npcs/NPC-2.8-20261229/Depth/Iris-depth.glb",
                     "companion": "assets/npcs/iris-gameplay/Iris-gameplay.glb"}
ASSETS = {*BRIDGE_BYSTANDERS.values(), "assets/npcs/iris-gameplay/Iris-gameplay.json"}
LAB_STUDY = "assets/npcs/NPC-2.8-20261229/Depth-Long/Iris-long.glb"
VIOLETA = {"playerId": "violeta-api", "playerModel": "assets/npcs/violeta-api/gameplay.glb",
           "playerMapping": "assets/npcs/violeta-api/gameplay.json"}
VIOLETA_FILES = {VIOLETA["playerModel"], VIOLETA["playerMapping"]}


def check(condition, message):
    if not condition:
        raise RuntimeError(message)


def digest(data):
    return hashlib.sha256(data).hexdigest()


def record(path, payload):
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")


def player_inventory(project, required=False, manifest=None):
    """Check exported files, independently of which character the game instantiates."""
    if required:
        check(not (project / LAB_STUDY).is_file() and LAB_STUDY not in (manifest or {}),
              f"Export contains the retired 1,536-strand study: {LAB_STUDY}")
    missing = sorted(name for name in ASSETS if not (project / name).is_file())
    check(not missing, f"Missing preserved Iris assets: {missing}")
    present = {name for name in VIOLETA_FILES if (project / name).is_file()}
    declared = set(manifest).intersection(VIOLETA_FILES) if manifest is not None else present
    if not required and not present and not declared:
        return {}  # Historical Iris packages predate player identity telemetry.
    check(present == VIOLETA_FILES and declared == present, "Incomplete Violeta player inventory")
    glb = (project / VIOLETA["playerModel"]).read_bytes()
    raw = (project / VIOLETA["playerMapping"]).read_bytes()
    hashes = {VIOLETA["playerModel"]: digest(glb), VIOLETA["playerMapping"]: digest(raw)}
    if manifest is not None:
        for name, sha in hashes.items():
            check(manifest[name] == sha, f"Bundle digest mismatch for {name}")
    mapping = json.loads(raw)
    check(mapping["id"] == VIOLETA["playerId"] and mapping["model"] == VIOLETA["playerModel"]
          and mapping["asset"] == Path(VIOLETA["playerModel"]).name, "Unexpected Violeta mapping identity")
    check(mapping["runtime"]["sha256"] == hashes[VIOLETA["playerModel"]]
          and mapping["runtime"]["bytes"] == len(glb), "Violeta mapping does not match its GLB")
    return {"expectedPlayer": dict(VIOLETA), "playerAssetHashes": hashes}


def evidence(args):
    """Read pinned metadata. PixieMcp verifies the entire SDK and bundle before launch."""
    manifest = args.project / "pixie-test-build.json"
    raw = manifest.read_bytes()
    bundle = json.loads(raw)
    sdk = (args.sdk / "sdk.json").read_bytes()
    identity = json.loads(sdk)
    check(bundle["format"] == "pixie-test-build" and bundle["project"] == "Lumen.pixie"
          and bundle["profile"] == "local-development" and bundle["configuration"] == "Release"
          and bundle["dev_channel"] and bundle["distributionClass"] == "local-private",
          "Expected an exported Lumen DevOps test bundle")
    check(identity["sdkId"] == bundle["sdkId"] and digest(sdk) == bundle["sdkManifestSha256"],
          "The supplied SDK and test bundle do not match")
    captured = {i["path"]: i["sha256"] for i in bundle["files"] if i["path"].startswith("assets/npcs/")}
    check(ASSETS <= captured.keys(), f"Missing Iris assets: {sorted(ASSETS - captured.keys())}")
    inventory = player_inventory(args.project, getattr(args, "require_violeta", False), captured)
    return {
        "project": str(args.project), "bundleSha256": digest(raw), "sdk": str(args.sdk),
        "sdkId": identity["sdkId"], "sdkVersion": identity["productVersion"], "sdkBuildId": bundle["sdkBuildId"],
        "sdkManifestSha256": digest(sdk), "mcpSha256": digest(args.mcp.read_bytes()), "assets": captured,
        "system": platform.platform(), "processor": platform.processor(), "mirrorFps": args.mirror_fps,
        "clock": "60 Hz simulation. MCP round trips include IPC, rendering and readback.",
        "physicalFocus": "Manual app switch required. Pointer release exercises a separate path.",
        "visualAcceptance": "Review the PNGs separately. The driver validates input delivery and capture integrity.",
        "cases": [], **inventory,
    }


def reader(stream, replies):
    try:
        for line in stream:
            replies.put(line)
    finally:
        replies.put(None)


class Client:
    def __init__(self, proc, trace, timeout):
        self.proc = proc
        self.trace = trace
        self.timeout = timeout
        self.replies = queue.Queue()
        threading.Thread(target=reader, args=(proc.stdout, self.replies), daemon=True).start()
        self.request_id = 0
        self.session = None
        self.sequence = -1
        self.frame = -1

    def rpc(self, method, params, notify=False):
        body = {"jsonrpc": "2.0", "method": method, "params": params}
        if not notify:
            self.request_id += 1
            body["id"] = self.request_id
        self.proc.stdin.write((json.dumps(body, allow_nan=False) + "\n").encode("utf-8"))
        self.proc.stdin.flush()
        if notify:
            return
        limit = time.monotonic() + self.timeout
        while True:
            try:
                line = self.replies.get(timeout=max(0, limit - time.monotonic()))
            except queue.Empty:
                raise TimeoutError(f"No response to {method}. Do not replay an uncertain input.") from None
            check(line is not None, f"PixieMcp closed during {method}. See host.log")
            message = json.loads(line)
            check(message.get("jsonrpc") == "2.0", "Unexpected protocol envelope")
            if "id" not in message and "method" in message:
                continue  # Server notification.
            check(message.get("id") == self.request_id, "Out-of-order MCP reply")
            if "error" in message:
                raise RuntimeError(f"{method} failed: {message['error']}")
            return message["result"]

    def open(self):
        init = self.rpc("initialize", {"protocolVersion": PROTOCOL, "capabilities": {},
                                        "clientInfo": {"name": "lumen-iris-acceptance", "version": "1.0"}})
        check(init["protocolVersion"] in (PROTOCOL, "2025-11-25"), "Unexpected MCP protocol revision")
        self.rpc("notifications/initialized", {}, notify=True)
        catalog = self.rpc("tools/list", {})
        names = {item["name"] for item in catalog["tools"]}
        check(REQUIRED <= names, f"Missing MCP tools: {sorted(REQUIRED - names)}")
        hello, _ = self.call("world.hello")
        check(hello["project"] == "Lumen" and hello["capabilities"]["capture"]
              and hello["capabilities"]["world"] and hello["capabilities"]["transport"],
              "Unexpected host or unavailable capture channel")
        return init, hello

    def call(self, tool, **parameters):
        start = time.perf_counter()
        request = {"name": tool, "arguments": {"parameters": parameters}}
        # Write before dispatch so interrupted commands remain visible in the record.
        self.trace.write(json.dumps({"request": request, "id": self.request_id + 1}) + "\n")
        self.trace.flush()
        response = self.rpc("tools/call", request)
        blocks = response.get("content", [])
        text = next((b["text"] for b in blocks if b["type"] == "text"), "")
        check(text and not response.get("isError"), f"{tool} failed: {text[:2000]}")
        receipt = json.loads(text)["result"]
        if self.session is None:
            self.session = receipt["session"]
        check(receipt["session"] == self.session and receipt["sequence"] > self.sequence
              and receipt["frame"] > self.frame, "Unexpected session change or stale native receipt")
        self.sequence, self.frame = receipt["sequence"], receipt["frame"]
        self.trace.write(json.dumps({"id": self.request_id, "receipt": receipt,
                                     "roundTripMs": round((time.perf_counter() - start) * 1000, 3)}) + "\n")
        self.trace.flush()
        return receipt["value"], blocks


@contextlib.contextmanager
def connection(args):
    command = (["dotnet", str(args.mcp)] if args.mcp.suffix.lower() == ".dll" else [str(args.mcp)])
    command.extend(["--test-build", str(args.project / "pixie-test-build.json"), "--sdk", str(args.sdk),
                    "--captures", str(args.output / "captures"), "--startup-timeout", str(args.startup_timeout)])
    env = os.environ.copy()
    for name in ("LUMEN_F10_DEMO", "LUMEN_CAPTURE_DIR", "LUMEN_IRIS_CROWD"):
        env.pop(name, None)
    env["PIXIE_SDK_ROOT"] = str(args.sdk)
    with (args.output / "host.log").open("xb") as log, (args.output / "receipts.jsonl").open("x", encoding="utf-8") as trace:
        with subprocess.Popen(command, cwd=args.output, env=env, stdin=subprocess.PIPE, stdout=subprocess.PIPE,
                              stderr=log, creationflags=getattr(subprocess, "CREATE_NO_WINDOW", 0)) as proc:
            try:
                yield Client(proc, trace, args.startup_timeout + 30)
            finally:
                with contextlib.suppress(BrokenPipeError):
                    proc.stdin.close()
                try:
                    proc.wait(timeout=15)
                except subprocess.TimeoutExpired:
                    proc.terminate()
                    proc.wait(timeout=10)
            check(proc.returncode == 0, f"MCP shutdown failed with exit code {proc.returncode}")


def capture(root, name, tick, result, blocks):
    path = root / f"{name}.png"
    check(Path(result["path"]).resolve() == path and result["alpha"] == 1 and result["steps"] == tick,
          f"Unexpected capture path, alpha or step for {name}")
    images = [b for b in blocks if b["type"] == "image" and b.get("mimeType") == "image/png"]
    check(len(images) == 1, "Missing MCP PNG payload")
    png = path.read_bytes()
    check(base64.b64decode(images[0]["data"], validate=True) == png
          and png.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR") and png.endswith(b"IEND\xaeB\x60\x82"),
          f"Incomplete or mismatched PNG for {name}")
    size = struct.unpack(">II", png[16:24])
    check(size == (result["width"], result["height"]) and min(size) > 0, "Capture dimensions differ")
    return {"file": path.name, "tick": tick, "size": size, "sha256": digest(png)}


def run_case(client, output, plan, result):
    # ProjectSession resets edge state while retaining the last absolute
    # cursor position. Put it outside the view so the next sample always moves.
    queued, _ = client.call("world.cursor", x=-1, y=-1)
    check(queued["queued_for_step"] is True, "Cannot initialize the cursor")
    reset, _ = client.call("world.reset")
    stats = reset["stats"]
    check(stats["paused"] and stats["mode"] == "play" and stats["steps"] == 0,
          "Expected a paused Play session after reset")
    tick = 0
    for tool, parameters in plan.commands:
        value, blocks = client.call(tool, **parameters)
        if tool == "world.step":
            count = parameters["count"]
            tick += count
            check(value["steps_run"] == count and value["stats"]["steps"] == tick and value["stats"]["paused"],
                  f"Unexpected fixed-step count at tick {tick}")
        elif tool == "world.capture":
            shot = capture(output / "captures", parameters["name"], tick, value, blocks)
            result["captures"].append(shot)
        else:
            check(value["queued_for_step"] is True, f"Input was not queued for {tool}")
    final, _ = client.call("world.stats")
    check(tick == final["steps"] == plan.tick and final["paused"] and final["mode"] == "play"
          and math.isclose(final["elapsed"], tick / HZ, abs_tol=1e-5), "Unexpected end state or update rate")
    check(len({i["size"] for i in result["captures"]}) == 1, "Resolution changed during a case")
    check(len({i["sha256"] for i in result["captures"]}) > 1, "All captures are identical")
    result.update(stats=final, automation="completed", visual="pending review")


def run(args, selected):
    info = evidence(args)
    selected = list(selected)
    if any(plan.prefix == "09-violeta" for plan, _ in selected):
        check(info.get("expectedPlayer") == VIOLETA, "The Violeta demonstration requires her exported assets")
    args.output.mkdir(parents=True, exist_ok=False)
    summary = args.output / "run.json"
    try:
        with connection(args) as client:
            init, hello = client.open()
            info.update(protocol=init["protocolVersion"], hello=hello)
            check(hello["engine"]["sdkId"] == info["sdkId"] and hello["engine"]["sdkBuildId"] == info["sdkBuildId"],
                  "Engine identity changed")
            client.timeout = 45
            paused, _ = client.call("world.pause")
            check(paused["stats"]["paused"] and paused["stats"]["mode"] == "play", "Cannot pause the game")
            for plan, checks in selected:
                case = {"case": plan.prefix, "checks": checks, "automation": "running", "captures": []}
                info["cases"].append(case)
                record(summary, info)
                print(f"Running {plan.prefix} ({plan.tick} ticks)", flush=True)
                run_case(client, args.output, plan, case)
                record(summary, info)
        for case in info["cases"]:
            if case["case"] == "09-violeta":
                case["animation"] = package(args.output / "captures", case["captures"], args.output / "violeta.apng")
                continue
            sequence = [f for f in case["captures"] if "-seq-" in f["file"]]
            if sequence:
                case["animation"] = package(args.output / "captures", sequence, args.output / "mirror.apng")
        info["automation"] = "completed"
    except BaseException as exc:
        info.update(automation="failed", error=f"{type(exc).__name__}: {exc}")
        if info["cases"] and info["cases"][-1]["automation"] == "running":
            info["cases"][-1]["automation"] = "failed"
        raise
    finally:
        record(summary, info)
    print(f"Captured evidence in {args.output}. Visual review and physical focus checks remain open.")


def arguments():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--mcp", type=Path, help="Local PixieMcp.dll or PixieMcp.exe")
    parser.add_argument("--sdk", type=Path, help="Private candidate SDK root")
    parser.add_argument("--project", type=Path, help="Isolated folder containing pixie-test-build.json")
    parser.add_argument("--output", type=Path, help="New evidence directory outside both package trees")
    parser.add_argument("--cases", nargs="+", help="Ordered case names or two-digit numbers: " + ", ".join(CASES) + ", violeta, graphics")
    parser.add_argument("--require-violeta", action="store_true", help="Require Violeta and exclude the long-hair study")
    parser.add_argument("--mirror-fps", type=int, choices=[0, 5, 10, 12, 15, 20, 30, 60], default=12,
                        help="Uniform mirror sequence sampling, 0 for eight stills")
    parser.add_argument("--startup-timeout", type=int, default=180, help="MCP startup limit in seconds")
    parser.add_argument("--plan", action="store_true", help="Print commands without launching a process or writing files")
    args = parser.parse_args()
    try:
        selected = list(plans(args.cases, args.mirror_fps, include_violeta=True))
    except ValueError as e:
        parser.error(str(e))
    if not args.plan:
        if not 1 <= args.startup_timeout <= 86400:
            parser.error("Startup timeout must be between 1 and 86400 seconds")
        for option in ("mcp", "sdk", "project", "output"):
            value = getattr(args, option)
            if value is None:
                parser.error(f"Missing --{option}")
            setattr(args, option, value.resolve())
        if args.output.exists() or any(args.output.is_relative_to(p) for p in (args.sdk, args.project)):
            parser.error("Output must be a new folder outside the selected SDK and project")
        if args.mcp.suffix.lower() not in (".dll", ".exe"):
            parser.error("Specify the PixieMcp DLL or executable")
    return args, selected


def main():
    args, selected = arguments()
    if args.plan:
        print(json.dumps([{"case": plan.prefix, "checks": checks, "ticks": plan.tick, "commands": plan.commands}
                          for plan, checks in selected], indent=2))
    else:
        run(args, selected)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        sys.exit(f"Iris DevOps acceptance failed: {error}")
