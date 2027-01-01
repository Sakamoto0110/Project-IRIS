"""Offline tests for the private-window diagonal route and its baseline metrics."""
import math
import unittest

from diagonals import analyse, perform, route
from routes import HZ


class Walker:
    """A kinematic fixture with selectable cardinal or aligned leg tracks."""

    def __init__(self, aligned):
        self.window = self
        self.aligned = aligned
        self.frames = []
        self.held = set()
        self.yaw = 0
        self.feet = [3, 4, 9.75]
        self.phase = 0
        self.tick = 0
        self.renewals = []

    @property
    def state(self):
        return self.frames[-1]

    def align(self, degrees):
        self.yaw = math.radians(degrees)

    def walk(self, axis, destination):
        self.feet[axis] = destination

    def scroll(self, amount):
        pass

    def event(self, name, **fields):
        pass

    def look(self, pitch):
        pass

    def until(self, predicate, label):
        while not predicate(self.state):
            self.step(1)

    def tap(self, name, after):
        assert name == "burst"
        self.renewals.append(self.tick)
        self.step(1)

    def key(self, key, down):
        assert (key in self.held) != down
        if down:
            self.held.add(key)
        else:
            self.held.remove(key)

    def step(self, ticks):
        for _ in range(ticks):
            self.tick += 1
            forward = ("W" in self.held) - ("S" in self.held)
            right = ("D" in self.held) - ("A" in self.held)
            fast = "shift" in self.held
            moving = forward or right
            speed = (4 if fast else 1.6) if moving else 0
            if moving:
                self.phase += math.tau / (HZ * (0.6 if fast else 0.8))
            angle = math.atan2(right, forward)
            travel = self.yaw + angle
            self.feet[0] += speed / HZ * math.sin(travel)
            self.feet[2] -= speed / HZ * math.cos(travel)
            row = dict(frame=self.tick, tick=self.tick, seconds=self.tick / HZ, phase=self.phase % math.tau,
                       bodyYaw=self.yaw, viewYaw=self.yaw, poseYaw=self.yaw, turnClip="", feet=self.feet.copy(),
                       gait=("Run" if fast else "Walk") if moving else "Idle", focused=True, active=True, seated=False,
                       screenshot=f"shot-{self.tick:06}.png" if self.tick % 5 == 0 else "")
            stride = math.atan2(right * (-1 if forward < 0 else 1), abs(forward)) if self.aligned else 0
            if self.aligned:
                row["strideYaw"] = stride
            for side, sign in (("left", -1), ("right", 1)):
                facing = self.yaw + stride
                excursion = sign * 0.32 * math.sin(self.phase)
                x = self.feet[0] + 0.07 * sign * math.cos(facing) + excursion * math.sin(facing)
                z = self.feet[2] + 0.07 * sign * math.sin(facing) - excursion * math.cos(facing)
                row[side + "Foot"] = [x, 4.13, z]
                row[side + "SlipMm"] = 0
                row[side + "Plant"] = sign * math.cos(self.phase) < 0
                row[side + "PlantId"] = int(self.phase / math.pi)
                if self.aligned:
                    row[side + "Knee"] = [x, 4.55, z]
            self.frames.append(row)


class DiagonalTests(unittest.TestCase):
    def test_all_directions_and_two_cadences_on_one_heading(self):
        player = Walker(True)
        frames, bounds = perform(player)
        result = analyse(frames, bounds)
        self.assertFalse(player.held)
        self.assertEqual(len(player.renewals), len(list(route())))
        self.assertFalse(result["failures"], result["failures"])
        self.assertEqual(len(result["segments"]), 12)
        expected = {"WD": 45, "WA": -45, "SD": -45, "SA": 45}
        cases = set()
        for sample in result["segments"][:8]:
            cases.add((sample["keys"], sample["expectedSpeedMps"]))
            self.assertGreater(sample["cycles"], 2)
            self.assertAlmostEqual(sample["speedMps"], sample["expectedSpeedMps"])
            self.assertAlmostEqual(sample["strideYawDegrees"], expected[sample["keys"]])
            self.assertAlmostEqual(sample["travelErrorDegrees"], 0)
            for key in ("ankles", "knees"):
                self.assertAlmostEqual(sample[key]["axisErrorDegrees"], 0)
                self.assertAlmostEqual(sample[key]["minSeparationMm"], 140)
                self.assertEqual(sample[key]["crossedFrames"], 0)
        self.assertEqual(cases, {(k, v) for k in expected for v in (1.6, 4.0)})
        self.assertEqual(len([s for s in result["segments"] if "strideRangeDegrees" in s]), 4)
        for row in frames:
            self.assertAlmostEqual(row["bodyYaw"], -math.pi / 4)
            self.assertTrue(12.5 < row["feet"][0] < 14 or 8.7 < row["feet"][2] < 9.6)

    def test_cardinal_baseline_reports_crossing_without_failing_delivery(self):
        frames, bounds = perform(Walker(False))
        result = analyse(frames, bounds)
        self.assertEqual(result["failures"], [])
        for sample in result["segments"][:8]:
            self.assertIsNone(sample["strideYawDegrees"])
            self.assertIsNone(sample["knees"])
            self.assertAlmostEqual(abs(sample["ankles"]["axisErrorDegrees"]), 45)
            self.assertLess(sample["ankles"]["minSeparationMm"], 0)
            self.assertGreater(sample["ankles"]["crossedFrames"], 0)
        # The synthetic ankles intentionally slide during support, too.
        self.assertTrue(result["contacts"]["exceedances"])

    def test_blockage_and_invalid_data_are_not_baselines(self):
        frames, bounds = perform(Walker(True))
        a, b = bounds[0]
        for row in frames[a:b + 1]:
            row["feet"] = frames[a]["feet"]
        self.assertIn("walk-WD speed", analyse(frames, bounds)["failures"])
        frames[1]["leftFoot"][0] = math.nan
        with self.assertRaises(RuntimeError):
            analyse(frames, bounds)


if __name__ == "__main__":
    unittest.main()
