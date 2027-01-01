"""Compare diagonal locomotion in two exports with the same private-window route."""
import argparse
from collections import Counter
from dataclasses import asdict, dataclass
import json
import math
from pathlib import Path
import re
import statistics
import sys

from desktop import Desktop
from mirror import package
from routes import HZ
from run import check, digest, player_inventory, record
from shipping import Player, wrap
from turns import contacts, degrees, metrics, sample_at


@dataclass(frozen=True)
class Segment:
    name: str
    run: bool
    holds: tuple  # (keys, simulation ticks)


def route():
    # At -45 degrees WD/SA follow the east aisle and WA/SD the south aisle.
    # Each return undoes the outbound displacement without moving the camera.
    for running, ticks in ((False, 168), (True, 120)):
        for keys in ("WD", "SA", "WA", "SD"):
            yield Segment(("run-" if running else "walk-") + keys, running, ((keys, ticks),))
    for running, lead, middle in ((False, 18, 38), (True, 10, 30)):
        for first, diagonal, last in (("D", "WD", "W"), ("S", "SA", "A")):
            yield Segment(("run-change-" if running else "walk-change-") + diagonal, running,
                          ((first, lead), (diagonal, middle), (last, lead)))


def finite_point(point):
    return len(point) == 3 and all(map(math.isfinite, point))


def project(point, origin, axis):
    return (point[0] - origin[0]) * axis[0] + (point[2] - origin[2]) * axis[1]


def joint_motion(rows, name, forward, lateral):
    """Fit a common horizontal axis after subtracting each joint's own mean."""
    if not all(side + name in f for f in rows for side in ("left", "right")):
        return None
    samples = []
    transverse = {}
    for side in ("left", "right"):
        points = [f[side + name] for f in rows]
        check(all(map(finite_point, points)), f"Invalid {side} {name} marker")
        along = [project(v, f["feet"], forward) for v, f in zip(points, rows)]
        across = [project(v, f["feet"], lateral) for v, f in zip(points, rows)]
        transverse[side] = across
        x, z = statistics.fmean(along), statistics.fmean(across)
        samples.extend((a - x, b - z) for a, b in zip(along, across))
    aa = sum(a * a for a, _ in samples)
    ab = sum(a * b for a, b in samples)
    bb = sum(b * b for _, b in samples)
    separation = [1000 * (r - l) for l, r in zip(transverse["left"], transverse["right"])]
    narrowest = min(range(len(rows)), key=separation.__getitem__)
    return {
        "axisErrorDegrees": math.degrees(math.atan2(2 * ab, aa - bb)) / 2 if aa + bb > 1e-10 else None,
        "lateralRmsMm": 1000 * math.sqrt(bb / len(samples)),
        "longitudinalRmsMm": 1000 * math.sqrt(aa / len(samples)),
        "minSeparationMm": separation[narrowest], "minSeparationAt": sample_at(rows[narrowest]),
        "crossedFrames": sum(width < 0 for width in separation), "frames": len(rows),
    }


def inspect_segment(segment, frames):
    start, end = frames[0], frames[-1]
    yaw = start["bodyYaw"]
    result = {
        "name": segment.name, "start": sample_at(start), "end": sample_at(end),
        "startFeet": start["feet"], "endFeet": end["feet"],
        "gaits": dict(Counter(f["gait"] for f in frames[1:])),
        "bodyDriftDegrees": max(abs(degrees(f["bodyYaw"] - yaw)) for f in frames),
        "poseDriftDegrees": max(abs(degrees(f["poseYaw"] - yaw)) for f in frames),
        "cameraDriftDegrees": max(abs(degrees(f["viewYaw"] - start["viewYaw"])) for f in frames),
        "phaseBacksteps": sum(wrap(b["phase"] - a["phase"]) < -1e-5 for a, b in zip(frames, frames[1:])),
        "maxFrameGapTicks": max(b["tick"] - a["tick"] for a, b in zip(frames, frames[1:])),
    }
    result["checks"] = {"fixedCamera": result["cameraDriftDegrees"] < 0.5 and result["bodyDriftDegrees"] < 0.5,
                        "nativeFrames": any(f["screenshot"] for f in frames[1:])}
    if len(segment.holds) > 1:
        # Keep the full transition, including clip changes and the stride fade.
        result["strideRangeDegrees"] = ([min(math.degrees(f["strideYaw"]) for f in frames),
                                         max(math.degrees(f["strideYaw"]) for f in frames)]
                                        if all("strideYaw" in f for f in frames) else None)
        result["checks"]["continuousTravel"] = all(f["gait"] != "Idle" for f in frames
                                                    if f["tick"] >= start["tick"] + 12)
        return result

    # Allow for the incoming gait blend, delayed delivery and a frame readback.
    rows = [r for r in frames if r["tick"] >= start["tick"] + 18]
    check(len(rows) > 2 and end["tick"] > rows[0]["tick"], f"Insufficient samples for {segment.name}")
    keys = segment.holds[0][0]
    side, sense = (1 if "D" in keys else -1), (1 if "W" in keys else -1)
    angle = math.atan2(side, sense)
    heading = yaw + angle
    forward = math.sin(heading), -math.cos(heading)
    # Use anatomical right even while walking backwards.
    lateral = sense * math.cos(heading), sense * math.sin(heading)
    first = rows[0]
    origin, finish = first["feet"], end["feet"]
    duration = (end["tick"] - first["tick"]) / HZ
    dx, dz = finish[0] - origin[0], finish[2] - origin[2]
    speed = math.hypot(dx, dz) / duration
    expected_speed = 4.0 if segment.run else 1.6
    actual = math.atan2(dx, -dz)
    cycles = sum(wrap(b["phase"] - a["phase"]) for a, b in zip(rows, rows[1:])) / math.tau
    stride_target = 45 * side * sense
    strides = [math.degrees(f["strideYaw"]) for f in rows if "strideYaw" in f]
    stance = contacts(rows)
    result.update({
        "keys": keys, "steadyStart": sample_at(first), "steadySeconds": duration,
        "expectedSpeedMps": expected_speed, "speedMps": speed, "cycles": cycles,
        "bodyYawDegrees": math.degrees(yaw), "expectedLocalDegrees": math.degrees(angle),
        "actualLocalDegrees": degrees(actual - yaw), "travelErrorDegrees": degrees(actual - heading),
        "crossTrackMm": max(abs(1000 * project(f["feet"], origin, lateral)) for f in rows),
        "expectedStrideDegrees": stride_target,
        "strideYawDegrees": statistics.median(strides) if strides else None,
        "strideErrorDegrees": metrics([abs(degrees(math.radians(v - stride_target))) for v in strides]),
        "ankles": joint_motion(rows, "Foot", forward, lateral),
        "knees": joint_motion(rows, "Knee", forward, lateral),
        "stance": {key: stance[key] for key in ("driftMm", "adjacentMm", "reportedMm", "reportedAngleDegrees")},
        "plantSpans": len(stance["plants"]), "exceedances": len(stance["exceedances"]),
    })
    result["checks"].update(twoCycles=cycles >= 2, speed=abs(speed - expected_speed) < 0.05,
                            direction=abs(result["travelErrorDegrees"]) < 1,
                            straightRoute=result["crossTrackMm"] < 30)
    return result


def perform(p):
    p.align(0)
    p.walk(0, 13.15)
    p.walk(2, 9.15)
    p.align(-45)
    p.window.scroll(-2)
    p.event("wheel", dy=-2)
    p.look(pitch=5)
    p.step(75)
    p.until(lambda s: not s["turnClip"] and s["gait"] == "Idle", "neutral stance")
    first = len(p.frames) - 1
    bounds = []
    for segment in route():
        print(segment.name, flush=True)
        p.tap("burst", after=0)
        begin = len(p.frames) - 1 - first
        p.event("segment", segment=segment.name)
        if segment.run:
            p.key("shift", True)
        held = ""
        for keys, ticks in segment.holds:
            for key in keys:
                if key not in held:
                    p.key(key, True)
            for key in held:
                if key not in keys:
                    p.key(key, False)
            held = keys
            p.step(ticks)
        bounds.append((begin, len(p.frames) - 1 - first))
        for key in held:
            p.key(key, False)
        if segment.run:
            p.key("shift", False)
        p.until(lambda s: s["gait"] == "Idle", "stop between passes")
        p.step(20)
    check(not p.held, "The route left keys down")
    return p.frames[first:], bounds


def analyse(rows, bounds):
    check(len(bounds) == len(list(route())), "Incomplete diagonal route")
    for row in rows:
        check(finite_point(row["feet"]) and all(math.isfinite(row[k]) for k in
               ("phase", "seconds", "viewYaw", "bodyYaw", "poseYaw")), "Invalid motion sample")
        for side in ("left", "right"):
            check(finite_point(row[side + "Foot"]) and math.isfinite(row[side + "SlipMm"]),
                  "Invalid contact sample")
        check(math.isfinite(row.get("strideYaw", 0)), "Invalid stride yaw")
    segments = [inspect_segment(s, rows[a:b + 1]) for s, (a, b) in zip(route(), bounds)]
    burst = [{"tick": f["tick"], "file": f["screenshot"]} for f in rows if f["screenshot"]]
    check(all(re.fullmatch(r"shot-\d+\.png", f["file"]) for f in burst), "Unexpected native capture name")
    checks = {"flatFloor": max(abs(f["feet"][1] - rows[0]["feet"][1]) for f in rows) < 0.001,
              "fixedHeading": max(abs(degrees(f["bodyYaw"]) + 45) for f in rows) < 1,
              "continuousFrames": all(b["frame"] == a["frame"] + 1 and b["tick"] >= a["tick"]
                                      for a, b in zip(rows, rows[1:])),
              "active": all(f["focused"] and f["active"] and not f["seated"] for f in rows)}
    failures = [name for name, ok in checks.items() if not ok]
    failures.extend(f"{s['name']} {label}" for s in segments for label, ok in s["checks"].items() if not ok)
    return {"segments": segments, "firstFrame": rows[0]["frame"], "lastFrame": rows[-1]["frame"],
            "duration": rows[-1]["seconds"] - rows[0]["seconds"], "renderedFrames": len(rows),
            "checks": checks, "failures": failures, "burst": burst, "contacts": contacts(rows)}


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
            "visualAcceptance": "Review limb alignment and contacts separately from route delivery",
            "automation": "running"}
    record(summary, info)
    try:
        with (args.output / "events.jsonl").open("x", encoding="utf-8") as trace:
            with Desktop().open(exe, cwd, captures, args.size, args.startup_timeout) as window:
                player = Player(window, captures, trace, info)
                player.initialize(args.startup_timeout)
                rows, bounds = perform(player)
        info.update(analyse(rows, bounds))
        if len(info["burst"]) >= 2:
            info["animation"] = package(captures, info["burst"], args.output / "diagonals.apng")
        info["automation"] = "check failed" if info["failures"] else "completed"
        for segment in info["segments"]:
            if "ankles" in segment:
                print(segment["name"], "speed", round(segment["speedMps"], 3),
                      "ankle axis error", segment["ankles"]["axisErrorDegrees"],
                      "crossed frames", segment["ankles"]["crossedFrames"])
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
    parser.add_argument("--plan", action="store_true", help="Print the route without launching Lumen")
    args = parser.parse_args()
    if args.plan:
        print(json.dumps({"ticksPerSecond": HZ, "bodyYawDegrees": -45,
                          "segments": [asdict(s) for s in route()]}, indent=2))
        return
    if not args.project or not args.output or args.startup_timeout <= 0:
        parser.error("Supply --project, --output and a positive startup timeout")
    args.project = args.project.resolve()
    args.output = args.output.resolve()
    run(args)


if __name__ == "__main__":
    try:
        main()
    except Exception as error:
        sys.exit(f"Lumen diagonal route failed: {error}")
