"""Offline regression checks for the live walking profile."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
try:
    from crew_walk_profile import summarize
finally:
    sys.path.pop(0)


def profile(gaps):
    time = 0.
    samples = []
    for frame, gap in enumerate([0] + gaps):
        time += gap
        samples.append(dict(frame=frame, renderMs=time, feet=[frame, 4, 0], viewYaw=0,
                            viewPitch=0, gait="Walk", room="Bridge",
                            work=dict(actorMs=1., overlayMs=.1, actors=[])))
    return summarize(samples, ticks=round(time * .06))


class WalkProfileTests(unittest.TestCase):
    def test_half_second_and_tail(self):
        row = profile([10] * 50 + [20] * 25 + [76])
        self.assertEqual([part["fps"] for part in row["bins"]], [100., 50.])
        self.assertEqual(row["under60"], 1)
        self.assertEqual(row["worstMs"], 76.)
        self.assertEqual(row["peak"]["frame"], 76)
        self.assertEqual(row["frames"], 76)
        self.assertEqual(row["over16ms7"], 26)

    def test_stall_and_consecutive_windows(self):
        row = profile([10, 10, 710] + [25] * 20 + [10] * 50 + [40] * 13)
        self.assertEqual(row["bins"][0]["xyz"][0], 2)
        self.assertEqual(row["bins"][0]["peak"]["ms"], 710)
        self.assertEqual(row["peak"]["xyz"][0], 3)
        self.assertEqual(row["longestSlowBins"], 2)

    def test_exactly_sixty(self):
        row = profile([16, 17, 17] * 10)
        self.assertEqual(row["under60"], 0)
        self.assertEqual(row["longestSlowBins"], 0)

    def test_invalid_trace(self):
        with self.assertRaisesRegex(RuntimeError, "backwards"):
            profile([10, -20, 550])
        with self.assertRaisesRegex(RuntimeError, "half-second"):
            profile([10] * 49)
