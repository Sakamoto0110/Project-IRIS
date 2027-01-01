"""Benchmark an exported player via ordinary menu inputs and native frame counters."""
import argparse
import ctypes as ct
from ctypes import wintypes as wt
from pathlib import Path
import time

from desktop import Desktop
from run import VIOLETA, check, digest, player_inventory, record
from shipping import Player

LONG = Path("assets/npcs/NPC-2.8-20261229/Depth-Long/Iris-long.glb")
# Each row is (scale percentage, SMAA preset, MSAA samples).
MODES = {"native": (100, 0, 1), "smaa-low": (100, 1, 1), "smaa-ultra": (100, 4, 1),
         "msaa-4": (100, 0, 4), "msaa-max": (100, 0, None), "scale-75": (75, 0, 1),
         "scale-125": (125, 0, 1), "combined": (125, 4, 4), "repeat": (100, 0, 1)}


def settings(p, desired):
    scale, smaa, samples = desired
    counts = p.state["graphics"]["sampleCounts"]
    if samples is None:
        samples = counts[-1]
    check(samples in counts, f"Requested {samples} samples outside {counts}")
    # Use key edges in order. The menu reads events even when several are
    # delivered in one update. No command mutates the renderer directly.
    p.tap("escape", after=2)
    p.until(lambda f: f["graphics"]["menu"], "open settings")
    sequence = ["R"] + ["right"] * smaa + ["down"] + ["right"] * counts.index(samples)
    sequence += ["down"] + ["left" if scale < 100 else "right"] * abs(scale - 100)
    for key in sequence:
        p.key(key, True)
        p.key(key, False)
    p.step(3)
    p.tap("enter", after=3)
    q = p.state["graphics"]
    expected = [(v * scale + 50) // 100 for v in q["output"]]
    check(not q["rejected"] and [q["scale"], q["smaa"], q["samples"]] == [scale, smaa, samples]
          and q["internal"] == expected, f"Settings did not apply: {desired}, observed {q}")
    p.tap("escape", after=3)
    p.until(lambda f: not f["graphics"]["menu"], "resume")
    check(not p.held, "Key still pressed")
    return p.state["graphics"]


def stamp(p):
    """Timestamp the next completed trace record, outside the player's process."""
    old = p.state["frame"]
    p.until(lambda f: f["frame"] > old, "new rendered frame")
    return {"ns": time.perf_counter_ns(), "frame": p.state["frame"], "tick": p.state["tick"]}


def benchmark(p, mode, args):
    quality = settings(p, MODES[mode])
    p.shot(mode)
    # Do not include readback, disk write, input changes or shader creation.
    p.step(4)
    time.sleep(args.warmup)
    p.poll()
    marks = [stamp(p)]
    title = ct.WinDLL("user32").GetWindowTextW
    title.argtypes = [wt.HWND, wt.LPWSTR, ct.c_int]
    titles = []
    first = len(p.frames) - 1
    for _ in range(args.windows):
        deadline = marks[-1]["ns"] + int(args.seconds * 1e9)
        while time.perf_counter_ns() < deadline:
            time.sleep(0.012)
            p.poll()
        marks.append(stamp(p))
        name = ct.create_unicode_buffer(256)
        title(p.window.window, name, len(name))
        titles.append(name.value)
    measured = p.frames[first:]
    start = measured[0]
    check(len(measured) == marks[-1]["frame"] - marks[0]["frame"] + 1, "Lost native frames")
    check(all(f["graphics"] == quality and f["focused"] and f["active"] and not f["screenshot"] and
              not f["showcase"] and f["feet"] == start["feet"] and f["viewYaw"] == start["viewYaw"] and
              f["viewPitch"] == start["viewPitch"] and f["firstPerson"] == start["firstPerson"]
              for f in measured), "Scene or graphics changed inside a timing window")

    def interval(a, b):
        seconds = (b["ns"] - a["ns"]) * 1e-9
        frames = b["frame"] - a["frame"]
        return {"frames": frames, "seconds": seconds, "fps": frames / seconds, "ms": 1000 * seconds / frames,
                "ups": (b["tick"] - a["tick"]) / seconds}

    result = {"mode": mode, "quality": quality, "marks": marks, "nativeTitles": titles,
              "windows": [interval(a, b) for a, b in zip(marks, marks[1:])],
              "view": {key: start[key] for key in ("feet", "viewYaw", "viewPitch", "firstPerson", "resolvedDistance")},
              "bystanders": start.get("bridgeBystanders"), **interval(marks[0], marks[-1])}
    print(f"{mode:<13} {result['ms']:6.2f} ms  {result['fps']:6.1f} FPS   {titles[-1]}", flush=True)
    return result


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--project", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    parser.add_argument("--profile", choices=["devops", "shipping"], required=True)
    parser.add_argument("--before", action="store_true", help="Require the original long-hair study in a historical build")
    parser.add_argument("--compact", action="store_true", help="Run the removal comparison only")
    parser.add_argument("--scenes", nargs="+", choices=["entry", "npcs", "mirror"], default=["entry", "npcs", "mirror"])
    parser.add_argument("--size", default="1280x720")
    parser.add_argument("--seconds", type=float, default=1.85)
    parser.add_argument("--windows", type=int, default=3)
    parser.add_argument("--warmup", type=float, default=1.5)
    args = parser.parse_args()
    args.project, args.output = args.project.resolve(), args.output.resolve()
    exe = args.project / "Lumen.exe"
    check(args.seconds > 0 and args.windows > 0 and args.warmup >= 0, "Invalid duration")
    check(not args.output.is_relative_to(args.project) and not (args.project / "src").exists(), "Expected an isolated export")
    check((args.project / LONG).is_file() == args.before, "Study inventory mismatch")
    check((args.project / "pixie-test-build.json").exists() == (args.profile == "devops"), "Profile mismatch")
    inventory = player_inventory(args.project, not args.before)
    check(inventory["expectedPlayer"] == VIOLETA, "Incorrect player")
    args.output.mkdir(parents=True, exist_ok=False)
    summary = args.output / "benchmark.json"
    report = {"exeSha256": digest(exe.read_bytes()), "runtimeSha256": digest((args.project / "pixie.dll").read_bytes()),
              "profile": args.profile, "before": args.before, "warmup": args.warmup, "seconds": args.seconds,
              "windows": args.windows, "size": args.size, "frameCap": 0, "vsync": False, "ups": 60,
              "requireBridgeRoster": not args.before, "project": str(args.project),
              "results": {}, "shots": {}, **inventory}
    captures = args.output / "captures"
    captures.mkdir()
    cwd = args.project
    if args.profile == "shipping":
        cwd = args.output / "cwd"
        cwd.mkdir()
    try:
        with (args.output / "inputs.jsonl").open("x", encoding="utf-8") as trace:
            with Desktop().open(exe, cwd, captures, args.size, 120, frame_cap=0) as window:
                p = Player(window, captures, trace, report)
                p.initialize(90)
                check(p.state["graphics"]["output"] == [int(n) for n in args.size.split("x")], "Wrong output")
                for scene in args.scenes:
                    print(scene, flush=True)
                    if p.state["firstPerson"]:
                        p.tap("X", after=25)
                    if scene == "npcs":
                        p.align(90)
                    elif scene == "mirror":
                        p.align(-180)
                        p.walk(0, 5.5)
                        p.walk(2, 10.47)
                        p.tap("X", after=25)
                    p.step(35)
                    order = ["native", "combined", "repeat"] if args.compact or scene == "entry" else list(MODES)
                    if args.profile == "shipping":
                        order[1:-1] = reversed(order[1:-1])
                    report["results"][scene] = []
                    for mode in order:
                        result = benchmark(p, mode, args)
                        report["shots"][scene + "-" + mode] = report["shots"].pop(mode)
                        report["results"][scene].append(result)
                        record(summary, report)
        report["result"] = "passed"
    except Exception as exc:
        report.update(result="failed", error=str(exc))
        raise
    finally:
        record(summary, report)


if __name__ == "__main__":
    main()
