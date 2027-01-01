"""Run with Blender's Python: python -m unittest discover -s tools/iris -v"""
import json
import sys
import unittest
from pathlib import Path

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
import motion  # noqa: E402
from build import EYE_MATERIALS, EYES, OUTPUT, SOURCE, SOURCE_SHA256  # noqa: E402
from glb import Glb, axis_angle, quaternion, slerp  # noqa: E402

CLIP = "Iris | 3D controls"
LOOPS = ["Idle", "Walk", "Run", "WalkBack", "StrafeLeft", "StrafeRight", "SitIdle"]
LOOPS += ["RunBack", "RunStrafeLeft", "RunStrafeRight"]
GAITS = LOOPS[1:6] + LOOPS[7:]
TURNS = [f"Turn{side}{angle}" for side in ("Left", "Right") for angle in (20, 45, 90, 180)]


class Iris(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.old, cls.new = Glb(SOURCE), Glb(OUTPUT / "Iris-gameplay.glb")
        cls.info = json.loads((OUTPUT / "Iris-gameplay.json").read_text(encoding="utf-8"))
        cls.node = {n: j for n, j in zip(cls.new.joint_names, cls.new.joints)}

    def meshes(self, glb):
        for m, mesh in enumerate(glb.json["meshes"]):
            for p, primitive in enumerate(mesh["primitives"]):
                yield m, p, glb.json["materials"][primitive["material"]]["name"]

    # Asset ----------------------------------------------------------------

    def test_original_rig_and_data_are_preserved(self):
        import hashlib
        self.assertEqual(hashlib.sha256(SOURCE.read_bytes()).hexdigest(), SOURCE_SHA256)
        old, new = self.old.json, self.new.json
        self.assertEqual(new["skins"][0]["joints"][:62], old["skins"][0]["joints"])
        self.assertEqual(self.new.joint_names[62:], ["eye.L", "eye.R"])
        self.assertTrue(np.array_equal(self.new.inverse_bind()[:62], self.old.inverse_bind()))
        self.assertEqual(new["materials"], old["materials"])
        self.assertEqual(new["animations"][0], old["animations"][0])
        self.assertEqual(new["accessors"][:len(old["accessors"])], old["accessors"])
        self.assertEqual(self.new.bin[:len(self.old.bin)], self.old.bin)
        for i, node in enumerate(old["nodes"]):
            changed = {k: v for k, v in new["nodes"][i].items() if k != "children"}
            self.assertEqual(changed, {k: v for k, v in node.items() if k != "children"})
        for a, b in zip(old["meshes"], new["meshes"]):
            self.assertEqual((a["name"], a.get("extras")), (b["name"], b.get("extras")))
            for p, q in zip(a["primitives"], b["primitives"]):
                self.assertEqual(p.get("targets"), q.get("targets"))
                self.assertEqual(p["indices"], q["indices"])

    def test_original_clip_deforms_the_same(self):
        for time in (1 / 24, 146 / 24, 146.5 / 24, 292 / 24):
            a, wa = self.old.sample(CLIP, time)
            b, wb = self.new.sample(CLIP, time)
            sa, sb = self.old.skin_matrices(a), self.new.skin_matrices(b)
            for m, p, _ in self.meshes(self.old):
                error = np.abs(self.old.deform(m, p, sa, wa.get(m)) - self.new.deform(m, p, sb, wb.get(m))).max()
                self.assertLess(error, 2e-6)

    def test_blender_reference(self):
        ref = json.loads((OUTPUT / "reference/Iris-depth.reference.json").read_text(encoding="utf-8"))
        self.assertEqual(ref["source"]["sha256"], SOURCE_SHA256)
        worst = {}
        for frame in ref["frames"]:
            if frame["seconds"] is None:
                pose, weights = self.old.rest(), {}
            else:
                pose, weights = self.old.sample(CLIP, frame["seconds"])
                got = np.concatenate([weights[i] for i in sorted(weights)])
                self.assertEqual(len(frame["expressions"]), 21)
                self.assertLess(np.abs(got - list(frame["expressions"].values())).max(), 1e-5)
            world, skin = self.old.world(pose), self.old.skin_matrices(pose)
            mine = np.array([world[j] for j in self.old.joints])
            theirs = np.array(frame["jointMatrices"]).reshape(-1, 4, 4).transpose(0, 2, 1)
            cache, error = {}, 0
            for s, position in zip(ref["samples"], frame["positions"]):
                key = s["mesh"], s["primitive"]
                if key not in cache:
                    cache[key] = self.old.deform(*key, skin, weights.get(s["mesh"]))
                error = max(error, np.linalg.norm(cache[key][s["vertex"]] - position))
            worst[frame["label"]] = (np.abs(mine - theirs).max(), error)
        print("\nBlender reference (matrix, metres):", {k: tuple(float(f"{x:.2g}") for x in v) for k, v in worst.items()})
        for label, (joint, point) in worst.items():
            self.assertLess(joint, 2e-4, label)
            self.assertLess(point, 1e-4, label)

    # Eyes -----------------------------------------------------------------

    def test_eye_joints_move_only_the_irises(self):
        rest = self.new.rest()
        for name in ("eye.L", "eye.R"):
            self.assertTrue(np.array_equal(rest[self.node[name]][1], [0, 0, 0, 1]))
        base = self.new.skin_matrices(rest)
        self.assertLess(np.abs(base - np.eye(4)).max(), 1e-5)
        for yaw, pitch, axis, sign in ((EYES["yawDegrees"][1], 0, 0, 1), (EYES["yawDegrees"][0], 0, 0, -1),
                                       (0, EYES["pitchDegrees"][0], 1, 1), (0, EYES["pitchDegrees"][1], 1, -1)):
            pose = self.new.rest()
            pose[self.node["eye.L"]][1] = quaternion(axis_angle((0, 1, 0), yaw) @ axis_angle((1, 0, 0), pitch))
            skin = self.new.skin_matrices(pose)
            for m, p, material in self.meshes(self.new):
                before = self.new.deform(m, p, base)
                move = self.new.deform(m, p, skin) - before
                left = before[:, 0] > 0.0025
                if material in EYE_MATERIALS:
                    self.assertGreater((sign * move[left][:, axis]).min(), 0.0005)
                    self.assertLess(np.abs(move[~left]).max(), 1e-9)
                else:
                    self.assertLess(np.abs(move).max(), 1e-9)

    # Clips ----------------------------------------------------------------

    def test_clip_structure(self):
        self.assertEqual([a["name"] for a in self.new.json["animations"]], [CLIP] + LOOPS[:6] + ["Wave"] + LOOPS[6:] + ["SitDown", "StandUp"] + TURNS)
        eyes = {self.node["eye.L"], self.node["eye.R"]}
        for clip in self.new.json["animations"][1:]:
            length = self.info["clips"][clip["name"]]["seconds"]
            seen = set()
            for c in clip["channels"]:
                node, path = c["target"]["node"], c["target"]["path"]
                self.assertNotIn((node, path), seen)
                seen.add((node, path))
                self.assertNotIn(node, eyes)
                self.assertTrue(path == "rotation" or (path == "translation" and node == self.node["pelvis"]))
                s = clip["samplers"][c["sampler"]]
                self.assertIn(s["interpolation"], ("STEP", "LINEAR"))
                t, v = self.new.read(s["input"])[:, 0], self.new.read(s["output"])
                self.assertEqual((len(t), t[0]), (len(v), 0))
                self.assertAlmostEqual(float(t[-1]), length, 5)
                self.assertTrue((np.diff(t) > 0).all() and np.isfinite(v).all())
                if path == "rotation":
                    self.assertLess(np.abs(np.linalg.norm(v, axis=1) - 1).max(), 1e-5)
                    self.assertGreater((v[1:] * v[:-1]).sum(1).min(), 0.9)
                if clip["name"] in LOOPS:
                    same = min(np.abs(v[0] - v[-1]).max(), np.abs(v[0] + v[-1]).max() if path == "rotation" else 9)
                    self.assertLess(same, 1e-5, clip["name"])
            if clip["name"] != "Wave":
                self.assertEqual(len(seen), 63)

    def sole(self, name, time):
        skin = self.new.skin_matrices(self.new.sample(name, time)[0])
        return {side: np.concatenate([self.new.deform(m, p, skin) for p in range(len(self.new.json["meshes"][m]["primitives"]))])
                for side, m in (("L", 13), ("R", 14))}

    def test_planted_feet_match_ground_speed(self):
        report = {}
        for name in GAITS:
            info = self.info["clips"][name]
            length = info["seconds"]
            velocity = -np.array(info["direction"]) * info["speedMetersPerSecond"]
            count = round(length * 60)
            slip = low = high = 0
            for k in range(count):
                a, b = self.sole(name, k / count * length), self.sole(name, (k + 1) / count * length)
                for side, (start, stop) in info["contactPhases"].items():
                    low = min(low, a[side][:, 1].min())
                    phase = (k / count - start) % 1
                    duration = (stop - start) % 1
                    # The last key interval already blends into the swing.
                    if phase + 1 / count > duration - 1 / motion.RATE / length:
                        continue
                    high = max(high, a[side][:, 1].min())
                    # The sole point closest to the floor is the one bearing weight.
                    touching = np.argsort(np.maximum(a[side][:, 1], b[side][:, 1]))[:20]
                    step = (b[side] - a[side])[touching].mean(0) - velocity * length / count
                    slip = max(slip, np.hypot(step[0], step[2]) / (length / count))
            report[name] = (round(slip, 3), round(low * 1000, 1), round(high * 1000, 1))
        print("\nfeet (slip m/s, lowest mm, highest planted mm):", report)
        for name, (slip, low, high) in report.items():
            self.assertLess(slip, 0.12 * self.info["clips"][name]["speedMetersPerSecond"], name)
            self.assertGreater(low, -8, name)
            self.assertLess(high, 8, name)

    def test_standing_and_sitting_feet_stay_put(self):
        for name in ("Idle", "SitIdle"):
            first = self.sole(name, 0)
            for time in np.linspace(0, 4, 9):
                now = self.sole(name, time)
                for side in "LR":
                    sole = first[side][:, 1] < 0.03
                    self.assertLess(np.abs(now[side] - first[side])[sole].max(), 1e-4)
                    self.assertLess(abs(now[side][:, 1].min()), 0.004)

    def test_sitting_down_and_standing_up_connect(self):
        offset = np.array(self.info["seat"]["standingRootOffset"])
        ends = {("SitDown", 0): ("Idle", offset), ("SitDown", 1): ("SitIdle", 0 * offset),
                ("StandUp", 0): ("SitIdle", 0 * offset), ("StandUp", 1): ("Idle", offset)}
        for (name, end), (other, shift) in ends.items():
            length = self.info["clips"][name]["seconds"]
            a = self.new.world(self.new.sample(name, end * length)[0])
            b = self.new.world(self.new.sample(other, 0)[0])
            for j in self.new.joints:
                self.assertLess(np.abs(a[j][:3, 3] - b[j][:3, 3] - shift).max(), 1e-5, (name, end))
                self.assertLess(np.abs(a[j][:3, :3] - b[j][:3, :3]).max(), 1e-5, (name, end))
        for name in ("SitDown", "StandUp"):
            length = self.info["clips"][name]["seconds"]
            first = self.sole(name, 0)
            for time in np.linspace(0, length, 40):
                now = self.sole(name, time)
                for side in "LR":
                    flat = first[side][:, 1] < 0.03
                    self.assertLess(np.abs(now[side] - first[side])[flat].max(), 2e-3, name)

    def test_turns_start_and_end_in_idle(self):
        idle = self.new.world(self.new.sample("Idle", 0)[0])
        for name in TURNS:
            info = self.info["clips"][name]
            curve = np.array(info["rootYawDegrees"])
            final = int(name[-3:]) if name.endswith("180") else int(name[-2:])
            sign = 1 if "Right" in name else -1
            self.assertEqual((curve[0], curve[-1]), (0, sign * final))
            self.assertTrue((np.diff(sign * curve) >= 0).all(), name)
            self.assertEqual(len(curve), round(info["seconds"] * motion.RATE) + 1)
            for time in (0, info["seconds"]):
                pose = self.new.world(self.new.sample(name, time)[0])
                self.assertLess(max(np.abs(pose[j] - idle[j]).max() for j in self.new.joints), 1e-5, name)

    def test_turning_feet_stay_planted(self):
        report = {}
        for name in TURNS:
            info = self.info["clips"][name]
            curve, count = np.array(info["rootYawDegrees"]), (len(info["rootYawDegrees"]) - 1) * 4
            world = []
            for k in range(count + 1):
                turn = motion.ry(-np.interp(k / count, np.linspace(0, 1, len(curve)), curve))
                world.append({s: v @ turn.T for s, v in self.sole(name, k / count * info["seconds"]).items()})
            drift = gap = low = 9
            drift = 0
            for side, spans in info["contactPhases"].items():
                self.assertEqual((spans[0][0], spans[-1][1]), (0, 1))
                for a, b in spans:
                    frames = [world[k][side] for k in range(round(a * count), round(b * count) + 1)]
                    flat = frames[0][:, 1] < 0.03
                    drift = max(drift, max(np.abs(f - frames[0])[flat].max() for f in frames))
            for k in range(count + 1):
                supported = [any(a - 1e-6 <= k / count <= b + 1e-6 for a, b in s) for s in info["contactPhases"].values()]
                self.assertTrue(any(supported), name)
                left, right = world[k]["L"], world[k]["R"]
                low = min(low, left[:, 1].min(), right[:, 1].min())
                # Widest gap between the shoe outlines seen from above.
                best = -9
                for angle in np.radians(np.arange(0, 360, 6)):
                    axis = np.array([np.cos(angle), np.sin(angle)])
                    best = max(best, (left[:, ::2] @ axis).min() - (right[:, ::2] @ axis).max())
                gap = min(gap, best)
            report[name] = tuple(round(float(x) * 1000, 2) for x in (drift, low, gap))
        print("\nturns (planted drift, lowest point, shoe gap, mm):", report)
        for name, (drift, low, gap) in report.items():
            self.assertLess(drift, 1.0, name)
            self.assertGreater(low, -5, name)
            self.assertGreater(gap, 0, name)

    def test_wave_is_masked_and_leaves_from_idle(self):
        clip = self.new.animation("Wave")
        names = {self.new.nodes[c["target"]["node"]]["name"] for c in clip["channels"]}
        self.assertEqual(names, set(motion.WAVE_JOINTS))
        self.assertEqual(names, set(self.info["masks"]["wave"]))
        idle = self.new.sample("Idle", 0)[0]
        for time in (0, 2.4):
            wave = self.new.sample("Wave", time)[0]
            for n in names:
                self.assertGreater(abs(wave[self.node[n]][1] @ idle[self.node[n]][1]), 1 - 1e-6, n)

    def test_wave_over_walk_keeps_the_gait(self):
        mask = self.info["masks"]["wave"]
        for time in np.linspace(0, 2.4, 25):
            walk = self.new.sample("Walk", time % self.info["clips"]["Walk"]["seconds"])[0]
            wave = self.new.sample("Wave", time)[0]
            mixed = {k: list(v) for k, v in walk.items()}
            for n, w in mask.items():
                mixed[self.node[n]][1] = slerp(walk[self.node[n]][1], wave[self.node[n]][1], w)
            a, b = self.new.world(walk), self.new.world(mixed)
            for n in ("foot.L", "foot.R", "toes.L", "pelvis"):
                self.assertLess(np.abs(a[self.node[n]] - b[self.node[n]]).max(), 1e-9)
            if 0.7 < time < 1.6:
                self.assertGreater(b[self.node["hand.R"]][1, 3], b[self.node["chest"]][1, 3] + 0.15)


if __name__ == "__main__":
    unittest.main()
