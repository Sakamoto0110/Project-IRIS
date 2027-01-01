"""Build assets/npcs/iris-gameplay from the untouched Depth/Iris-depth.glb."""
import argparse
import hashlib
import json
import re
from pathlib import Path

import numpy as np

import motion
from glb import Glb

ROOT = Path(__file__).resolve().parents[2]
SOURCE = ROOT / "assets/npcs/NPC-2.8-20261229/Depth/Iris-depth.glb"
OUTPUT = ROOT / "assets/npcs/iris-gameplay"
SOURCE_SHA256 = "e40ec6d5ae77778b405bad5fb471e8d5fb2cb168021ce5116c25b93f60933bc0"

EYE_MATERIALS = {"Iris / " + n for n in ("eye ring", "eye upper", "eye", "eye light", "pupil", "white", "eye glint")}
FACE_CENTRE = 0.0025
# The irises are painted layers over a curved sclera. Turning about the centre
# of that curve keeps them on its surface; see README.md.
PIVOTS = {"eye.L": (0.002, 1.5569, 0.028), "eye.R": (0.003, 1.5569, 0.028)}
EYES = {"yawDegrees": [-5.5, 5.5], "pitchDegrees": [-2.5, 0.8], "gazeYawDegrees": [-30, 30], "gazePitchDegrees": [-20, 6]}


def add_eyes(glb):
    skin = glb.json["skins"][0]
    head = next(j for j in skin["joints"] if glb.nodes[j]["name"] == "head")
    matrices = glb.inverse_bind()
    head_bind = np.linalg.inv(matrices[skin["joints"].index(head)])
    index = {}
    for name, pivot in PIVOTS.items():
        local = np.linalg.inv(head_bind) @ np.r_[pivot, 1]
        node = {"name": name, "translation": [float(np.float32(x)) for x in local[:3]]}
        glb.nodes.append(node)
        glb.nodes[head].setdefault("children", []).append(len(glb.nodes) - 1)
        glb.parent[len(glb.nodes) - 1] = head
        offset = np.eye(4)
        offset[:3, 3] = node["translation"]
        matrices = np.concatenate([matrices, np.linalg.inv(head_bind @ offset)[None]])
        index[name] = len(skin["joints"])
        skin["joints"].append(len(glb.nodes) - 1)
    # The first 62 matrices must stay bit-identical.
    packed = matrices.transpose(0, 2, 1).astype(np.float32)
    packed[:62] = glb.read(skin["inverseBindMatrices"]).reshape(-1, 4, 4)
    skin["inverseBindMatrices"] = glb.append(packed, "MAT4")
    moved = {}
    for mesh in glb.json["meshes"]:
        for p in mesh["primitives"]:
            material = glb.json["materials"][p["material"]]["name"]
            if material not in EYE_MATERIALS:
                continue
            points = glb.read(p["attributes"]["POSITION"])
            joints = np.zeros_like(glb.read(p["attributes"]["JOINTS_0"]))
            weights = np.zeros((len(points), 4), np.float32)
            joints[:, 0] = np.where(points[:, 0] > FACE_CENTRE, index["eye.L"], index["eye.R"])
            weights[:, 0] = 1
            p["attributes"]["JOINTS_0"] = glb.append(joints, "VEC4", target=34962)
            p["attributes"]["WEIGHTS_0"] = glb.append(weights, "VEC4", target=34962)
            moved[material] = len(points)
    return moved


def add_clip(glb, rig, name, times, frames, shifts=None):
    """Write rotations for the given joints, plus pelvis translation."""
    samplers, channels, inputs = [], [], {}

    def write(node, path, values, kind):
        moving = np.abs(values - values[0]).max() > 1e-6
        keys = times if moving else np.array([times[0], times[-1]])
        values = values if moving else values[[0, -1]]
        if len(keys) not in inputs:
            inputs[len(keys)] = glb.append(keys.astype(np.float32), "SCALAR", bounds=True)
        samplers.append({"input": inputs[len(keys)], "interpolation": "LINEAR" if moving else "STEP",
                         "output": glb.append(values.astype(np.float32), kind)})
        channels.append({"sampler": len(samplers) - 1, "target": {"node": node, "path": path}})

    for joint in frames[0]:
        q = np.array([f[joint] for f in frames])
        for k in range(1, len(q)):
            if q[k] @ q[k - 1] < 0:
                q[k] = -q[k]
        write(rig.node[joint], "rotation", q, "VEC4")
    if shifts is not None:
        write(rig.node["pelvis"], "translation", rig.rest[rig.node["pelvis"]][0] + np.array(shifts), "VEC3")
    glb.json["animations"].append({"name": name, "samplers": samplers, "channels": channels})


def compact(data):
    """Indent objects but keep number lists on one line."""
    text = json.dumps(data, indent=2)
    return re.sub(r"\[[^\[\]{}\"]*\]", lambda m: "[" + ", ".join(m.group()[1:-1].replace(",", " ").split()) + "]", text)


def build(source=SOURCE, output=OUTPUT):
    digest = hashlib.sha256(Path(source).read_bytes()).hexdigest()
    if digest != SOURCE_SHA256:
        raise SystemExit(f"{source} changed: {digest}")
    glb = Glb(source)
    rig = motion.Rig(glb)
    clips = {}

    def loop(name, length, pose, speed=0.0, direction=None, contacts=None):
        count = round(length * motion.RATE)
        phases = np.arange(count + 1) / count
        poses = [pose(p % 1) for p in phases]
        add_clip(glb, rig, name, phases * length, [p.locals() for p in poses], [p.shift for p in poses])
        clips[name] = {"seconds": round(length, 6), "loop": True, "speedMetersPerSecond": speed}
        if direction:
            clips[name]["direction"] = direction
        if contacts:
            clips[name]["contactPhases"] = contacts

    def stance(spec):
        return {"L": [0, spec["stance"]], "R": [0.5, round((spec["stance"] + 0.5) % 1, 4)]}

    loop("Idle", 4.0, lambda p: motion.idle(rig, p))
    for name, spec in (("Walk", motion.WALK), ("Run", motion.RUN)):
        loop(name, spec["cycle"], motion.Gait(rig, spec).pose, spec["speed"], [0, 0, 1], stance(spec))
    loop("WalkBack", motion.BACK["cycle"], motion.reverse(motion.Gait(rig, motion.BACK)), motion.BACK["speed"], [0, 0, -1], stance(motion.BACK))
    for name, sign in (("StrafeLeft", 1), ("StrafeRight", -1)):
        spec = dict(motion.STRAFE, travel=90 * sign, hips=48 * sign, feet=66 * sign)
        loop(name, spec["cycle"], motion.Gait(rig, spec).pose, spec["speed"], [sign, 0, 0], stance(spec))
    length = 2.4
    times = np.arange(round(length * motion.RATE) + 1) / motion.RATE
    add_clip(glb, rig, "Wave", times, [motion.wave(rig, t, length) for t in times])
    clips["Wave"] = {"seconds": length, "loop": False, "mask": "wave", "fadeInSeconds": 0.12, "fadeOutSeconds": 0.2}
    loop("SitIdle", 4.0, lambda p: motion.sit(rig, p))
    loop("RunBack", motion.RUN_BACK["cycle"], motion.reverse(motion.Gait(rig, motion.RUN_BACK)), motion.RUN_BACK["speed"],
         [0, 0, -1], stance(motion.RUN_BACK))
    for name, sign in (("RunStrafeLeft", 1), ("RunStrafeRight", -1)):
        spec = dict(motion.RUN_STRAFE, travel=90 * sign, hips=48 * sign, feet=66 * sign)
        loop(name, spec["cycle"], motion.Gait(rig, spec).pose, spec["speed"], [sign, 0, 0], stance(spec))
    for name, length, lean, path in (("SitDown", 1.4, 38, lambda u: u), ("StandUp", 1.3, 44, lambda u: 1 - u)):
        times = np.arange(round(length * motion.RATE) + 1) / motion.RATE
        poses = [motion.seating(rig, path(t / times[-1]), lean) for t in times]
        add_clip(glb, rig, name, times, [p.locals() for p in poses], [p.shift for p in poses])
        clips[name] = {"seconds": length, "loop": False, "root": "seat"}
    clips["SitIdle"]["root"] = "seat"
    for side, sign in (("Left", -1), ("Right", 1)):
        for angle in motion.TURNS:
            turn = motion.Turn(rig, angle, sign)
            keys = range(turn.keys + 1)
            poses = [turn.pose(k) for k in keys]
            add_clip(glb, rig, f"Turn{side}{angle}", np.array(keys) / motion.RATE, [p.locals() for p in poses], [p.shift for p in poses])
            clips[f"Turn{side}{angle}"] = {
                "seconds": round(turn.keys / motion.RATE, 6), "loop": False, "contactPhases": turn.contacts(),
                "rootYawDegrees": [round(float(sign * turn.root(k)), 5) + 0.0 for k in keys]}
    leggings = next(i for i, m in enumerate(glb.json["meshes"]) if "Leggings" in m["name"])
    skin = glb.skin_matrices(glb.sample("SitIdle", 0)[0])
    under = np.concatenate([glb.deform(leggings, p, skin) for p in range(len(glb.json["meshes"][leggings]["primitives"]))])
    clips["SitIdle"]["seatHeightMeters"] = round(float(under[under[:, 2] < 0.15][:, 1].min()), 3)
    moved = add_eyes(glb)

    output = Path(output)
    output.mkdir(parents=True, exist_ok=True)
    glb.save(output / "Iris-gameplay.glb")
    names = glb.joint_names
    interface = {
        "asset": "Iris-gameplay.glb",
        "source": {"path": "assets/npcs/NPC-2.8-20261229/Depth/Iris-depth.glb", "sha256": digest},
        "axes": {"up": "+Y", "forward": "+Z", "characterLeft": "+X", "units": "metres"},
        "eyes": {
            "joints": {"left": "eye.L", "right": "eye.R"},
            "jointIndices": {n: names.index(n) for n in PIVOTS},
            "parent": "head",
            "restRotation": [0, 0, 0, 1],
            "localRotation": "Ry(yaw) * Rx(pitch). Positive yaw looks to her left, positive pitch looks down.",
            **EYES,
            "gazeToJoint": "Scale each axis linearly from its gaze range to its joint range, then clamp.",
            "keepAtZero": ["LookLeft.*", "LookRight.*", "LookUp.*", "LookDown.*"],
        },
        "masks": {"wave": {n: (0.35 if n in ("spine", "chest") else 1.0) for n in motion.WAVE_JOINTS}},
        "clips": clips,
        "seat": {
            "standingRootOffset": [0, 0, motion.SEAT_OFFSET],
            "use": "SitDown, SitIdle and StandUp keep the root at the seat. Place it standingRootOffset behind the "
                   "standing root on the first frame of SitDown, and move it back on the last frame of StandUp. "
                   "Cut to and from Idle at time 0 without a fade; the world pose matches.",
        },
        "referenceClip": "Iris | 3D controls",
    }
    (output / "Iris-gameplay.json").write_text(compact(interface) + "\n", encoding="utf-8", newline="\n")
    return glb, moved


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--output", type=Path, default=OUTPUT)
    glb, moved = build(output=parser.parse_args().output)
    print("joints", len(glb.joints), "clips", [a["name"] for a in glb.json["animations"]])
    print("eye vertices", moved, "bytes", len(glb.bin))
