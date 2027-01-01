"""Record how Blender deforms the original GLB: blender -b --factory-startup --python reference.py

Joint matrices, expression weights and positions come from Blender's own
evaluation. glb.py only reads the raw accessors here.
"""
import hashlib
import json
import sys
from pathlib import Path

import bpy
import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parent))
from build import OUTPUT, SOURCE  # noqa: E402
from glb import Glb  # noqa: E402

CLIP, FPS = "Iris | 3D controls", 24
# Blender is Z-up: glTF (x, y, z) = Blender (x, z, -y).
TO_GLTF = np.array([[1, 0, 0, 0], [0, 0, 1, 0], [0, -1, 0, 0], [0, 0, 0, 1.0]])

glb = Glb(SOURCE)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = FPS
bpy.ops.import_scene.gltf(filepath=str(SOURCE))
rig = next(o for o in scene.objects if o.type == "ARMATURE")
names = glb.joint_names
bind = np.linalg.inv(glb.inverse_bind())


def near(points, centre, count):
    return np.argsort(np.linalg.norm(points - centre, axis=1))[:count]


objects, samples, imported_as = [], [], {}
for node in glb.nodes:
    if "mesh" not in node:
        continue
    # The importer puts animated shape keys on a child named "<node>.001".
    obj = next(o for o in scene.objects if o.type == "MESH" and o.name in (node["name"], node["name"] + ".001"))
    imported_as[node["name"]] = obj
    mesh = glb.json["meshes"][node["mesh"]]
    base = np.array([v.co for v in obj.data.vertices])
    offset = 0
    for number, p in enumerate(mesh["primitives"]):
        points = glb.read(p["attributes"]["POSITION"]).astype(float)
        imported = (np.c_[base[offset:offset + len(points)], np.ones(len(points))] @ TO_GLTF.T)[:, :3]
        if imported.shape != points.shape or np.abs(imported - points).max() > 1e-5:
            raise SystemExit(f"Blender reordered {node['name']} primitive {number}")
        chosen = set(np.linspace(0, len(points) - 1, 4).astype(int).tolist())
        for joint in ("fore.L", "fore.R", "calf.L", "calf.R"):
            centre = bind[names.index(joint)][:3, 3]
            close = near(points, centre, 10)
            chosen |= {int(k) for k in close if np.linalg.norm(points[k] - centre) < 0.07}
        if "Eyes" in node["name"]:
            chosen |= set(np.linspace(0, len(points) - 1, 8).astype(int).tolist())
        normals = glb.read(p["attributes"]["NORMAL"]).astype(float)
        joints, weights = glb.read(p["attributes"]["JOINTS_0"]), glb.read(p["attributes"]["WEIGHTS_0"]).astype(float)
        if any("NORMAL" in t for t in p.get("targets", [])):
            raise SystemExit("morph normals need handling")
        for k in sorted(chosen):
            samples.append(dict(node=node["name"], mesh=node["mesh"], primitive=number, vertex=k))
            objects.append((obj, offset + k, normals[k], joints[k], weights[k]))
        offset += len(points)
    if offset != len(base):
        raise SystemExit(f"{node['name']}: vertex count differs")


def record(label, frame):
    if frame is None:
        rig.data.pose_position = "REST"
    else:
        rig.data.pose_position = "POSE"
        scene.frame_set(int(frame), subframe=frame % 1)
    graph = bpy.context.evaluated_depsgraph_get()
    posed = rig.evaluated_get(graph)
    skin = []
    for name in names:
        bone = posed.pose.bones[name]
        matrix = np.array(posed.matrix_world @ bone.matrix @ bone.bone.matrix_local.inverted() @ rig.matrix_world.inverted())
        skin.append(TO_GLTF @ matrix @ TO_GLTF.T)
    skin = np.array(skin)
    expressions, evaluated = {}, {}
    for node in glb.nodes:
        if "mesh" not in node:
            continue
        obj = imported_as[node["name"]]
        if obj.data.shape_keys:
            keys = obj.data.shape_keys.evaluated_get(graph).key_blocks
            for key in keys[1:]:
                if frame is None:
                    continue
                expressions[key.name] = float(key.value)
        shape = obj.evaluated_get(graph)
        mesh = shape.to_mesh()
        co = np.empty(len(mesh.vertices) * 3)
        mesh.vertices.foreach_get("co", co)
        world = np.array(shape.matrix_world)
        evaluated[obj.name] = (np.c_[co.reshape(-1, 3), np.ones(len(co) // 3)] @ world.T @ TO_GLTF.T)[:, :3]
        shape.to_mesh_clear()
    positions, normals = [], []
    for obj, index, normal, joints, weights in objects:
        positions.append(evaluated[obj.name][index].round(7).tolist())
        blend = np.einsum("k,kij->ij", weights, skin[joints])[:3, :3]
        n = np.linalg.inv(blend).T @ normal
        normals.append((n / np.linalg.norm(n)).round(6).tolist())
    model = skin @ bind
    return {"label": label, "seconds": None if frame is None else frame / FPS,
            "expressions": expressions, "jointMatrices": model.transpose(0, 2, 1).reshape(-1, 16).round(7).tolist(),
            "positions": positions, "normals": normals}


clip = glb.animation(CLIP)
smile = None
for channel in clip["channels"]:
    node = glb.nodes[channel["target"]["node"]]
    if channel["target"]["path"] == "weights" and "Eyes" in node["name"]:
        targets = glb.json["meshes"][node["mesh"]]["extras"]["targetNames"]
        s = clip["samplers"][channel["sampler"]]
        table = glb.read(s["output"]).reshape(-1, len(targets))
        times = glb.read(s["input"])[:, 0]
        blink = round(float(times[np.argmax(table[:, targets.index("Blink.L")])]) * FPS)
        smile = round(float(times[np.argmax(table[:, targets.index("Smile")])]) * FPS)
frames = [record("first", 1), record("middle", 146), record("final", 292), record("blink", blink),
          record("smile", smile), record("betweenKeys", 146.5)]
# A deforming shape key would leak into the rest frame, so mute them first.
for obj in scene.objects:
    if obj.type == "MESH" and obj.data.shape_keys:
        obj.data.shape_keys.animation_data_clear()
        for key in obj.data.shape_keys.key_blocks[1:]:
            key.value = 0
bpy.context.view_layer.update()
rest = record("rest", None)
rest["expressions"] = {k: 0.0 for k in frames[0]["expressions"]}
frames.insert(0, rest)
result = {
    "source": {"path": "assets/npcs/NPC-2.8-20261229/Depth/Iris-depth.glb",
               "sha256": hashlib.sha256(SOURCE.read_bytes()).hexdigest()},
    "evaluator": f"Blender {bpy.app.version_string}",
    "clip": CLIP,
    "conventions": {
        "axes": "+Y up, +Z forward, metres, model space",
        "jointMatrices": "One 16-float column-major global joint matrix per jointOrder entry, inverse bind not applied",
        "normals": "Unit length. Source normal times the inverse transpose of the blended skin matrix; "
                   "joint matrices are Blender's, the blend follows the glTF rule. No morph target has normals.",
        "betweenKeys": "Blender interpolates quaternion components linearly; glTF asks for slerp.",
    },
    "jointOrder": names,
    "samples": samples,
    "frames": frames,
}
path = OUTPUT / "reference/Iris-depth.reference.json"
path.parent.mkdir(parents=True, exist_ok=True)
path.write_text(json.dumps(result, separators=(",", ":")) + "\n", encoding="utf-8", newline="\n")
print("REFERENCE", len(samples), "samples", [(f["label"], f["seconds"]) for f in frames], len(frames[1]["expressions"]), path.stat().st_size)
