"""Offline turn-route and world-coordinate metrology tests."""
import math
import unittest

from routes import HZ, KEY, SENSITIVITY, plans
from shipping import Player, wrap
from turns import analyse, contacts, gain, lift, mcp_plan, metrics, perform, route, verify_row


def frame(tick, x=0, y=0, identity=1, planted=True, slip=0):
    return dict(tick=tick, frame=tick + 1, seconds=tick / HZ, gait="Idle", turnClip="", advancedTurn=True,
                viewYaw=0, viewPitch=0, bodyYaw=0, poseYaw=0, spineYaw=0, headYaw=0, feet=[0, 4, 0], following=False,
                firstPersonWeight=0, freeLook=False, waveTime=0, screenshot="",
                leftFoot=[x, y, 0], leftPlantId=identity, leftPlant=planted, leftSlipMm=slip,
                rightFoot=[0, 0, 0], rightPlantId=1, rightPlant=True, rightSlipMm=0)


class VirtualPlayer:
    """Minimal feedback model for checking the event schedule, without a window."""

    def __init__(self):
        self.window = self
        self.state = frame(0)
        self.frames = [self.state]
        self.held = set()
        self.bursts = []
        self.eye = False
        self.held_ticks = 0
        self.yaw = self.pitch = 0

    def align(self, yaw):
        pass

    def walk(self, axis, value):
        pass

    def scroll(self, amount):
        pass

    def event(self, name, **kwargs):
        pass

    def look(self, yaw=0, pitch=0):
        self.yaw = wrap(self.state["viewYaw"] + math.radians(yaw))
        self.pitch = math.radians(pitch) + self.state["viewPitch"]
        self.step(2)

    def pointer(self, dx, dy):
        self.yaw = wrap(self.yaw + dx * SENSITIVITY)
        self.pitch -= dy * SENSITIVITY

    def tap(self, key, after=0):
        if key == "burst":
            self.bursts.append(self.state["tick"])
        elif key == "Z":
            self.yaw = self.state["bodyYaw"]
        else:
            raise ValueError(key)
        self.step(1 + after)

    def key(self, key, down):
        if down:
            assert key not in self.held
            self.held.add(key)
            if key == "X":
                self.eye = not self.eye
        else:
            self.held.remove(key)
            if key == "alt":
                self.yaw = self.state["bodyYaw"]

    def until(self, predicate, label, *args):
        while not predicate(self.state):
            self.step(1)

    def step(self, count):
        for _ in range(count):
            old = self.state
            tick = old["tick"] + 1
            new = frame(tick)
            new.update(bodyYaw=old["bodyYaw"], feet=list(old["feet"]), freeLook="alt" in self.held,
                       viewYaw=self.yaw, viewPitch=self.pitch)
            gap = math.degrees(wrap(self.yaw - old["bodyYaw"]))
            self.held_ticks = self.held_ticks + 1 if not new["freeLook"] and abs(gap) >= 40 else 0
            threshold = 12 if "W" in self.held else 40 if self.held_ticks >= 4 else 60
            new["spineYaw"] = math.radians(math.copysign(max(0, abs(gap) - 25), gap))
            new["headYaw"] = math.radians(gap) - new["spineYaw"]
            if not new["freeLook"] and (abs(gap) >= threshold or old["following"]):
                turn = math.copysign(min(3.75, abs(gap) - 6), gap)
                new["bodyYaw"] = wrap(old["bodyYaw"] + math.radians(turn))
                new["following"] = abs(gap) - abs(turn) > 6.00001
                if not old["following"] or (gap > 0) != old["turnClip"].startswith("TurnRight"):
                    size = min((20, 45, 90, 180), key=lambda n: abs(n - (abs(gap) - 6)))
                    self.clip = ("TurnRight" if gap > 0 else "TurnLeft") + str(size)
                new["turnClip"] = self.clip
                new["leftPlant"] = False
                new["leftFoot"][1] += 0.025
            new["poseYaw"] = new["bodyYaw"]
            if "W" in self.held:
                new["gait"] = "Run" if "shift" in self.held else "Walk"
                new["turnClip"] = ""
                new["feet"][0] += 0.025
            if "L" in self.held or 0 < old["waveTime"] < 2:
                new["waveTime"] = old["waveTime"] + 1 / HZ
            new["firstPersonWeight"] = round(min(1, max(0, old["firstPersonWeight"] + (0.05 if self.eye else -0.05))), 2)
            if self.bursts and tick - self.bursts[-1] < 360 and tick % 5 == 0:
                new["screenshot"] = f"shot-{tick:06}.png"
            self.state = new
            self.frames.append(new)


class TurnTests(unittest.TestCase):
    def test_alignment_can_reach_a_half_turn_and_a_small_correction(self):
        for target in (180, -180, 30, -7, 1, 36.94):
            player = VirtualPlayer()
            Player.align(player, target)
            self.assertAlmostEqual(wrap(player.state["bodyYaw"] - math.radians(target)), 0)

    def test_regular_gaze_route_retains_both_small_looks_before_step(self):
        plan, _ = next(plans(["02"], 0))
        samples = {}
        for tool, args in plan.commands:
            if tool == "world.cursor":
                angle = math.degrees((args["x"] - 640) * SENSITIVITY)
            elif tool == "world.capture":
                samples[args["name"]] = angle
            elif tool == "world.key" and args["key"] == KEY["Z"]:
                break
        self.assertAlmostEqual(samples["02-gaze-glance-settled"], 5)
        self.assertAlmostEqual(samples["02-gaze-right-settled"], 30)
        self.assertAlmostEqual(samples["02-gaze-left-settled"], -30)
        self.assertIn(("world.capture", {"name": "02-gaze-step-settled"}), plan.commands)

    def test_mcp_replay_captures_the_brief_look_before_undo(self):
        plan = mcp_plan()
        tick, shots, shift, cursors = 0, [], [], {}
        for tool, args in plan.commands:
            if tool == "world.capture":
                self.assertEqual(args["name"], f"09-turns-frame-{tick - 479:04}")
                shots.append(tick)
            if tool == "world.cursor":
                cursors[tick - 479] = args["x"]
            if tool == "world.step":
                self.assertIn(args["count"], range(1, HZ + 1))
                tick += args["count"]
            if tool == "world.key" and args["key"] == KEY["shift"]:
                shift.append(args["down"])
        self.assertEqual(shift, [True, False])
        self.assertFalse(plan.held)
        schedule = [364 if t == 365 else t for t in range(0, tick - shots[0], 5)]
        self.assertEqual(shots, [shots[0] + t for t in schedule])
        self.assertAlmostEqual(math.degrees((cursors[336] - cursors[320]) * SENSITIVITY), 38)
        self.assertFalse(any(336 < tick < 360 for tick in cursors))
        self.assertAlmostEqual(math.degrees((cursors[360] - cursors[364]) * SENSITIVITY), 20)
        self.assertAlmostEqual(math.degrees((cursors[421] - cursors[364]) * SENSITIVITY), 30)
        self.assertEqual(tick - shots[0], sum(s.ticks for s in route()))
        self.assertEqual((shots[0], len(shots), tick), (479, 396, 2455))

    def test_p95_and_wraparound(self):
        self.assertEqual(metrics(range(1, 101)), {"count": 100, "peak": 100, "p95": 95})
        self.assertIsNone(metrics([])["peak"])
        rows = [{"bodyYaw": math.radians(a)} for a in (170, -160, -120, -80, -12)]
        self.assertAlmostEqual(gain(rows, "bodyYaw"), 178)
        self.assertAlmostEqual(gain(rows[::-1], "bodyYaw"), -178)

    def test_replant_between_frames_never_measures_as_a_slide(self):
        rows = [frame(1), frame(3, 0.0004), frame(6, 2, identity=2), frame(11, 2.0002, identity=2),
                frame(14, 4, planted=False), frame(17, 6, identity=2)]
        result = contacts(rows)
        self.assertAlmostEqual(result["driftMm"]["peak"], 0.4)
        self.assertEqual(len(result["plants"]), 4)
        self.assertEqual(result["driftMm"]["count"], 7)
        self.assertFalse(result["exceedances"])

    def test_accumulating_error_and_native_slip_are_separate(self):
        rows = [frame(1), frame(2, 0.0007), frame(3, 0.0013), frame(4, 1.0, identity=2, slip=1.4)]
        rows[2]["gait"] = "Walk"
        result = contacts(rows)
        self.assertAlmostEqual(result["driftMm"]["peak"], 1.3)
        self.assertAlmostEqual(result["adjacentMm"]["peak"], 0.7)
        self.assertAlmostEqual(result["reportedMm"]["peak"], 1.4)
        self.assertEqual([(f["tick"], f["gait"]) for f in result["exceedances"]], [(3, "Walk"), (4, "Idle")])

    def test_lift_from_latest_support_rejects_height_changes_while_planted(self):
        rows = [frame(0, y=5), frame(2, y=5.018), frame(3, y=5.021, planted=False)]
        self.assertAlmostEqual(lift(rows, "left")["mm"], 3)
        self.assertEqual(lift(rows, "right")["mm"], 0)

    def test_telemetry_must_be_finite_and_have_exact_integer_ids(self):
        verify_row(frame(1, identity=2**64 - 1))
        for invalid in (frame(1, identity=True), frame(1, identity=2**64), frame(1, x=math.nan)):
            with self.assertRaises(RuntimeError):
                verify_row(invalid)

    def test_full_timeline_and_negative_checks(self):
        player = VirtualPlayer()
        dispatch = {}
        rows, boundaries = perform(player, dispatch)
        result = analyse(rows, boundaries, dispatch)
        self.assertEqual(result["failures"], [])
        self.assertAlmostEqual(result["duration"], 1976 / 60)
        self.assertEqual([t - player.bursts[0] for t in player.bursts], list(range(0, 1976, 330)))
        self.assertFalse(player.held)
        segments = {s["name"]: s for s in result["segments"]}
        self.assertEqual(segments["right-45"]["latency"]["motorOnsetTicks"], 4)
        self.assertEqual(segments["left-178"]["latency"]["motorOnsetTicks"], 1)
        self.assertEqual(segments["brief-look"]["latency"]["commandHoldTicks"], 4)
        self.assertEqual(segments["brief-look"]["latency"]["observedHoldTicks"], 4)
        for name in ("twelve-half", "right-20", "left-20", "right-25", "left-25", "slow"):
            self.assertEqual(segments[name]["targetDegrees"], 0)
        starts = {s.name: rows[b]["tick"] - rows[0]["tick"] for s, b in zip(route(), boundaries)}
        for f in rows:
            f["leftFoot"][1] = 0
        rows[2]["rightFoot"][0] = 0.0011
        rows[3]["advancedTurn"] = False
        rows[starts["eleven"]]["poseYaw"] -= math.radians(5)
        rows[starts["left-20"] + 4]["turnClip"] = "TurnLeft20"
        rows[starts["right-25"] + 4]["leftPlantId"] += 1
        for f in rows[starts["slow"]:starts["right-45"]]:
            f["spineYaw"] = 0
        for name, ticks in (("right-45", 6), ("left-90", 3)):
            base = starts[name]
            for f in rows[base + 1:base + ticks + 1]:
                f["bodyYaw"] = rows[base]["bodyYaw"]
        failed = analyse(rows, boundaries)["failures"]
        self.assertIn("within1mm", failed)
        self.assertIn("advancedTurn", failed)
        self.assertIn("glance poseReachedTarget", failed)
        self.assertIn("left-20 feetStayedForward", failed)
        self.assertIn("right-25 samePlants", failed)
        self.assertIn("slow torsoPrepared", failed)
        self.assertIn("right-45 motorOnsetTicksWithinLimit", failed)
        self.assertIn("left-90 motorOnsetTicksWithinLimit", failed)
        self.assertIn("right-45 footRoseAbove10mm", failed)
        self.assertIn("left-178 footRoseAbove10mm", failed)


if __name__ == "__main__":
    unittest.main()
