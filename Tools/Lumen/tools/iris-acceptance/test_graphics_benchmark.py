"""Offline tests of the menu driver and fixed-step graphics captures."""
import unittest
from unittest.mock import Mock

from graphics_benchmark import MODES, settings
from graphics_stills import plan
from routes import KEY


class GraphicsBenchmarkTests(unittest.TestCase):
    def player(self, **applied):
        """Return scripted native telemetry only after the Enter event."""
        player = Mock(held=set())
        graphics = dict(menu=False, output=[1282, 722], sampleCounts=[1, 4, 8],
                        scale=100, smaa=0, samples=1, internal=[1282, 722], rejected=False)
        player.state = {"graphics": graphics}

        def tap(name, after):
            if name == "escape":
                graphics["menu"] = not graphics["menu"]
            else:
                self.assertEqual(name, "enter")
                self.assertTrue(graphics["menu"])
                graphics.update(applied)

        player.tap.side_effect = tap
        player.until.side_effect = lambda predicate, label: self.assertTrue(predicate(player.state), label)
        return player

    def apply(self, mode, keys, **applied):
        player = self.player(**applied)
        observed = settings(player, MODES[mode])
        self.assertFalse(observed["menu"])
        self.assertEqual([event.args[0] for event in player.tap.call_args_list], ["escape", "enter", "escape"])
        self.assertEqual([event.args for event in player.key.call_args_list],
                         [(name, down) for name in keys for down in (True, False)])
        return observed

    def test_combined_uses_device_sample_index_and_rounds_target_up_at_half_pixels(self):
        keys = ["R"] + ["right"] * 4 + ["down", "right", "down"] + ["right"] * 25
        self.apply("combined", keys, scale=125, smaa=4, samples=4, internal=[1603, 903])

    def test_downscale_and_reset(self):
        self.apply("scale-75", ["R", "down", "down"] + ["left"] * 25, scale=75, internal=[962, 542])
        for mode in ("native", "repeat"):
            self.apply(mode, ["R", "down", "down"])

    def test_maximum_uses_last_available_sample_count(self):
        quality = self.apply("msaa-max", ["R", "down", "right", "right", "down"], samples=8)
        self.assertEqual(quality["samples"], 8)

    def test_unsupported_count_stops_before_opening_the_menu(self):
        player = self.player()
        player.state["graphics"]["sampleCounts"] = [1, 2]
        with self.assertRaisesRegex(RuntimeError, "Requested 4 samples"):
            settings(player, MODES["msaa-4"])
        player.tap.assert_not_called()

    def test_rejection_or_silent_fallback_cannot_enter_a_measurement(self):
        for mismatch in (dict(rejected=True), dict(smaa=1), dict(samples=4),
                         dict(scale=99), dict(internal=[1281, 722])):
            with self.subTest(mismatch=mismatch), self.assertRaisesRegex(RuntimeError, "Settings did not apply"):
                settings(self.player(**mismatch), MODES["native"])

    def test_stills_align_all_modes_and_replay_identical_scene_inputs(self):
        expected = [("settings", 85), ("entry", 100), ("npcs", 204), ("companion", 233),
                    ("approach", 442), ("mirror", 505)]
        baseline = None
        for index, label in enumerate(MODES):
            with self.subTest(mode=label):
                route, _ = plan(index, label)
                tick, shots, controls, menu = 0, [], [], []
                for tool, args in route.commands:
                    if tool == "world.step":
                        tick += args["count"]
                    elif tool == "world.capture":
                        shots.append((args["name"].removeprefix(route.prefix + "-"), tick))
                    elif shots:
                        controls.append((tick, tool, args))
                    elif tool == "world.key" and args["down"]:
                        menu.append(args["key"])
                self.assertEqual(shots, expected)
                self.assertFalse(route.held)
                self.assertEqual(KEY["end"] in menu, label == "msaa-max")
                if baseline is None:
                    baseline = controls
                self.assertEqual(controls, baseline)


if __name__ == "__main__":
    unittest.main()
