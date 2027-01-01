"""Exercise an exported Lumen.exe using only the child's private window."""
import argparse
import json
import math
from pathlib import Path
import re
import statistics
import struct
import sys
import time
from types import SimpleNamespace

from desktop import Desktop
from mirror import package
from routes import CASES, HZ, KEY, SENSITIVITY, plans
from run import BRIDGE_BYSTANDERS, VIOLETA, check, digest, player_inventory, record


def wrap(angle):
    return math.remainder(angle, math.tau)


def read_png(path):
    data = path.read_bytes()
    check(data.startswith(b"\x89PNG\r\n\x1a\n\x00\x00\x00\rIHDR") and data.endswith(b"IEND\xaeB\x60\x82"),
          f"Incomplete native screenshot {path.name}")
    return {"size": struct.unpack(">II", data[16:24]), "sha256": digest(data)}


class Player:
    def __init__(self, window, folder, trace, report):
        self.window, self.folder, self.trace, self.report = window, folder, trace, report
        self.frames = []
        self.offset = 0
        self.cursor = None
        self.held = set()

    @property
    def state(self):
        return self.frames[-1]

    def event(self, name, **fields):
        entry = {"tick": self.state["tick"] if self.frames else -1, "event": name, **fields}
        self.trace.write(json.dumps(entry) + "\n")
        self.trace.flush()

    def poll(self):
        self.window.running()
        try:
            with (self.folder / "frames.jsonl").open("rb") as stream:
                stream.seek(self.offset)
                for line in stream:
                    if not line.endswith(b"\n"):
                        break
                    row = json.loads(line)
                    if self.frames:
                        check(row["tick"] >= self.state["tick"], "Game tick moved backwards")
                    expected = self.report.get("expectedPlayer")
                    if expected or row.get("playerId") == VIOLETA["playerId"]:
                        observed = {name: row.get(name) for name in VIOLETA}
                        check(observed == expected, f"Unexpected playable character at tick {row['tick']}: {observed}")
                        self.report["playerIdentity"] = observed
                        self.report["identitySamples"] = len(self.frames) + 1
                    if "bridgeBystanders" in row or self.report.get("requireBridgeRoster"):
                        actors = row.get("bridgeBystanders", [])
                        roster = {actor["role"]: actor["model"] for actor in actors}
                        check(len(actors) == len(BRIDGE_BYSTANDERS) and roster == BRIDGE_BYSTANDERS,
                              f"Unexpected bridge bystanders at tick {row['tick']}: {actors}")
                        check(not row.get("showcase") or not any(actor["submitted"] for actor in actors),
                              f"Showcase submitted a regular bystander at tick {row['tick']}")
                        self.report["bridgeModels"] = roster
                        self.report["rosterSamples"] = self.report.get("rosterSamples", 0) + 1
                    self.frames.append(row)
                    self.offset += len(line)
        except (FileNotFoundError, PermissionError):
            pass  # The first frame may still be opening its output.

    def until(self, condition, description, timeout=15):
        start = time.monotonic()
        while True:
            self.poll()
            if self.frames and condition(self.state):
                return
            if time.monotonic() - start > timeout:
                raise TimeoutError(f"Waiting for {description} at {self.folder}")
            time.sleep(0.002)

    def step(self, count):
        if count <= 0:
            return
        target = self.state["tick"] + count
        self.until(lambda state: state["tick"] >= target, f"tick {target}", max(15, count / 3))

    def key(self, name, down):
        code = KEY.get(name, name)
        if (code == "pause-npc" and KEY["alt"] in self.held) or (code == KEY["alt"] and "pause-npc" in self.held):
            raise RuntimeError("The NPC action cannot be combined with Alt")
        # GLFW clears synthetic Shift before the game update if the physical
        # key is up. Use the regular alternate Run binding on this desktop.
        if code == KEY["shift"]:
            code = "right-ctrl"
        check((code in self.held) != down, f"Invalid input edge {name} {down}")
        self.event("key", code=code, down=down)
        self.window.key(code, down)
        if down:
            self.held.add(code)
        else:
            self.held.remove(code)

    def tap(self, name, hold=1, after=1):
        self.key(name, True)
        self.step(hold)
        self.key(name, False)
        self.step(after)

    def focus(self, active):
        self.event("window-focus", focused=active)
        self.window.focus(active)
        self.until(lambda s: s["focused"] == active, "window focus")
        self.step(2)

    def pointer(self, dx, dy):
        self.event("relative-cursor", dx=dx, dy=dy)
        self.window.mouse(dx, dy)

    def look(self, yaw=0, pitch=0):
        start = self.state["frame"]
        self.pointer(round(math.radians(yaw) / SENSITIVITY), -round(math.radians(pitch) / SENSITIVITY))
        # The next frame can already be rendering when a window message is
        # posted. Wait past its input poll, even if it advances several ticks.
        self.until(lambda s: s["frame"] >= start + 2, "cursor sample")

    def shot(self, label):
        start = len(self.frames)
        self.tap("shot", after=0)
        self.until(lambda _: any(f["screenshot"] for f in self.frames[start:]), "native screenshot")
        state = next(f for f in self.frames[start:] if f["screenshot"])
        name = state["screenshot"]
        check(re.fullmatch(r"shot-\d+\.png", name), "Unexpected native capture name")
        self.report["shots"][label] = {**state, **read_png(self.folder / name)}
        self.event("capture", label=label, screenshot=name)

    def initialize(self, timeout):
        self.until(lambda s: s["tick"] >= 3, "initial rendered game frames", timeout)
        self.focus(True)
        # Prime the captured pointer, then probe both direction and scale.
        self.pointer(2, 0)
        self.step(6)
        self.tap("Z", after=3)
        initial = self.state["viewYaw"]
        self.look(5)
        observed = math.degrees(wrap(self.state["viewYaw"] - initial))
        self.report["glanceDegrees"] = observed
        check(abs(observed - 5) < 0.75, f"Pointer calibration failed, expected 5 degrees and observed {observed}")
        self.tap("Z", after=2)
        check(not self.state["firstPerson"] and not self.state["seated"], "Character did not start on foot")
        self.event("ready", x=self.state["feet"][0], z=self.state["feet"][2])

    def align(self, yaw):
        """Turn using camera follow, leaving the head centered on the desired aisle."""
        self.tap("Z", after=2)
        for _ in range(4):
            delta = math.degrees(wrap(math.radians(yaw) - self.state["bodyYaw"]))
            if abs(delta) < 0.6:
                return
            # A sub-threshold correction needs a detour. For a half turn
            # leave enough heading change for a second stationary step.
            if abs(delta) < 35:
                delta = -math.copysign(45, delta)
            elif abs(delta) > 150:
                delta /= 2
            self.look(delta + math.copysign(6, delta))
            self.step(math.ceil(abs(delta) / 225 * HZ) + 3)
            self.tap("Z", after=2)
        raise RuntimeError(f"Could not align body to {yaw} degrees")

    def walk(self, axis, target, tolerance=0.12):
        """Close the loop on a straight aisle with ordinary held movement keys."""
        for _ in range(5):
            pos = self.state["feet"][axis]
            if abs(target - pos) < tolerance:
                return
            yaw = self.state["bodyYaw"]
            forward = (math.sin(yaw), 0, -math.cos(yaw))[axis]
            right = (math.cos(yaw), 0, math.sin(yaw))[axis]
            direction = 1 if target > pos else -1
            if abs(forward) > abs(right):
                key = "W" if forward * direction > 0 else "S"
            else:
                key = "D" if right * direction > 0 else "A"
            self.event("walk", axis=axis, target=target, start=pos)
            self.key(key, True)
            limit = self.state["tick"] + 120 + math.ceil(abs(target - pos) * HZ / 1.6)
            def approaching(state):
                # A key-up can land one render poll after its last observed
                # pose. Lead by the measured travel of the previous frame.
                lead = abs(state["feet"][axis] - self.frames[-2]["feet"][axis])
                return direction * (target - state["feet"][axis]) <= tolerance / 2 + lead or state["tick"] >= limit

            self.until(approaching,
                       "route waypoint", max(20, (limit - self.state["tick"]) / 6))
            self.key(key, False)
            stop = self.state["frame"]
            self.until(lambda s: s["frame"] >= stop + 2 and s["gait"] == "Idle", "stopped at waypoint")
            if abs(self.state["feet"][axis] - pos) < 0.02:
                break
        check(abs(target - self.state["feet"][axis]) < tolerance,
              f"Missed waypoint on axis {axis}, target {target}, feet {self.state['feet']}")

    def command(self, tool, p):
        if tool == "world.step":
            self.step(p["count"])
        elif tool == "world.capture":
            self.shot(p["name"])
        elif tool == "world.key":
            self.key(p["key"], p["down"])
        elif tool == "world.mouse_button":
            self.event("button", **p)
            self.window.mouse(button=p["button"], down=p["down"])
        elif tool == "world.scroll":
            self.event("wheel", **p)
            self.window.scroll(p["dy"])
        elif tool == "world.cursor":
            if self.cursor is not None:
                self.pointer(round(p["x"] - self.cursor[0]), round(p["y"] - self.cursor[1]))
            self.cursor = p["x"], p["y"]
        else:
            raise ValueError(tool)


def reflection(player, plan):
    player.align(-180)
    player.walk(0, 5.5)
    player.shot("approach")
    player.walk(2, 10.47)
    player.step(24)
    player.shot("third")
    start_frame = len(player.frames)
    player.tap("burst", after=0)
    start = player.state["tick"]
    # The same wave and sidestep key edges as the MCP run. The real player
    # continues to render between messages, so schedule against observed ticks.
    previous = 0
    for tick, edges in sorted(plan.mirror_events.items()):
        if tick > previous:
            player.until(lambda s: s["tick"] >= start + tick, f"wave tick {tick}")
        for key, down in edges:
            player.key(key, down)
        previous = tick
    player.until(lambda s: s["tick"] >= start + 380, "end of the mirror burst", 60)
    burst = [f for f in player.frames[start_frame:] if f["screenshot"]]
    player.report["burst"] = [{"tick": f["tick"], "file": f["screenshot"],
                               "firstPersonWeight": f["firstPersonWeight"], "waveTime": f["waveTime"]} for f in burst]
    for frame in burst:
        check(re.fullmatch(r"shot-\d+\.png", frame["screenshot"]), "Unexpected mirror frame name")
        read_png(player.folder / frame["screenshot"])
    player.tap("X", after=24)
    player.look(pitch=-70)
    player.shot("torso")
    player.look(pitch=-20)  # Reach the downward camera limit despite integer mouse deltas.
    player.shot("legs")
    player.tap("Z")
    player.look(5, -4)
    player.step(12)
    player.shot("face")
    player.tap("X", after=24)
    player.shot("return")


def showcase(p):
    p.align(-180)
    p.walk(0, 5.5)
    p.walk(2, 9.1)
    # Use a fresh private game process and normal F4 events. No Alt input
    # occurs anywhere in this case.
    p.tap("pause-npc", after=15)
    p.key("W", True)
    p.step(8)
    p.shot("paused-a")
    p.step(12)
    p.shot("paused-b")
    p.key("W", False)
    p.step(4)
    p.tap("pause-npc", after=18)
    p.shot("resumed")
    p.walk(2, 9.65)
    p.step(24)
    p.shot("before-showcase")
    p.tap("showcase")
    start = p.state["tick"]
    # The walker changes outfit at the middle of each long side. Sample
    # before and after the first swap, then after the far-side turn.
    for tick, name in ((12, "outfit-a"), (66, "outfit-b"), (315, "far-side")):
        p.until(lambda s: s["tick"] >= start + tick, name, 45)
        p.shot(name)
    p.tap("showcase", after=14)
    p.shot("bystanders-restored")
    p.walk(2, 10.47)
    p.tap("X", after=24)
    p.shot("mirror-close")
    p.tap("L", after=40)
    p.shot("first-wave")
    p.tap("X", after=24)
    p.shot("third-wave")


def contact(p):
    p.align(0)
    p.walk(2, 11.45)
    p.shot("back-to-wall")
    for amount, label in ((40, "near"), (-40, "far-blocked"), (9, "preferred-blocked")):
        p.window.scroll(amount)
        p.step(26)
        p.shot(label)
    p.walk(2, 9.95)
    p.step(40)
    p.shot("recovery")
    p.walk(0, 14.0)
    p.walk(2, 2.0)
    p.walk(0, 12.75)
    p.key("alt", True)
    for i, angle in enumerate((70, 45, -60, -55)):
        p.look(angle)
        p.shot(f"rail-{i}")
    p.key("alt", False)
    p.tap("Z")
    p.walk(0, 14.0)
    p.walk(2, -7.1)
    p.walk(0, 10.0)
    p.align(180)
    p.shot("stair-foot")
    for i, z in enumerate((-5.4, -3.6, -1.8, -0.1)):
        p.walk(2, z)
        p.shot(f"stair-{i}")
    p.walk(0, 14.0)
    p.step(36)
    p.shot("upper-ring")


def ownership(p, plan):
    p.align(0)
    p.walk(0, 0)
    p.walk(2, 8.91)
    commands = iter(plan.commands)
    for tool, params in commands:
        if tool == "world.cursor":
            p.cursor = params["x"], params["y"]
        if tool == "world.mouse_button":
            p.command(tool, params)
            break
    for tool, params in commands:
        p.command(tool, params)
    # Focus messages belong to the owned private HWND. Do not switch apps or
    # move the visible desktop. Observe cancellation without injecting a release.
    p.key("alt", True)
    p.key("W", True)
    p.step(4)
    p.focus(False)
    # The game deliberately ignores screenshot key presses when unfocused.
    p.report["focusLost"] = p.state
    p.focus(True)
    p.step(12)
    p.pointer(160, 0)
    p.step(3)
    p.shot("focus-restored")
    p.key("alt", False)
    p.key("W", False)
    p.step(2)


def switch(p, plan):
    commands = iter(plan.commands)
    for tool, params in commands:
        p.command(tool, params)
        if tool == "world.capture" and params["name"].endswith("facing-player"):
            break
    # Start the frame readback as the blend enters its first quarter.
    # Waiting ten full ticks before the request can miss the midpoint on a
    # desktop that renders just one frame per three simulation updates.
    p.tap("X", after=0)
    p.until(lambda state: state["firstPersonWeight"] > 0.1, "start of the eye-view blend")
    for tool, params in commands:
        if tool == "world.capture" and params["name"].endswith("halfway"):
            p.command(tool, params)
            break
    for tool, params in commands:
        p.command(tool, params)


def validate(player, case):
    shots = player.report["shots"]

    def shot(suffix):
        return shots.get(case + "-" + suffix, shots.get(suffix))

    def expect(condition, message):
        player.report["observations"].append({"check": message, "passed": bool(condition)})

    if case.startswith("01"):
        expect(shot("walk")["gait"] == "Walk", "Forward movement selected Walk")
        expect(shot("left")["gait"] == "StrafeLeft" and shot("right")["gait"] == "StrafeRight"
               and shot("reverse")["gait"] == "WalkBack", "Direction-specific walk clips")
        expect(shot("run")["gait"] == "Run", "Right Ctrl selected Run")
        expect(shot("default-run-a")["gait"] == "Run" and shot("zero-run-a")["gait"] == "Run",
               "First-person runs with and without camera bob")
        expect(shot("default-walk-a")["bobAmplitude"] > 0 and shot("zero-walk-a")["bobAmplitude"] == 0,
               "Default bob and zero bob reached")
    elif case.startswith("02"):
        yaw = shot("start")["bodyYaw"]
        expect(abs(wrap(shot("glance-settled")["bodyYaw"] - yaw)) < 0.01, "Small glance preserved heading")
        for side, angle in (("right", 30), ("left", -30)):
            held = shot(side + "-settled")
            expect(abs(wrap(held["bodyYaw"] - yaw)) < 0.01 and
                   abs(math.degrees(wrap(held["viewYaw"] - yaw)) - angle) < 1,
                   "Stationary look preserved heading on the " + side)
        turned = shot("step-settled")
        expect(abs(math.degrees(wrap(turned["bodyYaw"] - yaw)) - 39) < 1 and
               abs(math.degrees(wrap(turned["viewYaw"] - turned["bodyYaw"])) - 6) < 1,
               "A 45 degree look produced a 39 degree step")
        for view in ("third", "first"):
            for mode in ("alt", "normal"):
                label = f"{view}-{mode}"
                up, down = shot(label + "-up-limit"), shot(label + "-down-limit")
                expect(0 < up["viewPitch"] < math.pi / 2 and -math.pi / 2 < down["viewPitch"] < 0
                       and shot(label + "-up-reverse")["viewPitch"] < up["viewPitch"]
                       and shot(label + "-down-reverse")["viewPitch"] > down["viewPitch"],
                       f"{label} pitch limits and immediate reverse")
    elif case.startswith("03"):
        expect(not shot("left-shoulder")["rightShoulder"] and shot("right-shoulder")["rightShoulder"],
               "Shoulder switch")
        expect(shot("orbit-185")["freeLook"] and not shot("forward")["freeLook"]
               and abs(wrap(shot("orbit-185")["bodyYaw"] - shot("forward")["bodyYaw"])) < 0.01,
               "Orbit did not steer the body")
    elif case.startswith("04"):
        expect(shot("running-free")["gait"] == "Run", "The center sequence started at a run")
        for label in ("center-on-press", "return-canceled", "next-tick"):
            s = shot(label)
            expect(abs(wrap(s["bodyYaw"] - s["viewYaw"])) < 0.001 and abs(s["viewPitch"]) < 0.001,
                   "Center at " + label)
    elif case.startswith("05"):
        expect(shot("first-body")["hideHead"] and shot("first-body")["firstPerson"], "First-person head mask")
        expect(0 < shot("halfway")["firstPersonWeight"] < 1 and shot("back-third")["firstPersonWeight"] == 0,
               "Reversal during perspective blend")
    elif case.startswith("06"):
        expect(shot("back-to-wall")["obstructed"], "Wall contact shortened the boom")
        expect(shot("near")["distance"] == 0.8 and shot("far-blocked")["distance"] == 5,
               "Both requested zoom limits")
        expect(shot("preferred-blocked")["distance"] == shot("upper-ring")["distance"]
               and shot("upper-ring")["resolvedDistance"] > shot("preferred-blocked")["resolvedDistance"],
               "The camera recovered to the retained distance")
        expect(shot("stair-3")["feet"][1] > 7.8, "Climbed the staircase")
        expect(not shot("upper-ring")["obstructed"], "Returned to open space")
    elif case.startswith("07"):
        burst = player.report["burst"]
        expect(len(burst) >= 12 and burst[-1]["tick"] - burst[0]["tick"] >= 300, "Continuous mirror sequence")
        for weight in (0, 1):
            expect(any(f["firstPersonWeight"] == weight and 0.25 < f["waveTime"] < 2.3 for f in burst),
                   f"Wave during perspective weight {weight}")
        expect(shot("face")["firstPerson"] and shot("face")["hideHead"], "Eye view uses local head mask")
    elif case.startswith("08"):
        expect(shot("seated")["seated"] and not shot("standing")["seated"], "Seat interaction round trip")
        expect(shot("seated-reach")["cupHeld"] and shot("cup-carry")["cupHeld"]
               and not shot("cup-release")["cupHeld"], "Cup held from seat to standing, then released")
        if "holdingCup" in shot("seated-reach"):
            expect(shot("seated-reach")["holdingCup"] and shot("cup-carry")["holdingCup"]
                   and not shot("cup-release")["holdingCup"], "Grip acquired, carried and detached")
        for label in ("round-trip", "standing", "spectator-return", "observer-return"):
            expect(all(shot(label)[k] == shot("preferences")[k] for k in
                       ("firstPerson", "rightShoulder", "distance", "bobAmplitude")), f"Preferences after {label}")
        restored = shot("focus-restored")
        expect(not player.report["focusLost"]["focused"] and restored["focused"]
               and not restored["freeLook"] and restored["gait"] == "Idle",
               "Lost focus canceled Alt and movement")
    elif case.startswith("10"):
        def quality(label):
            return shot(label)["graphics"]

        native = quality("native")
        counts = native["sampleCounts"]
        expect(counts == sorted(set(counts)) and counts[0] == 1, "Ordered hardware sample counts")
        expect(all(s["graphics"]["output"] == list(s["size"]) and not s["graphics"]["rejected"]
                   for s in shots.values()), "Output dimensions stay fixed and tested settings apply")
        expect(quality("menu")["menu"] and shot("menu")["feet"] == shot("native")["feet"] and
               not shot("menu")["firstPerson"], "Menu consumes movement and perspective keys")
        for index, name in enumerate(("low", "medium", "high", "ultra"), 1):
            expect(quality("smaa-" + name)["smaa"] == index, "SMAA " + name)
        expect(quality("msaa-max")["samples"] == counts[-1] and quality("msaa-max")["smaa"] == 0,
               "Highest supported MSAA level")
        expect(quality("one-pixel")["internal"] == [1, 1] and quality("one-pixel") == quality("max-preview"),
               "Minimum resolution and staging without allocation")
        for label, scale in (("combined", 75), ("resumed", 75), ("supersampled", 125), ("reset", 100)):
            q = quality(label)
            expect(q["scale"] == scale and q["internal"] == [(v * scale + 50) // 100 for v in q["output"]],
                   f"{label} produced {scale}% of the native dimensions")
        expect(quality("combined")["smaa"] == 4 and quality("combined")["samples"] == counts[min(1, len(counts)-1)],
               "Combined MSAA and SMAA")
        expect(not quality("resumed")["menu"] and math.dist(shot("moved")["feet"], shot("resumed")["feet"]) > 0.05,
               "Movement resumes after Escape")
        expect(not quality("reset")["menu"] and quality("reset")["samples"] == 1 and quality("reset")["smaa"] == 0,
               "Reset returns to native single-sampling")
    elif case == "showcase":
        a, b, c = shot("paused-a"), shot("paused-b"), shot("resumed")
        expect(a["pausedNpc"] and b["pausedNpc"] and not c["pausedNpc"], "NPC pause and resume")
        expect(a["armOverride"] and b["armOverride"] and not c["armOverride"], "Left wrist override and release")
        expect(abs(a["referenceTime"] - 146 / 24) < 0.01 and a["referenceTime"] == b["referenceTime"]
               and b["referenceTime"] != c["referenceTime"], "Original clip sought to middle, paused and resumed")
        expect(a["companionTime"] == b["companionTime"] and b["companionTime"] != c["companionTime"],
               "The other NPC paused and resumed on its own clock")
        expect(a["playerClock"] != b["playerClock"] and a["gait"] == b["gait"] == "Walk"
               and abs(a["feet"][2] - b["feet"][2]) > 0.05, "Player kept walking independently")
        expect(shot("outfit-a")["tick"] < shot("outfit-b")["tick"] < shot("far-side")["tick"],
               "Captured both sides of the timed route")
        expect(shot("outfit-a")["showcase"] and shot("far-side")["showcase"]
               and not shot("bystanders-restored")["showcase"], "Showcase on and off")
        expect(shot("mirror-close")["firstPerson"] and shot("first-wave")["firstPerson"]
               and shot("first-wave")["waveTime"] > 0, "First-person wave in front of the mirror")
        expect(not shot("third-wave")["firstPerson"] and shot("third-wave")["waveTime"] > 0,
               "The gesture continued in third person")
    expect(not player.state["firstPerson"], "Ended in third person")
    check(not player.held, "The route left a key down")
    expect(len({s["sha256"] for s in shots.values()}) > 1, "The exported frames changed during the route")


def run_case(args, exe, plan, report):
    folder = args.output / plan.prefix
    folder.mkdir()
    captures = folder / "captures"
    captures.mkdir()
    # DevOps resolves loose assets relative to the project. Shipping resolves
    # them beside Lumen.exe, even when launched from an empty directory.
    cwd = args.project
    if args.profile == "shipping":
        cwd = folder / "cwd"
        cwd.mkdir()
    report["cwd"] = str(cwd)
    with (folder / "events.jsonl").open("x", encoding="utf-8") as trace:
        with Desktop().open(exe, cwd, captures, args.size, args.startup_timeout) as window:
            player = Player(window, captures, trace, report)
            player.initialize(args.startup_timeout)
            if plan.prefix == "07-reflection":
                reflection(player, plan)
            elif plan.prefix == "showcase":
                showcase(player)
            elif plan.prefix == "06-contact":
                contact(player)
            elif plan.prefix == "08-ownership":
                ownership(player, plan)
            elif plan.prefix == "05-switch":
                switch(player, plan)
            else:
                for tool, params in plan.commands:
                    player.command(tool, params)
            validate(player, plan.prefix)
            report["renderedFrames"] = len(player.frames)
            deltas = [b["tick"] - a["tick"] for a, b in zip(player.frames, player.frames[1:])]
            report["medianTicksPerRenderedFrame"] = statistics.median(deltas)
    if len(report.get("burst", [])) >= 2:
        report["animation"] = package(captures, report["burst"], args.output / "mirror.apng")
    report["automation"] = "completed" if all(x["passed"] for x in report["observations"]) else "check failed"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("shipping", "devops"), default="shipping")
    parser.add_argument("--require-violeta", action="store_true", help="Require Violeta and exclude the long-hair study")
    parser.add_argument("--project", type=Path, required=True, help="Isolated export containing Lumen.exe")
    parser.add_argument("--output", type=Path, required=True, help="New evidence folder outside the export")
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--startup-timeout", type=int, default=90)
    parser.add_argument("--cases", nargs="+", help="Ordered two-digit IDs or names: " + ", ".join(CASES) + ", showcase, graphics")
    args = parser.parse_args()
    args.project = args.project.resolve()
    args.output = args.output.resolve()
    exe = args.project / "Lumen.exe"
    check(re.fullmatch(r"[1-9]\d{2,3}x[1-9]\d{2,3}", args.size), "Expected a window size like 1280x720")
    check(not args.output.exists() and not args.output.is_relative_to(args.project), "Choose a new separate output folder")
    check(exe.is_file() and (args.project / "Lumen.pixie").is_file(), "Missing exported Lumen player or project")
    check((args.profile == "devops") == (args.project / "pixie-test-build.json").is_file(),
          "Mismatch between requested profile and private test bundle marker")
    check(not (args.project / "src").exists(), "Supply an isolated export")
    inventory = player_inventory(args.project, args.require_violeta)
    selected = []
    for name in args.cases or CASES:
        if name == "showcase":
            item = SimpleNamespace(prefix="showcase"), ["P0-03", "P0-06", "P1-02", "P2-01", "P2-02", "P2-03"]
        else:
            item = next(plans([name], 0))
        check(all(previous.prefix != item[0].prefix for previous, _ in selected), f"Duplicate case {name}")
        selected.append(item)
    args.output.mkdir(parents=True)
    summary = args.output / "run.json"
    info = {"profile": args.profile, "package": str(args.project), "exeSha256": digest(exe.read_bytes()),
            "requestedSize": args.size, "runKey": "Right Ctrl", "visualAcceptance": "Pending independent screenshot review",
            "input": "Private window messages. The interactive desktop and global keyboard state are never switched.",
            "cases": [], **inventory}
    for plan, checks in selected:
        print("Launching", plan.prefix, flush=True)
        result = {"case": plan.prefix, "checks": checks, "shots": {}, "observations": [], "automation": "running"}
        if inventory:
            result["expectedPlayer"] = inventory["expectedPlayer"]
        result["requireBridgeRoster"] = args.require_violeta
        info["cases"].append(result)
        record(summary, info)
        try:
            run_case(args, exe, plan, result)
        except Exception as error:
            result.update(automation="failed", error=str(error))
            print(f"{plan.prefix}: {error}", file=sys.stderr, flush=True)
        record(summary, info)
    check(all(c["automation"] == "completed" for c in info["cases"]), f"Review failed cases in {summary}")
    print(f"Input checks completed. Review {summary} and native captures separately.")


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        sys.exit(f"Lumen private-window acceptance failed: {error}")
