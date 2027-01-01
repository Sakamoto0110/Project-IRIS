"""Capture the same fixed ticks for each menu setting, independently of timing."""
from graphics_benchmark import LONG, MODES
from routes import ENTRY_YAW, Route
from run import arguments, check, run


def plan(index, label):
    scale, smaa, samples = MODES[label]
    r = Route(30 + index, label, 0)
    r.tap("escape")
    r.tap("R")
    for _ in range(smaa):
        r.tap("right")
    r.tap("down")
    if samples is None:
        r.tap("end")
    elif samples == 4:
        # This pinned device reports 2x, 4x, 8x, 16x and 32x.
        r.tap("right")
        r.tap("right")
    r.tap("down")
    for _ in range(abs(scale - 100)):
        r.tap("right" if scale > 100 else "left")
    r.step(80 - r.tick)
    r.tap("enter")
    r.shot("settings", 3)
    r.tap("escape")
    r.queue("cursor", x=641, y=360)
    r.x = 641
    r.step(100 - r.tick)
    r.shot("entry")
    r.turn(90 - ENTRY_YAW)
    r.step(204 - r.tick)
    r.shot("npcs")
    r.tap("X", after=28)
    r.shot("companion")
    r.tap("X", after=28)
    r.turn(90)
    r.tap("A", 94)
    r.tap("W", 27)
    r.shot("approach", 26)
    r.tap("X", after=28)
    r.tap("L")
    r.shot("mirror", 32)
    return r, ["Compare the same native simulation ticks, ignoring all MCP round-trip times"]


def main():
    args, _ = arguments()
    check(not args.plan, "Use run.py for ordinary dry-run routes")
    before = (args.project / LONG).is_file()
    names = ("native", "combined") if before else MODES.keys()
    run(args, [plan(i, key) for i, key in enumerate(MODES) if key in names])


if __name__ == "__main__":
    main()
