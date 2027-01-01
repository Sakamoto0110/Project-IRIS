"""Replay a deterministic bridge route in isolated Pixie development players."""

import argparse
import csv
import ctypes
import hashlib
import json
import math
import os
from pathlib import Path
import platform
import re
import statistics
import subprocess
import sys
import time


def write_json(path, data):
    with path.open("x", encoding="utf-8") as stream:
        json.dump(data, stream, ensure_ascii=False, indent=2, allow_nan=False)
        stream.write("\n")


def sha256(path):
    digest = hashlib.sha256()
    with path.open("rb") as stream:
        for block in iter(lambda: stream.read(1024 * 1024), b""):
            digest.update(block)
    return digest.hexdigest()


def revision(project):
    def git(*args):
        return subprocess.check_output(["git", "-C", project, *args], text=True).strip()
    return {"head": git("rev-parse", "HEAD"), "dirty": bool(git("status", "--porcelain"))}


def summary(values):
    """Use nearest-rank p95. An empty series is unavailable, never a zero-cost pass."""
    series = sorted(values)
    if not series:
        return None
    if not all(math.isfinite(value) for value in series):
        raise ValueError("Non-finite metric")
    return {"count": len(series), "median": statistics.median(series),
            "p95": series[math.ceil(0.95 * len(series)) - 1], "max": series[-1]}


def run_process(command, env, log, cwd, timeout):
    """Read peak resident bytes from the OS high-water mark of this child only."""
    if os.name == "nt":
        from ctypes import wintypes

        class Counters(ctypes.Structure):
            _fields_ = [("size", wintypes.DWORD), ("faults", wintypes.DWORD),
                        ("peak", ctypes.c_size_t), ("other", ctypes.c_size_t * 7)]

        kernel = ctypes.WinDLL("kernel32", use_last_error=True)
        kernel.OpenProcess.argtypes = [wintypes.DWORD, wintypes.BOOL, wintypes.DWORD]
        kernel.OpenProcess.restype = wintypes.HANDLE
        kernel.CloseHandle.argtypes = [wintypes.HANDLE]
        query = ctypes.WinDLL("psapi", use_last_error=True).GetProcessMemoryInfo
        query.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]
        query.restype = wintypes.BOOL
    elif not sys.platform.startswith("linux"):
        raise RuntimeError("Peak memory measurement requires Windows or Linux")

    peak = 0
    with log.open("xb") as stream, subprocess.Popen(command, cwd=cwd, env=env, stdout=stream,
                                                     stderr=subprocess.STDOUT) as player:
        handle = None
        try:
            if os.name == "nt":
                handle = kernel.OpenProcess(0x0400 | 0x0010, False, player.pid)
                if not handle:
                    raise ctypes.WinError(ctypes.get_last_error())
            deadline = time.monotonic() + timeout
            while player.poll() is None:
                if time.monotonic() >= deadline:
                    raise TimeoutError(f"Player timeout. Inspect {log}")
                if handle:
                    counters = Counters()
                    counters.size = ctypes.sizeof(counters)
                    if query(handle, ctypes.byref(counters), counters.size):
                        peak = max(peak, counters.peak)
                else:
                    try:
                        status = Path(f"/proc/{player.pid}/status").read_text()
                        match = re.search(r"VmHWM:\s+(\d+)\s+kB", status)
                        if match:
                            peak = max(peak, int(match[1]) * 1024)
                    except (FileNotFoundError, ProcessLookupError):
                        pass
                try:
                    player.wait(timeout=0.1)
                except subprocess.TimeoutExpired:
                    pass
        finally:
            if handle:
                kernel.CloseHandle(handle)
            if player.poll() is None:
                player.kill()
        if player.returncode:
            raise RuntimeError(f"Player exited with {player.returncode}. Inspect {log}")
    if not peak:
        raise RuntimeError(f"Cannot read the player's peak memory. Inspect {log}")
    return peak


def numbers(path):
    with path.open(encoding="utf-8", newline="") as stream:
        for record in csv.DictReader(stream):
            row = {key: float(value) for key, value in record.items()}
            if not all(math.isfinite(value) for value in row.values()):
                raise ValueError(f"Non-finite sample in {path}")
            yield row


def traces(folder, scene):
    actors = scene["actors"]
    rows = list(numbers(folder / "poses.csv"))
    if len(rows) != scene["frames"] * len(actors):
        raise ValueError(f"Incomplete pose trace in {folder}")
    for index, row in enumerate(rows):
        frame, actor = divmod(index, len(actors))
        if row["frame"] != frame or row["actor"] != actor:
            raise ValueError("Pose order changed")
        duration = actors[actor]["duration"]
        start = (0.47 + 1.37 * actor) % duration
        target = start + scene["step"] * (scene["warmup"] + frame + 1)
        if abs(math.remainder(row["clock"] - target, duration)) > 1e-7:
            raise ValueError(f"Animation clock drift in {folder} at frame {frame}, actor {actor}")
    return rows


def compare_poses(joints, before, after):
    if len(before) != len(after):
        raise ValueError("Pose sample counts differ")
    drift = max(abs(a["clock"] - b["clock"]) for a, b in zip(before, after))
    if drift > 1e-7:
        raise ValueError(f"Clock mismatch between paired runs ({drift} s)")
    errors = {}
    for joint in joints:
        keys = [f"{joint}.{axis}" for axis in "xyz"]
        errors[joint] = summary(1000 * math.sqrt(sum((a[k] - b[k]) ** 2 for k in keys))
                                for a, b in zip(before, after))
    return {"maxClockDriftSeconds": drift, "jointPositionErrorMm": errors}


def measure(args, count, mirror, optimized):
    mode = "optimized" if optimized else "baseline"
    case = f"{count:02d}-{'mirror' if mirror else 'plain'}-{mode}"
    folder = args.output / case
    folder.mkdir()
    config = {"count": count, "optimized": optimized, "mirror": mirror,
              "warmup": args.warmup, "frames": args.frames}
    path = folder / "case.json"
    write_json(path, config)
    env = dict(os.environ)
    env.pop("LUMEN_F10_DEMO", None)
    env.pop("LUMEN_CAPTURE_DIR", None)  # An interactive trace would add per-frame disk I/O.
    env["LUMEN_IRIS_CROWD"] = str(path)
    # Pixie supplies neutral input in finite-step runs. One extra render collects
    # the last interval and captures the last measured pose, after sampling ends.
    command = [args.player, "--project", args.project, "--size", args.size, "--ups", "60",
               "--fps", "0", "--vsync", "off", "--telemetry", "on", "--seed", "280106",
               "--quit-after-steps", str(args.frames + args.warmup + 1),
               "--screenshot", folder / "last.png"]
    print(f"Running {case}", flush=True)
    log = folder / "player.log"
    peak = run_process(command, env, log, args.project, args.timeout)
    if not (folder / "scene.json").is_file():
        raise RuntimeError(f"Missing crowd report. Check PIXIE_DEV_CHANNEL, CDC walking and {log}")
    if not (folder / "last.png").is_file():
        raise RuntimeError(f"Missing capture in {folder}")
    scene = json.loads((folder / "scene.json").read_text(encoding="utf-8"))
    if any(scene[key] != config[key] for key in ("mirror", "optimized", "frames", "warmup")):
        raise ValueError(f"Case mismatch in {folder}")
    actors = scene["actors"]
    if len(actors) != count or scene["resolution"] != [int(n) for n in args.size.split("x")]:
        raise ValueError(f"Unexpected actor count or resolution in {folder}")
    rows = list(numbers(folder / "frames.csv"))
    if len(rows) != args.frames or any(row["frame"] != i or row["frameMs"] <= 0
                                       for i, row in enumerate(rows)):
        raise ValueError(f"Incomplete frame trace in {folder}")
    route = [tuple(row[k] for k in ("eyeX", "eyeY", "eyeZ")) for row in rows]
    poses = traces(folder, scene)
    metrics = {key: summary(row[key] for row in rows if row[key] >= 0)
               for key in ("frameMs", "animationMs", "skinUploadMs", "reflectionCpuMs", "reflectionGpuMs")}
    reflections = metrics["reflectionCpuMs"]
    if mirror and (not reflections or reflections["count"] != args.frames):
        raise ValueError(f"Reflection did not render on every frame in {folder}")
    if not mirror and (reflections or metrics["reflectionGpuMs"]):
        raise ValueError(f"Unexpected reflection work in {folder}")
    updates = sum(row["updates"] for row in rows)
    if (optimized and updates >= args.frames * count) or (not optimized and updates != args.frames * count):
        raise ValueError(f"Unexpected animation sample count in {folder}")
    hardware = dict(re.findall(r"(GL_(?:VENDOR|VERSION|RENDERER)): ([^\r\n]+)",
                               log.read_text(encoding="utf-8", errors="replace")))
    if "GL_RENDERER" not in hardware:
        raise ValueError(f"Missing graphics hardware identity in {log}")
    report = {"case": case, "peakResidentBytes": peak, "metrics": metrics,
              "trianglesPerPass": sum(a["triangles"] for a in actors), "poseUpdates": int(updates),
              "animationAndSkinPerActorMs": summary((r["animationMs"] + r["skinUploadMs"]) / count for r in rows),
              "visualReview": "pending", "capture": f"{case}/last.png"}
    write_json(folder / "metrics.json", report)
    return report, poses, route, hardware, scene["joints"]


def markdown(data):
    def pair(values):
        if values is None:
            return "—"
        return f"{values['median']:.2f} / {values['p95']:.2f}"

    rows = ["# Iris bridge replay", "",
            f"{data['graphics']['GL_RENDERER']} at {data['resolution']}, vsync off, 60 fixed updates/s.",
            f"Each case has {data['warmup']} warm-up frames and {data['frames']} measured frames.",
            "Times show median / p95 in milliseconds. Peak memory is the process resident high-water mark.",
            "GPU samples are asynchronous. A dash means no sample was available.",
            "Review each capture for visible defects before accepting a budget.", "",
            "| Case | Frame | Animation | Skin and upload | Reflection CPU | Reflection GPU | Peak MiB |",
            "| --- | --- | --- | --- | --- | --- | --- |"]
    for item in data["runs"]:
        metrics = item["metrics"]
        times = " | ".join(pair(metrics[k]) for k in
                           ("frameMs", "animationMs", "skinUploadMs", "reflectionCpuMs", "reflectionGpuMs"))
        rows.append(f"| [{item['case']}]({item['capture']}) | {times} | {item['peakResidentBytes']/2**20:.1f} |")
    rows += ["", "## Paired runs", "",
             "Positive gains mean shorter p95 intervals. Joint errors compare the same actor and frame in world space.",
             "", "| NPCs | Mirror | Frame gain | Pose CPU gain per actor | Peak memory change | Worst joint p95 |",
             "| --- | --- | --- | --- | --- | --- |"]
    for pair_data in data["comparisons"]:
        errors = pair_data["jointPositionErrorMm"]
        worst = max(errors, key=lambda key: errors[key]["p95"])
        rows.append(f"| {pair_data['count']} | {'On' if pair_data['mirror'] else 'Off'} | "
                    f"{pair_data['frameGainPercent']:.1f}% | {pair_data['actorGainPercent']:.1f}% | "
                    f"{pair_data['peakChangeBytes']/2**20:+.1f} MiB | {worst} {errors[worst]['p95']:.1f} mm |")
    rows += ["", "## Provisional timing limits", "",
             "Each limit is the largest tested optimized count meeting the p95 target at that and every lower "
             "tested count in both mirror states. No interpolation or visual approval is implied.", ""]
    for hz, budget in data["timingLimits"].items():
        rows.append(f"- {hz} FPS — {budget if budget else 'no tested count'}")
    return "\n".join(rows) + "\n"


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("player", type=Path, help="Lumen development player executable")
    checkout = Path(__file__).resolve().parents[2]
    parser.add_argument("--project", type=Path, default=checkout,
                        help="Runtime project and player working directory, including an isolated package")
    parser.add_argument("--source", type=Path, default=checkout,
                        help="Lumen Git checkout for revision metadata (defaults to this script's checkout)")
    parser.add_argument("--output", required=True, type=Path, help="New private output directory")
    parser.add_argument("--engine", type=Path, help="Optional engine checkout for revision metadata")
    parser.add_argument("--sdk-json", type=Path, help="Optional SDK manifest for identity hashing")
    parser.add_argument("--counts", type=int, nargs="+", default=[1, 4, 8])
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--frames", type=int, default=120)
    parser.add_argument("--warmup", type=int, default=24)
    parser.add_argument("--timeout", type=float, default=600, help="Timeout per process in seconds")
    args = parser.parse_args()
    args.counts = sorted(set(args.counts))
    args.project = args.project.resolve(strict=True)
    args.source = args.source.resolve(strict=True)
    args.player = args.player.resolve(strict=True)
    args.output = args.output.resolve()
    if not (1 <= min(args.counts) <= max(args.counts) <= 12 and 2 <= args.frames <= 3600
            and 4 <= args.warmup <= 3600 and math.isfinite(args.timeout) and args.timeout > 0):
        parser.error("Choose 1–12 actors, 2–3600 measured frames, 4–3600 warm-up frames and a positive timeout")
    if not re.fullmatch(r"[1-9]\d{0,4}x[1-9]\d{0,4}", args.size):
        parser.error("Expected a framebuffer size such as 1280x720")
    if args.output.exists():
        parser.error("Use a new output directory to keep previous measurements intact")
    data = {"platform": platform.platform(), "processor": platform.processor(), "resolution": args.size,
            "playerSha256": sha256(args.player), "project": revision(args.source),
            "frames": args.frames, "warmup": args.warmup, "counts": args.counts,
            "runs": [], "comparisons": [], "timingLimits": {}}
    if args.engine:
        data["engine"] = revision(args.engine.resolve(strict=True))
    if args.sdk_json:
        data["sdkManifestSha256"] = sha256(args.sdk_json)
    args.output.mkdir(parents=True)
    reference = None
    worst = {}
    for count in args.counts:
        worst[count] = 0
        for mirror in (False, True):
            runs = []
            traces_by_mode = []
            for optimized in (False, True):
                result, poses, route, hardware, joints = measure(args, count, mirror, optimized)
                if reference is None:
                    reference = route, hardware, joints
                    data["graphics"] = hardware
                elif reference != (route, hardware, joints):
                    raise ValueError("Route, renderer or tracked joints changed during replay")
                runs.append(result)
                traces_by_mode.append(poses)
                data["runs"].append(result)
            before, after = runs
            first = before["metrics"]["frameMs"]["p95"]
            second = after["metrics"]["frameMs"]["p95"]
            worst[count] = max(worst[count], second)
            actor_before = before["animationAndSkinPerActorMs"]["p95"]
            actor_after = after["animationAndSkinPerActorMs"]["p95"]
            if actor_before <= 0:
                raise ValueError("Baseline actor cost must be positive")
            data["comparisons"].append({
                "count": count, "mirror": mirror, "frameGainPercent": 100 * (1 - second / first),
                "actorGainPercent": 100 * (1 - actor_after / actor_before),
                "peakChangeBytes": after["peakResidentBytes"] - before["peakResidentBytes"],
                **compare_poses(joints, *traces_by_mode)
            })
    for hz in (60, 30):
        budget = 0
        for count, p95 in worst.items():
            if p95 > 1000 / hz:
                break
            budget = count
        data["timingLimits"][str(hz)] = budget
    write_json(args.output / "summary.json", data)
    report = markdown(data)
    (args.output / "report.md").write_text(report, encoding="utf-8")
    print(report.encode(sys.stdout.encoding or "utf-8", "replace").decode(sys.stdout.encoding or "utf-8"))


if __name__ == "__main__":
    main()
