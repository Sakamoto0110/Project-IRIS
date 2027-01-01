"""Measure in-place turns on a private Lumen window or replay them visually through MCP."""
import argparse
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import re
import sys

from desktop import Desktop
from mirror import package
from routes import ENTRY_YAW, HZ, SENSITIVITY, Route
from run import check, digest, player_inventory, record, run as run_mcp
from shipping import Player, wrap


@dataclass(frozen=True)
class Segment:
    name: str
    ticks: int
    motor: int  # Requested net change in body heading, in degrees.
    events: tuple  # (segment tick, control, value). Angles are relative to the starting motor.


def route():
    # Return to neutral after each look so e.g. the 20-degree command is a
    # genuine 20-degree pointer gesture, independent of earlier samples.
    for name, angle in (("glance", 5), ("eleven", 11), ("twelve-half", 12.5),
                        ("right-20", 20), ("left-20", -20), ("right-25", 25), ("left-25", -25),
                        ("twenty-six", 26), ("prepare-left", -38)):
        # Leave the chest enough time to unwind from the deepest stationary
        # twist before measuring a four-tick head-only glance. The native
        # window may consume several simulation ticks per delivered motion.
        release = 16 if name == "prepare-left" else 28
        yield Segment(name, 40, 0, ((0, "look", angle), (release, "look", 0)))
    yield Segment("brief-look", 32, 0, ((0, "look", 20), (4, "look", 0)))
    yield Segment("slow", 66, 0, tuple((t, "look", t + 1) for t in range(30)) + ((51, "look", 0),))
    # Exercise the lower edge with actual 45-degree gestures. The other
    # angles are motor goals, preserving the earlier long-turn comparison.
    yield Segment("right-45", 80, 39, ((0, "look", 45),))
    yield Segment("left-45", 88, -39, ((0, "look", 0), (8, "look", -45)))
    for angle, ticks in ((73, 90), (90, 92), (178, 132)):
        for sign, side in ((1, "right"), (-1, "left")):
            # Follow leaves six degrees between the motor and gaze. Pass
            # through a safe intermediate bearing before crossing the rear.
            events = ((0, "look", sign * (angle + 6)),)
            if angle == 178:
                events = ((0, "look", sign * 165), (9, "look", sign * 184))
            yield Segment(f"{side}-{angle}", ticks, sign * angle, events)
    yield Segment("reversal", 110, -45, ((0, "look", 96), (10, "look", -51)))
    yield Segment("step-walk", 94, 90, ((0, "look", 96), (11, "W", True), (30, "W", False)))
    yield Segment("walk", 94, -45, ((0, "W", True), (14, "look", -51), (54, "W", False)))
    yield Segment("run", 88, 20, ((0, "shift", True), (0, "W", True), (12, "look", 26),
                                   (40, "W", False), (40, "shift", False)))
    yield Segment("orbit", 120, 0, ((0, "alt", True), (7, "look", 26), (30, "look", -110),
                                   (59, "alt", False)))
    yield Segment("wave", 108, -45, ((0, "L", True), (7, "L", False), (16, "look", -51)))
    yield Segment("perspective", 108, 45, ((0, "look", 51), (9, "X", True), (16, "X", False),
                                           (54, "X", True), (61, "X", False)))


def degrees(angle):
    return math.degrees(wrap(angle))


def mcp_plan():
    """Replay the schedule without telemetry. No native locks can be inferred from MCP."""
    plan = Route(9, "turns", 12)
    plan.turn(-ENTRY_YAW)
    plan.tap("D", 356)  # +9.49 m at 1.6 m/s
    plan.tap("W", 41)
    plan.wheel(-2)
    plan.look(pitch=5, ticks=60)
    start = plan.tick
    residual, pitch = 0, 5
    for segment in route():
        begin = plan.tick
        events = {t for t, _, _ in segment.events}
        shots = set(range((start - begin) % 5, segment.ticks, 5))
        if segment.name == "brief-look":
            # The regular cadence would miss a four-tick look entirely.
            # Capture the held view immediately before applying the undo.
            shots.remove(5)
            shots.add(4)
        for tick in sorted(events.union(shots)):
            plan.step(begin + tick - plan.tick)
            if tick in shots:
                plan.shot(f"frame-{plan.tick - start:04}")
            for at, control, value in segment.events:
                if at != tick:
                    continue
                if control == "look":
                    plan.look(value - residual, 5 - pitch, ticks=0)
                    residual, pitch = value, 5
                else:
                    plan.key(control, value)
                    if control == "alt" and not value:
                        residual, pitch = 0, 0  # A full return interval precedes the next segment.
        plan.step(begin + segment.ticks - plan.tick)
        residual -= segment.motor
    check(not plan.held, "MCP route left keys down")
    return plan


def visual_replay(args):
    args.mirror_fps = 0
    run_mcp(args, [(mcp_plan(), ["Turn input and native frame delivery"])])
    summary = args.output / "run.json"
    info = json.loads(summary.read_text(encoding="utf-8"))
    case = info["cases"][0]
    case["measurement"] = "Visual replay only. The private-window run supplies world-space foot contacts."
    try:
        case["animation"] = package(args.output / "captures", case["captures"], args.output / "turns.apng")
    except Exception as error:
        info.update(automation="failed", error=f"{type(error).__name__}: {error}")
        raise
    finally:
        record(summary, info)


def metrics(values):
    ordered = sorted(values)
    if not ordered:
        return {"count": 0, "peak": None, "p95": None}
    return {"count": len(ordered), "peak": ordered[-1], "p95": ordered[math.ceil(len(ordered) * 0.95) - 1]}


def sample_at(row):
    return {k: row[k] for k in ("frame", "tick", "seconds", "gait", "turnClip")}


def contacts(rows):
    """Measure uninterrupted plant IDs in world space, independently per foot."""
    spans, breaches = [], []
    world, adjacent, reported, angles = [], [], [], []
    for side in ("left", "right"):
        span = None
        for row in rows:
            if not row[side + "Plant"]:
                span = None
                continue
            identity = row[side + "PlantId"]
            point = row[side + "Foot"]
            slip = row[side + "SlipMm"]
            angle = row.get(side + "SlipRadians")
            if angle is not None:
                angles.append(abs(math.degrees(angle)))
            if span is None or identity != span["id"]:
                span = {"side": side, "id": identity, "start": sample_at(row), "anchor": point, "samples": 0,
                        "maxDriftMm": 0, "maxAdjacentMm": 0, "maxReportedMm": 0}
                spans.append(span)
                previous = point
            drift = 1000 * math.dist(span["anchor"], point)
            step = 1000 * math.dist(previous, point)
            if span["samples"]:
                world.append(drift)
                adjacent.append(step)
            reported.append(slip)
            span.update(samples=span["samples"] + 1, end=sample_at(row),
                        maxDriftMm=max(span["maxDriftMm"], drift),
                        maxAdjacentMm=max(span["maxAdjacentMm"], step),
                        maxReportedMm=max(span["maxReportedMm"], slip))
            if max(drift, step, slip) > 1:
                breaches.append({**sample_at(row), "side": side, "id": identity, "position": point,
                                 "driftMm": drift, "adjacentMm": step, "reportedMm": slip})
            previous = point
    return {"driftMm": metrics(world), "adjacentMm": metrics(adjacent), "reportedMm": metrics(reported),
            "reportedAngleDegrees": metrics(angles), "plants": spans,
            "exceedances": sorted(breaches, key=lambda entry: entry["frame"])}


def lift(rows, side):
    """Rise of an unplanted foot from its most recent support height."""
    anchor = rows[0][side + "Foot"][1]
    result = {"mm": 0}
    for row in rows:
        height = row[side + "Foot"][1]
        if row[side + "Plant"]:
            anchor = height
        elif 1000 * (height - anchor) > result["mm"]:
            result = {**sample_at(row), "mm": 1000 * (height - anchor), "baselineY": anchor, "y": height}
    return result


def gain(rows, key):
    # Integrate short signed increments so wraparound and reversals stay visible.
    return sum(degrees(b[key] - a[key]) for a, b in zip(rows, rows[1:]))


def timing(segment, rows, dispatch):
    """Separate private-window delivery time from the game's observed response."""
    start = rows[0]
    command = next(v for _, action, v in segment.events if action == "look" and v)
    sign = math.copysign(1, command)
    origin = next((d["tick"] for d in dispatch if d["degrees"]), None)

    def first(condition):
        return next((f["tick"] for f in rows[1:] if condition(f)), None)

    view = first(lambda f: sign * degrees(f["viewYaw"] - start["bodyYaw"]) >= min(40, abs(command) - 0.3))
    motor = first(lambda f: abs(degrees(f["bodyYaw"] - start["bodyYaw"])) > 0.1)
    pose = first(lambda f: abs(degrees(f["poseYaw"] - start["poseYaw"])) > 0.1)
    clip = first(lambda f: f["turnClip"])
    swing = first(lambda f: not f["leftPlant"] or not f["rightPlant"])
    gait = first(lambda f: f["gait"] != "Idle")
    # The first visible command sample counts as tick one. A render poll can
    # span multiple updates, so retain the independent dispatch tick too.
    def since_view(tick):
        return tick - view + 1 if tick is not None and view is not None else None

    return {"dispatchTick": origin, "viewTick": view, "motorTick": motor, "poseTick": pose,
            "clipTick": clip, "unplantTick": swing, "gaitTick": gait,
            "dispatchToViewTicks": view - origin if origin is not None and view is not None else None,
            "motorOnsetTicks": since_view(motor), "poseOnsetTicks": since_view(pose),
            "clipOnsetTicks": since_view(clip), "unplantOnsetTicks": since_view(swing)}


def inspect_segment(segment, rows, dispatch=()):
    start, end = rows[0], rows[-1]
    body = gain(rows, "bodyYaw")
    pose = gain(rows, "poseYaw")
    clips = sorted(set(f["turnClip"] for f in rows[1:] if f["turnClip"]))
    lifts = {side: lift(rows, side) for side in ("left", "right")}
    target = segment.motor
    onset = timing(segment, rows, dispatch)
    residual = degrees(end["viewYaw"] - end["bodyYaw"])
    views = [degrees(f["viewYaw"] - start["bodyYaw"]) for f in rows[1:]]
    spine = [math.degrees(f["spineYaw"]) for f in rows[1:]]
    peak_spine = max(spine, key=abs)
    drift = {side: 1000 * max(math.dist(f[side + "Foot"], start[side + "Foot"]) for f in rows)
             for side in ("left", "right")}
    checks = {
        "motorReachedTarget": abs(body - target) < 1,
        "poseReachedTarget": abs(pose - target) < 1,
        "poseAlignedWithMotor": abs(degrees(end["poseYaw"] - end["bodyYaw"])) < 1,
        "settled": not end["following"] and not end["turnClip"],
        "nativeFrames": any(r["screenshot"] for r in rows[1:]),
    }
    if target:
        checks["sixDegreeResidual"] = abs(residual - math.copysign(6, target)) < 0.5
        if segment.name not in ("walk", "run"):
            first_aim = next(abs(v) for _, action, v in segment.events if action == "look" and v)
            limit = 6 if first_aim < 60 else 3
            onset["limitTicks"] = limit
            for signal in ("motorOnsetTicks", "clipOnsetTicks"):
                checks[signal + "WithinLimit"] = onset[signal] is not None and 1 <= onset[signal] <= limit
    if abs(target) >= 39:
        checks["footRoseAbove10mm"] = max(v["mm"] for v in lifts.values()) > 10
    if not target:
        checks["feetStayedForward"] = not clips and all(
            abs(degrees(f[k] - start[k])) < 0.1 for f in rows for k in ("bodyYaw", "poseYaw"))
        checks["continuousIdle"] = all(f["gait"] == "Idle" and not f["following"] for f in rows)
        checks["samePlants"] = all(f[s + "Plant"] and f[s + "PlantId"] == start[s + "PlantId"]
                                   for f in rows for s in ("left", "right"))
        checks["idleDriftWithin1mm"] = max(drift.values()) <= 1
        checks["returnedToNeutral"] = abs(residual) < 0.5
        if segment.name == "orbit":
            checks["independentLook"] = any(f["freeLook"] and abs(degrees(f["viewYaw"] - f["bodyYaw"])) > 100
                                             for f in rows) and not end["freeLook"]
            checks["smallOrbit"] = any(f["freeLook"] and abs(v - 26) < 0.5 for f, v in zip(rows[1:], views))
        else:
            aim = max((v for _, action, v in segment.events if action == "look"), key=abs)
            checks["lookReachedTarget"] = any(abs(v - aim) < 0.5 for v in views)
            if segment.name == "glance":
                checks["fiveDegreeGlance"] = checks["lookReachedTarget"]
            matched = [f for f, v in zip(rows[1:], views) if abs(v - aim) < 0.5]
            checks["headResponded"] = any(math.degrees(f["headYaw"]) * math.copysign(1, aim) > 0.5
                                          for f in matched)
            if abs(aim) > 25:
                checks["torsoPrepared"] = peak_spine * math.copysign(1, aim) > 0.1
            else:
                checks["smallLookStayedInHead"] = all(abs(math.degrees(f["spineYaw"])) < 0.5 for f in matched)
            if segment.name == "slow":
                checks["gradualLook"] = sum(2 < v < 28 for v in views) >= 3
            if segment.name == "brief-look":
                release = next((f["tick"] for f, v in zip(rows[1:], views)
                                if onset["viewTick"] is not None and f["tick"] > onset["viewTick"] and abs(v) < 0.5), None)
                onset["neutralTick"] = release
                onset["observedHoldTicks"] = release - onset["viewTick"] if release is not None else None
                if dispatch:
                    onset["commandHoldTicks"] = dispatch[1]["tick"] - dispatch[0]["tick"]
                checks["briefLookUndone"] = release is not None
    elif segment.name in ("walk", "run"):
        checks["turnedDuringGait"] = any(b["gait"] == segment.name.title() and
                                          abs(degrees(b["bodyYaw"] - a["bodyYaw"])) > 0.25
                                          for a, b in zip(rows, rows[1:]))
        checks["moved"] = math.dist(start["feet"], end["feet"]) > 0.2
    elif segment.name == "reversal":
        checks["reversedBeforeSettling"] = max(degrees(f["bodyYaw"] - start["bodyYaw"]) for f in rows) > 5
        checks["bothDirections"] = all(any(c.startswith("Turn" + side) for c in clips) for side in ("Left", "Right"))
    elif segment.name == "step-walk":
        walk = next((i for i, f in enumerate(rows) if f["gait"] == "Walk"), None)
        checks["stepBeforeWalk"] = walk is not None and any(f["turnClip"] for f in rows[:walk])
        checks["walkReleasedStep"] = walk is not None and not any(f["turnClip"] for f in rows[walk:])
        checks["walkMovedAndStopped"] = math.dist(start["feet"], end["feet"]) > 0.1 and end["gait"] == "Idle"
    elif segment.name == "wave":
        checks["waveDuringTurn"] = any(f["waveTime"] > 0 and f["turnClip"] for f in rows)
    elif segment.name == "perspective":
        checks["bothViews"] = any(f["firstPersonWeight"] == 1 for f in rows) and end["firstPersonWeight"] == 0
        checks["blendDuringTurn"] = any(0 < f["firstPersonWeight"] < 1 and f["turnClip"] for f in rows)
    else:
        side = "Right" if target > 0 else "Left"
        size = min((20, 45, 90, 180), key=lambda n: abs(n - abs(target)))
        checks["authoredClip"] = "Turn" + side + str(size) in clips
        checks["matchingDirection"] = bool(clips) and all(c.startswith("Turn" + side) for c in clips)
        checks["plantedDuringTurn"] = any(f["turnClip"] and (f["leftPlant"] or f["rightPlant"]) for f in rows)
        checks["inPlace"] = max(math.dist(f["feet"], start["feet"]) for f in rows) < 0.001
    return {"name": segment.name, "start": sample_at(start), "end": sample_at(end),
            "targetDegrees": target, "motorDegrees": body, "poseDegrees": pose,
            "motorGain": body / target if target else None, "poseGain": pose / target if target else None,
            "viewResidualDegrees": residual, "clips": clips, "peakSpineDegrees": peak_spine,
            "latency": onset, "lookCommands": dispatch, "maxFootTravelMm": drift,
            "swingLift": lifts, "checks": checks}


def verify_row(row):
    for key in ("bodyYaw", "poseYaw", "viewYaw", "headYaw", "spineYaw", "seconds"):
        check(math.isfinite(row[key]), f"Invalid {key}")
    check(type(row["advancedTurn"]) is bool and re.fullmatch(r"(?:Turn(?:Left|Right)(?:20|45|90|180))?",
                                                            row["turnClip"]), "Invalid turn telemetry")
    for side in ("left", "right"):
        point = row[side + "Foot"]
        identity = row[side + "PlantId"]
        slip = row[side + "SlipMm"]
        check(math.isfinite(row.get(side + "SlipRadians", 0)), f"Invalid {side} angular slip")
        check(type(row[side + "Plant"]) is bool and type(identity) is int and 0 <= identity < 2**64,
              f"Invalid {side} contact")
        check(len(point) == 3 and all(map(math.isfinite, point)) and math.isfinite(slip) and slip >= 0,
              f"Invalid {side} coordinates or slip")


def perform(p, dispatch=None):
    verify_row(p.state)
    # The open corner keeps the rotating boom away from the mirror and doors.
    p.align(0)
    p.walk(0, 12.5)
    p.walk(2, 8.65)
    p.window.scroll(-2)
    p.event("wheel", dy=-2)
    p.look(pitch=5)
    p.step(60)
    start = len(p.frames) - 1
    origin = p.state["tick"]
    offset = 0
    boundaries = []
    renewal = 0
    for segment in route():
        boundaries.append(len(p.frames) - 1 - start)
        p.event("segment", segment=segment.name, target=segment.motor)
        heading = p.state["bodyYaw"]
        start_tick = p.state["tick"]
        sent_pixels = 0
        commands = []
        if dispatch is not None:
            dispatch[segment.name] = commands
        actions = list(segment.events)
        # Renew the native six-second photo session every 5.5 seconds.
        while renewal < offset + segment.ticks:
            actions.append((renewal - offset, "burst", True))
            renewal += 330
        for tick, control, value in sorted(actions, key=lambda a: (a[0], a[1] != "burst")):
            due = origin + offset + tick
            rapid = segment.name in ("brief-look", "slow") and control == "look"
            if rapid:
                due = start_tick + tick
            p.until(lambda state: state["tick"] >= due, control)
            if control == "look":
                # Native pointer messages can coalesce between renders. Skip
                # expired ramp samples and use the actual view below for the
                # next delta, including the final target and return to center.
                if segment.name == "slow" and tick < 29 and p.state["tick"] > due:
                    continue
                if segment.name == "brief-look":
                    pixels = round(math.radians(value) / SENSITIVITY)
                    commands.append({"tick": p.state["tick"], "scheduled": due, "degrees": value})
                    p.pointer(pixels - sent_pixels, 0)
                    p.key("shot", tick == 0)
                    sent_pixels = pixels
                    continue
                # Apply a *relative* cursor delta to the current view. Do not
                # wrap a requested 184° bearing back to the opposite side.
                delta = value - degrees(p.state["viewYaw"] - heading)
                commands.append({"tick": p.state["tick"], "scheduled": due, "degrees": value})
                p.look(delta, 5 - math.degrees(p.state["viewPitch"]))
            elif control == "burst":
                p.tap("burst", after=0)
            else:
                p.key(control, value)
        offset += segment.ticks
        p.until(lambda state: state["tick"] >= origin + offset, segment.name, 40)
    check(not p.held, "Turn route left keys down")
    boundaries.append(len(p.frames) - 1 - start)
    rows = p.frames[start:]
    return rows, boundaries


def analyse(rows, boundaries, dispatch=None):
    segments = list(route())
    check(len(boundaries) == len(segments) + 1 and boundaries[0] == 0 and boundaries[-1] == len(rows) - 1
          and all(a < b for a, b in zip(boundaries, boundaries[1:])), "Incomplete turn segments")
    for row in rows:
        verify_row(row)
    results = [inspect_segment(segment, rows[a:b + 1], (dispatch or {}).get(segment.name, [])) for segment, a, b in
               zip(segments, boundaries, boundaries[1:])]
    drift = contacts(rows)
    burst = [{"tick": f["tick"], "file": f["screenshot"]} for f in rows if f["screenshot"]]
    check(all(re.fullmatch(r"shot-\d+\.png", f["file"]) for f in burst), "Invalid screenshot name")
    gaps = [b["tick"] - a["tick"] for a, b in zip(burst, burst[1:])]
    checks = {
        "advancedTurn": all(f["advancedTurn"] for f in rows),
        "continuousTelemetry": all(b["frame"] == a["frame"] + 1 and b["tick"] >= a["tick"]
                                   for a, b in zip(rows, rows[1:])),
        "flatFloor": max(abs(f["feet"][1] - rows[0]["feet"][1]) for f in rows) < 0.001,
        "bothFeetMeasured": all(any(span["side"] == side and span["samples"] >= 2 for span in drift["plants"])
                                for side in ("left", "right")),
        "within1mm": not drift["exceedances"],
        "continuousPhotos": bool(gaps) and max(gaps) <= HZ // 2 and
                            burst[0]["tick"] - rows[0]["tick"] < HZ // 2 and
                            rows[-1]["tick"] - burst[-1]["tick"] < HZ // 2,
    }
    failures = [name for name, passed in checks.items() if not passed]
    failures.extend(f"{r['name']} {name}" for r in results for name, passed in r["checks"].items() if not passed)
    return {"firstFrame": rows[0]["frame"], "lastFrame": rows[-1]["frame"],
            "duration": rows[-1]["seconds"] - rows[0]["seconds"], "renderedFrames": len(rows),
            "segments": results, "contacts": drift, "checks": checks, "failures": failures, "burst": burst}


def run(args):
    exe = args.project / "Lumen.exe"
    check(re.fullmatch(r"[1-9]\d{2,3}x[1-9]\d{2,3}", args.size), "Expected a window size like 1280x720")
    check(not args.output.exists() and not args.output.is_relative_to(args.project), "Choose a new separate output folder")
    check(exe.is_file() and (args.project / "Lumen.pixie").is_file(), "Missing exported player or project")
    check((args.profile == "devops") == (args.project / "pixie-test-build.json").is_file(),
          "Mismatch between profile and private test bundle marker")
    check(not (args.project / "src").exists(), "Supply an isolated export")
    inventory = player_inventory(args.project, args.require_violeta)
    args.output.mkdir(parents=True)
    captures = args.output / "captures"
    captures.mkdir()
    cwd = args.project
    if args.profile == "shipping":
        cwd = args.output / "cwd"
        cwd.mkdir()
    summary = args.output / "run.json"
    info = {**inventory, "profile": args.profile, "package": str(args.project), "exeSha256": digest(exe.read_bytes()),
            "requestedSize": args.size, "cwd": str(cwd), "input": "Private window messages",
            "visualAcceptance": "Pending independent review", "automation": "running"}
    record(summary, info)
    try:
        with (args.output / "events.jsonl").open("x", encoding="utf-8") as trace:
            with Desktop().open(exe, cwd, captures, args.size, args.startup_timeout) as window:
                player = Player(window, captures, trace, info)
                player.initialize(args.startup_timeout)
                dispatch = {}
                rows, boundaries = perform(player, dispatch)
        info.update(analyse(rows, boundaries, dispatch))
        if len(info["burst"]) >= 2:
            info["animation"] = package(captures, info["burst"], args.output / "turns.apng")
        info["automation"] = "check failed" if info["failures"] else "completed"
        print(f"{len(info['burst'])} native captures over {info['duration']:.2f} seconds")
        print("World displacement (mm)", info["contacts"]["driftMm"])
        print("Reported slip (mm)", info["contacts"]["reportedMm"])
        print("Review", summary)
    except Exception as error:
        info.update(automation="failed", error=f"{type(error).__name__}: {error}")
        raise
    finally:
        record(summary, info)
    check(not info["failures"], ", ".join(info["failures"]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--profile", choices=("shipping", "devops"), default="shipping")
    parser.add_argument("--require-violeta", action="store_true", help="Require Violeta and exclude the long-hair study")
    parser.add_argument("--project", type=Path, help="Isolated export containing Lumen.exe")
    parser.add_argument("--output", type=Path, help="New evidence folder outside the export")
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--startup-timeout", type=int, default=90)
    parser.add_argument("--mcp", type=Path, help="Optional PixieMcp DLL or executable for a visual-only DevOps replay")
    parser.add_argument("--sdk", type=Path, help="Matching private SDK for --mcp")
    parser.add_argument("--plan", action="store_true", help="Print the input schedule without launching Lumen")
    args = parser.parse_args()
    if args.plan:
        print(json.dumps({"seconds": sum(s.ticks for s in route()) / HZ, "ticksPerSecond": HZ,
                          "segments": [asdict(s) for s in route()]}, indent=2))
        return
    if not args.project or not args.output or args.startup_timeout <= 0:
        parser.error("Supply --project, --output and a positive startup timeout")
    args.project = args.project.resolve()
    args.output = args.output.resolve()
    if args.mcp or args.sdk:
        if args.profile != "devops" or not args.mcp or not args.sdk:
            parser.error("The optional visual replay requires --profile devops, --mcp and --sdk")
        args.mcp = args.mcp.resolve()
        args.sdk = args.sdk.resolve()
        if args.mcp.suffix.lower() not in (".dll", ".exe"):
            parser.error("Specify the PixieMcp DLL or executable")
        if args.output.exists() or any(args.output.is_relative_to(p) for p in (args.sdk, args.project)):
            parser.error("Choose a new output folder outside the SDK and export")
        visual_replay(args)
    else:
        run(args)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        sys.exit(f"Lumen turn acceptance failed: {error}")
