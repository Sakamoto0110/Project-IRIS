"""Offline motion regression. Run with Blender's Python and two paths: actor.glb gameplay.glb."""
import argparse
import json
from pathlib import Path
import sys

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "pixie"))
from glb import Glb, axis_angle, quaternion


def geometry(source, game):
    assert len(source.joints) == 62 and game.joint_names == source.joint_names + ["eye.L", "eye.R"]
    np.testing.assert_array_equal(source.inverse_bind(), game.inverse_bind()[:62])
    assert game.bin.startswith(source.bin), "Original binary streams changed"
    for key in ("accessors", "bufferViews", "animations"):
        assert game.json[key][:len(source.json[key])] == source.json[key], key
    for key in ("materials", "textures", "images"):
        assert game.json.get(key) == source.json.get(key), key

    # The white paint is shared with some outfits. Only the face may acquire eye weights.
    eye_paint = {"eye ring", "eye upper", "eye", "eye light", "pupil", "white", "eye glint"}
    parts = []
    for i, (a, b) in enumerate(zip(source.json["meshes"], game.json["meshes"], strict=True)):
        assert {**a, "primitives": b["primitives"]} == b
        for j, (p, q) in enumerate(zip(a["primitives"], b["primitives"], strict=True)):
            mat = game.json["materials"][q["material"]]["name"].split(" / ")[-1]
            eye = b["name"].startswith("02 ") and mat in eye_paint
            attrs = p["attributes"].copy()
            if eye:
                for key in ("JOINTS_0", "WEIGHTS_0"):
                    attrs[key] = q["attributes"][key]
            assert {**p, "attributes": attrs} == q, (b["name"], mat)
            parts.append((i, j, eye))
    return parts


def reference(source, game, parts):
    clip, = source.json["animations"]
    keys = max((source.read(s["input"])[:, 0] for s in clip["samplers"]), key=len)
    assert len(keys) == 292
    frames = [1, 11, 35, 148, 231, 292]
    peak = 0.
    for frame in frames:
        def sample(model):
            pose, weights = model.sample(clip["name"], float(keys[frame - 1]))
            return model.skin_matrices(pose), weights

        a, aw = sample(source)
        b, bw = sample(game)
        np.testing.assert_allclose(a, b[:62], atol=1e-7, rtol=0)
        for i, j, _ in parts:
            delta = source.deform(i, j, a, aw.get(i)) - game.deform(i, j, b, bw.get(i))
            error = float(np.linalg.norm(delta, axis=1).max())
            assert error < 2e-6, (frame, i, j, error)
            peak = max(peak, error)
    return {"frames": frames, "maxErrorMeters": peak}


def gaze(game, parts, nodes):
    rest = game.skin_matrices(game.rest())
    moved = {}
    for name, sign in (("eye.L", 1), ("eye.R", -1)):
        pose = game.rest()
        assert game.parent[nodes[name]] == nodes["head"]
        pose[nodes[name]][1] = quaternion(axis_angle([0, 1, 0], 4))
        active = game.skin_matrices(pose)
        moved[name] = 0
        for i, j, eye in parts:
            xyz = game.deform(i, j, rest)
            mask = np.linalg.norm(game.deform(i, j, active) - xyz, axis=1) > 1e-6
            if eye:
                center = (xyz[:, 0].min() + xyz[:, 0].max()) / 2
                np.testing.assert_array_equal(mask, (xyz[:, 0] - center) * sign > 0)
            else:
                assert not mask.any(), (name, game.json["meshes"][i]["name"], j)
            moved[name] += int(mask.sum())
        assert moved[name] > 100
    return moved


def motion(game, nodes):
    loops = {"Idle", "SitIdle", "Walk", "WalkBack", "StrafeLeft", "StrafeRight",
             "Run", "RunBack", "RunStrafeLeft", "RunStrafeRight"}
    clips = {a["name"] for a in game.json["animations"][1:]}
    turns = {f"Turn{s}{a}" for s in ("Left","Right") for a in (20,45,90,180)}
    assert clips == loops | turns | {"Wave", "SitDown", "StandUp"} and len(game.json["animations"]) == 22
    travel = {}
    for name in sorted(clips):
        clip = game.animation(name)
        targets = [c["target"] for c in clip["channels"]]
        assert all(t["node"] in game.joints[:62] and t["path"] in ("rotation", "translation") for t in targets)
        if name == "Wave":
            names = {game.nodes[t["node"]]["name"] for t in targets}
            assert "hand.R" in names and names <= {"spine", "chest"} | set(game.joint_names[22:41])
            assert all(t["path"] == "rotation" for t in targets)
        end = max(float(game.read(s["input"])[-1, 0]) for s in clip["samplers"])
        assert 0 < end < 10
        poses = [game.world(game.sample(name, t)[0]) for t in (0, end / 2, end)]
        assert np.isfinite([list(p.values()) for p in poses]).all()
        if name in loops:
            for joint in game.joints:
                np.testing.assert_allclose(poses[0][joint], poses[-1][joint], atol=1e-6, rtol=0)
        if name in ("Walk", "Wave"):
            node = nodes["foot.L" if name == "Walk" else "hand.R"]
            travel[name] = float(np.linalg.norm(poses[1][node][:3, 3] - poses[0][node][:3, 3]))
            assert travel[name] > .1, name
    return {"closedLoops": len(loops), "turns":len(turns), "travelMeters": travel}


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("source")
    parser.add_argument("gameplay")
    args = parser.parse_args()
    source, game = Glb(args.source), Glb(args.gameplay)
    nodes = dict(zip(game.joint_names, game.joints))
    parts = geometry(source, game)
    print(json.dumps({"reference": reference(source, game, parts), "movedVertices": gaze(game, parts, nodes),
                      "motion": motion(game, nodes)}, indent=2))
