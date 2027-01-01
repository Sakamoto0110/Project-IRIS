"""Deterministic 60 Hz player inputs for the exported Titan bridge."""
import math

HZ = 60
ENTRY_YAW = -math.degrees(2 * math.atan2(0.316798, 0.948493))
SENSITIVITY = 0.0025
KEY = {key: ord(key) for key in "WASDELZXR"}
KEY.update(enter=257, right=262, left=263, down=264, up=265)
KEY.update(escape=256, cup=258, insert=260, home=268, end=269, less=267, more=266,
           observer=299, spectator=301, shift=340, alt=342)


class Route:
    """Record MCP world commands, never change any model or camera directly."""

    def __init__(self, number, name, fps):
        self.prefix = f"{number:02}-{name}"
        self.fps = fps
        self.commands = []
        self.tick = 0
        self.held = set()
        self.x, self.y = 640.0, 360.0
        self.queue("cursor", x=self.x, y=self.y)
        self.step(2)  # Consume the stale first cursor delta after capture.

    def queue(self, tool, **parameters):
        self.commands.append(("world." + tool, parameters))

    def step(self, ticks):
        while ticks > 0:
            count = min(ticks, HZ)
            self.queue("step", count=count)
            self.tick += count
            ticks -= count

    def shot(self, label, after=0):
        self.step(after)
        self.queue("capture", name=f"{self.prefix}-{label}")

    def key(self, name, down):
        if down == (name in self.held):
            raise ValueError(f"Duplicate key edge for {name} at {self.tick}")
        self.queue("key", key=KEY[name], down=down)
        if down:
            self.held.add(name)
        else:
            self.held.remove(name)

    def tap(self, name, hold=1, after=1):
        self.key(name, True)
        self.step(hold)
        self.key(name, False)
        self.step(after)

    def click(self, button=2):
        for edge in (True, False):
            self.queue("mouse_button", button=button, down=edge)
            self.step(1)

    def wheel(self, notches):
        self.queue("scroll", dx=0, dy=notches)
        self.step(1)

    def look(self, yaw=0, pitch=0, ticks=1):
        self.x += math.radians(yaw) / SENSITIVITY
        self.y -= math.radians(pitch) / SENSITIVITY
        self.queue("cursor", x=self.x, y=self.y)
        self.step(ticks)

    def turn(self, degrees):
        # From a centered pose. Body follow stops six degrees short of gaze.
        self.look(degrees + math.copysign(6, degrees), ticks=math.ceil(abs(degrees) / 225 * HZ) + 5)
        self.tap("Z")

    def sprint(self, key, ticks):
        self.key("shift", True)
        self.tap(key, ticks)
        self.key("shift", False)
        self.step(1)


def entry(r):
    r.shot("spawn")
    r.key("W", True)
    r.shot("walk", 16)
    r.key("W", False)
    for key, label in (("A", "left"), ("D", "right"), ("S", "reverse")):
        r.key(key, True)
        r.shot(label, 16)
        r.key(key, False)
    # Use the long east aisle for the two identical gait passes.
    r.turn(90 - ENTRY_YAW)
    r.key("W", True)
    r.key("shift", True)
    r.shot("run", 16)
    r.key("W", False)
    r.key("shift", False)
    r.tap("X", after=24)
    for label in ("default", "zero"):
        if label == "zero":
            for _ in range(4):
                r.tap("less")
        r.key("W", True)
        r.shot(label + "-walk-a", 9)
        r.shot(label + "-walk-b", 13)
        r.key("shift", True)
        r.shot(label + "-run-a", 12)
        r.shot(label + "-run-b", 9)
        r.key("W", False)
        r.key("shift", False)
        r.shot(label + "-stop", 36)
    r.tap("X", after=24)
    r.shot("third")


def gaze(r):
    r.shot("start")
    r.look(5)
    r.shot("glance")
    r.shot("glance-settled", 15)
    r.look(25)
    r.shot("right")
    r.shot("right-settled", 15)
    r.look(-60)
    r.shot("left")
    r.shot("left-settled", 22)
    # Keep the two 30-degree preparation samples. Cross the stationary
    # threshold separately so a step cannot mask an early follow regression.
    r.tap("Z")
    r.look(45)
    r.shot("step")
    r.shot("step-settled", 54)
    r.tap("Z")
    for view in ("third", "first"):
        for free in (False, True):
            label = view + ("-alt" if free else "-normal")
            if free:
                r.key("alt", True)
            for side, sign in (("up", 1), ("down", -1)):
                r.look(pitch=sign * 200)
                r.shot(f"{label}-{side}-limit")
                r.look(pitch=-sign * 8)
                r.shot(f"{label}-{side}-reverse")
            r.tap("Z")
            if free:
                r.key("alt", False)
                r.step(1)
        r.tap("X", after=24)
    r.shot("restored")


def free_look(r):
    r.turn(90 - ENTRY_YAW)
    r.key("W", True)
    r.step(25)
    r.key("alt", True)
    r.look(60, ticks=6)
    r.click()
    r.shot("left-shoulder", 18)
    r.click()
    r.shot("right-shoulder", 18)
    previous = 60
    for angle in (125, 175, 185, 240, 300, 360, 420):
        r.look(angle - previous, ticks=5)
        previous = angle
        r.shot(f"orbit-{angle}")
    r.key("alt", False)
    r.shot("return", 4)
    r.shot("forward", 42)
    r.key("W", False)
    # With the player facing east, their right shoulder is toward the aft wall.
    r.tap("D", 75)
    r.key("alt", True)
    r.look(5)
    r.click()
    r.shot("wall-left", 24)
    r.click()
    r.shot("wall-right", 24)
    r.tap("A", 65)
    r.shot("shoulder-clear", 36)
    r.key("alt", False)
    r.step(48)


def center(r):
    r.turn(90 - ENTRY_YAW)
    r.key("W", True)
    r.key("shift", True)
    r.key("alt", True)
    r.look(90, 35, ticks=16)
    r.shot("running-free")
    r.tap("Z", after=0)
    r.shot("center-on-press")
    r.look(-70, 20, ticks=8)
    r.shot("still-free")
    for key in ("W", "shift", "alt"):
        r.key(key, False)
    r.shot("inertia", 4)
    r.tap("Z", after=0)
    r.shot("return-canceled")
    r.shot("next-tick", 1)
    r.shot("settled", 30)


def switch(r):
    r.turn(90 - ENTRY_YAW)
    r.key("W", True)
    r.tap("X", after=24)
    r.key("alt", True)
    r.look(165, -45)
    r.shot("first-free", 6)
    r.tap("Z")
    r.look(pitch=-72)
    r.shot("first-body")
    r.tap("X", after=24)
    r.tap("Z")
    r.look(179, ticks=8)
    r.shot("facing-player")
    r.tap("X", after=9)
    r.shot("halfway")
    r.tap("X", after=0)
    r.shot("reversing")
    r.shot("back-third", 24)
    r.key("W", False)
    r.key("alt", False)
    r.shot("returned", 48)


def contact(r):
    r.turn(-ENTRY_YAW)
    r.tap("S", 76)
    r.shot("back-to-wall")
    r.wheel(40)
    r.shot("near", 28)
    r.wheel(-40)
    r.shot("far-blocked", 28)
    r.wheel(9)
    r.shot("preferred-blocked", 18)
    r.key("W", True)
    for i in range(4):
        r.shot(f"recovery-{i}", 16)
    r.key("W", False)
    r.shot("clear", 40)
    # Follow the upper ring tested in CdcWalkTests.cpp. The east stair foot
    # is at (10, 4, -7.1) and the landing is at (10, 8, -0.1).
    r.sprint("D", 165)
    r.sprint("W", 120)
    r.tap("A", 50)
    r.key("alt", True)
    for index, degrees in enumerate((70, 45, -60, -55)):
        r.look(degrees, ticks=5)
        r.shot(f"rail-{index}")
    r.key("alt", False)
    r.tap("Z")
    r.tap("D", 50)
    r.sprint("W", 136)
    r.tap("A", 150)
    r.turn(90)
    r.turn(90)
    r.shot("stair-foot")
    r.key("W", True)
    for i in range(4):
        r.shot(f"stair-{i}", 66)
    r.key("W", False)
    r.tap("A", 150)
    r.shot("upper-ring", 42)


def reflection(r):
    # Mirror centre (5.5, 5.18, 11.91), facing -Z. Facing +Z makes A east.
    r.turn(-180 - ENTRY_YAW)
    r.tap("A", 94)
    r.shot("approach")
    r.tap("W", 27)
    r.shot("third", 26)
    # Two 2.4 s waves. Capture all input edges at their own tick even when
    # rendering a lower-rate sequence. Sequence images are uniformly spaced.
    events = {
        0: [("L", True), ("D", True)], 1: [("L", False)],
        13: [("D", False)], 22: [("A", True)],
        46: [("X", True)], 47: [("X", False)], 48: [("A", False)],
        62: [("D", True)], 75: [("D", False)],
        150: [("L", True), ("A", True)], 151: [("L", False)],
        163: [("A", False)], 172: [("D", True)],
        196: [("X", True)], 197: [("X", False)], 198: [("D", False)],
        212: [("A", True)], 225: [("A", False)],
    }
    r.mirror_events = events
    labels = {20: "third-wave", 55: "to-first", 80: "first-wave", 142: "first-rest",
              170: "first-repeat", 205: "to-third", 228: "third-repeat", 300: "third-rest"}
    interval = HZ // r.fps if r.fps else None
    timeline = range(0, 301, interval) if interval else labels
    previous = 0
    for tick in sorted(set(timeline) | set(events)):
        r.step(tick - previous)
        previous = tick
        if tick in timeline:
            r.shot(f"seq-{tick // interval:04}" if interval else labels[tick])
        for name, down in events.get(tick, ()):
            r.key(name, down)
    r.tap("X", after=24)
    r.look(pitch=-70)
    r.shot("torso")
    r.look(pitch=-20)  # Reach the downward camera limit.
    r.shot("legs")
    r.tap("Z")
    r.look(5, -4)
    r.shot("face", 14)
    r.tap("X", after=24)


def ownership(r):
    r.turn(-ENTRY_YAW)
    r.tap("A", 112)
    r.tap("W", 31)
    r.click()
    r.wheel(4)
    r.tap("less")
    r.shot("preferences", 30)
    r.tap("X", after=24)
    r.shot("first")
    r.tap("X", after=24)
    r.shot("round-trip")
    r.tap("E", after=92)
    r.shot("seated")
    r.queue("mouse_button", button=1, down=True)
    r.step(5)
    r.look(48, -32, ticks=5)
    r.queue("mouse_button", button=1, down=False)
    r.shot("cup-tray", 3)
    r.key("cup", True)
    r.shot("seated-reach", 50)
    for key in ("L", "Z", "X", "insert", "home", "end"):
        r.tap(key)
    r.shot("seated-controls")
    # The hand must acquire the cup before standing. Keep Tab held through
    # StandUp so it remains attached during the body transition.
    r.tap("E", after=30)
    r.shot("standing-reach")
    r.shot("standing", 60)
    r.tap("D", 12)
    r.shot("cup-carry", 12)
    r.key("cup", False)
    r.shot("cup-release", 32)
    for mode in ("spectator", "observer"):
        r.tap(mode)
        r.tap("X")
        r.tap("L")
        r.shot(mode)
        r.tap(mode, after=24)
        r.shot(mode + "-return")
    # This tests explicit pointer release. Physical focus is a separate check.
    r.key("alt", True)
    r.tap("escape")
    r.tap("X")
    r.tap("W", 20)
    r.shot("pointer-released")
    r.key("alt", False)
    r.tap("escape")
    r.look(80)
    r.shot("stale-discarded")
    r.look(5)
    r.shot("fresh-glance")


def violeta(r):
    """Play the default character directly. Keep the close-ups and gait in one take."""
    def hold(label, ticks):
        # A 12 fps sequence on the 60 Hz clock. End each hold with a named
        # still so reviewers can find the portraits and each input change.
        for elapsed in range(5, ticks, 5):
            r.shot(f"{label}-{elapsed:03}", 5)
        r.shot(label, (ticks - 1) % 5 + 1)

    # The east ring avoids the NPC route across the starting aisle.
    r.turn(-ENTRY_YAW)
    r.tap("D", 376)
    r.tap("W", 60)
    r.shot("third", 45)
    r.key("alt", True)
    for view in ("side", "front"):
        for index in range(6):
            r.look(15, ticks=0)
            hold(f"{view}-orbit-{index}", 5)
        hold(view, 10)
    r.wheel(6)
    hold("face", 30)
    r.tap("L")
    hold("wave", 40)
    r.look(-35, ticks=0)
    hold("three-quarter", 15)
    r.wheel(-8)
    hold("full-body", 30)
    r.key("alt", False)
    r.tap("Z")
    r.look(-51, -18, ticks=0)  # Follow retains six degrees. W+D now travels down the aisle.
    hold("turn-left-45", 65)
    r.tap("Z")
    r.look(pitch=-18, ticks=0)
    hold("walk-start", 10)
    r.key("W", True)
    r.key("D", True)
    hold("walk-diagonal", 105)
    r.key("shift", True)
    hold("run-diagonal", 80)
    for key in ("shift", "W", "D"):
        r.key(key, False)
    hold("stop", 25)
    r.look(96, ticks=0)
    hold("turn-right-90", 75)


def graphics(r):
    """Exercise the same menus through MCP and the exported window's key events."""
    r.shot("native")
    r.tap("escape")
    r.tap("X")
    r.tap("W", 8)
    r.shot("menu")
    r.tap("R")  # Stage Off before walking up from Low, even on an Ultra launch.
    for preset in ("low", "medium", "high", "ultra"):
        r.tap("right")
        r.tap("enter")
        r.shot("smaa-" + preset, 2)
    r.tap("R")
    r.tap("down")
    r.tap("end")
    r.tap("enter")
    r.shot("msaa-max", 2)
    r.tap("home")
    r.tap("right")
    r.tap("up")
    r.tap("end")
    r.tap("down")
    r.tap("down")
    r.tap("home")
    r.tap("enter")
    r.shot("one-pixel", 2)
    r.tap("end")
    r.shot("max-preview")  # Dimension limits can exceed total VRAM.
    r.tap("R")
    for _ in range(25):
        r.tap("left")
    r.tap("up")
    r.tap("right")
    r.tap("up")
    r.tap("end")
    r.tap("enter")
    r.shot("combined", 2)
    r.tap("escape")
    r.shot("resumed", 4)
    r.tap("W", 12)
    r.shot("moved")
    r.tap("escape")
    r.tap("R")
    r.tap("down")
    r.tap("down")
    for _ in range(25):
        r.tap("right")
    r.tap("enter")
    r.shot("supersampled", 2)
    r.tap("R")
    r.tap("enter")
    r.tap("escape")
    r.shot("reset", 3)


CASES = {
    "entry": (entry, ["CAM-09"]),
    "gaze": (gaze, ["CAM-06"]),
    "free-look": (free_look, ["CAM-03"]),
    "center": (center, ["CAM-04"]),
    "switch": (switch, ["CAM-07"]),
    "contact": (contact, ["CAM-01", "CAM-02", "CAM-05"]),
    "reflection": (reflection, ["CAM-08"]),
    "ownership": (ownership, ["CAM-10"]),
}


def plans(names, fps, *, include_violeta=False):
    options = dict(CASES)
    if include_violeta:
        options["violeta"] = (violeta, ["Inspect the default player, face, wave, turns, W+D walk and run"])
    by_number = {f"{i:02}": name for i, name in enumerate(options, 1)}
    options["graphics"] = (graphics, ["Verify native HUD, SMAA presets, MSAA limits, scaling and input ownership"])
    by_number["10"] = "graphics"
    numbers = {name: int(i) for i, name in by_number.items()}
    selected = []
    for requested in names or CASES:
        name = by_number.get(requested, requested)
        if name not in options or name in selected:
            raise ValueError(f"Unknown or duplicate case {requested}")
        selected.append(name)
        route, checks = options[name]
        plan = Route(numbers[name], name, fps)
        route(plan)
        if plan.held:
            raise ValueError(f"Unreleased keys in {name}")
        yield plan, checks
