"""Render contact sheets in Blender: blender -b --factory-startup --python render.py -- <glb> <out> <shot>..."""
import json
import sys
from pathlib import Path

import bpy
import numpy as np
from mathutils import Quaternion, Vector

args = sys.argv[sys.argv.index("--") + 1:]
source, output, shots = str(Path(args[0]).resolve()), Path(args[1]).resolve(), args[2:]
output.mkdir(parents=True, exist_ok=True)
bpy.ops.wm.read_factory_settings(use_empty=True)
scene = bpy.context.scene
scene.render.fps = 30
bpy.ops.import_scene.gltf(filepath=source)
rig = next(o for o in scene.objects if o.type == "ARMATURE")
rig.rotation_mode = "XYZ"
CLIPS = json.loads(Path(source).with_suffix(".json").read_text(encoding="utf-8"))["clips"]
for o in list(scene.objects):
    if o.type == "MESH" and not o.find_armature():
        o.hide_render = True
scene.render.engine = "BLENDER_WORKBENCH"
scene.display.shading.light = "STUDIO"
scene.display.shading.color_type = "MATERIAL"
scene.display.shading.show_cavity = False
scene.view_settings.view_transform = "Standard"
for m in bpy.data.materials:
    node = next((n for n in m.node_tree.nodes if n.type in ("BSDF_PRINCIPLED", "EMISSION")), None) if m.node_tree else None
    if node:
        m.diffuse_color = node.inputs[0].default_value
camera = bpy.data.objects.new("camera", bpy.data.cameras.new("camera"))
camera.data.type = "ORTHO"
scene.collection.objects.link(camera)
scene.camera = camera
world = bpy.data.worlds.new("world")
scene.world = world
VIEWS = {"front": (0, -1, 0), "side": (1, 0, 0), "back": (0, 1, 0), "turn": (0.7, -0.7, 0.15), "right": (-1, 0, 0)}


def aim(view, centre, height, size):
    d = Vector(VIEWS[view]).normalized()
    camera.location = Vector(centre) + d * 5
    camera.rotation_euler = d.to_track_quat("Z", "Y").to_euler()
    camera.data.ortho_scale = height
    scene.render.resolution_x = scene.render.resolution_y = size


def play(name):
    # A partial clip must not inherit the previous pose.
    for bone in rig.pose.bones:
        bone.matrix_basis.identity()
    rig.animation_data_create()
    for a in rig.animation_data.nla_tracks:
        a.mute = True
    action = next(a for a in bpy.data.actions if a.name == name or a.name.startswith(name + "_"))
    rig.animation_data.action = action
    slot = next((s for s in action.slots if s.target_id_type == "OBJECT"), None)
    if slot:
        rig.animation_data.action_slot = slot
    return action


def shoot(path):
    scene.render.filepath = str(path)
    bpy.ops.render.render(write_still=True)
    image = bpy.data.images.load(str(path))
    pixels = np.array(image.pixels[:], np.float32).reshape(image.size[1], image.size[0], 4)
    bpy.data.images.remove(image)
    path.unlink()
    return pixels


def sheet(name, rows):
    pixels = np.concatenate([np.concatenate(r, 1) for r in rows][::-1], 0)
    image = bpy.data.images.new(name, pixels.shape[1], pixels.shape[0], alpha=True)
    image.pixels = pixels.ravel()
    image.filepath_raw = str(output / f"{name}.png")
    image.file_format = "PNG"
    image.save()


for shot in shots:
    if shot == "eyes":
        rig.animation_data_clear()
        for b in rig.pose.bones:
            b.matrix_basis.identity()
        aim("front", (0.0025, 0, 1.56), 0.19, 420)
        cells = []
        for yaw, pitch in ((-5.5, 0), (0, 0), (5.5, 0), (0, -2.5), (0, 0.8), (5.5, 0.8)):
            for eye in ("eye.L", "eye.R"):
                bone = rig.pose.bones[eye]
                rest = bone.bone.matrix_local.to_3x3().to_quaternion()
                # glTF Y-up axes to Blender Z-up: yaw about +Z, pitch about +X.
                turn = Quaternion((0, 0, 1), np.radians(yaw)) @ Quaternion((1, 0, 0), np.radians(pitch))
                bone.rotation_mode = "QUATERNION"
                bone.rotation_quaternion = rest.inverted() @ turn @ rest
            cells.append(shoot(output / "cell.png"))
        sheet("eyes", [cells[:3], cells[3:]])
        continue
    # "Clip@joint" renders close views around one joint.
    shot, _, joint = shot.partition("@")
    action = play(shot)
    start, stop = action.frame_range
    if joint:
        cells = []
        for k in range(2):
            scene.frame_set(int(start + (stop - start) * k / 2))
            centre = rig.matrix_world @ rig.pose.bones[joint].head
            for view in ("side", "right", "front", "turn"):
                aim(view, centre, 0.42, 420)
                cells.append(shoot(output / "cell.png"))
        sheet(f"{shot}-{joint}", [cells[:4], cells[4:]])
        continue
    rows = []
    for view in ("side", "front", "turn"):
        cells = []
        for k in range(8):
            f = start + (stop - start) * k / (7 if shot.startswith("Turn") else 8)
            scene.frame_set(int(f), subframe=f % 1)
            # Turns are shown in the world, with their root curve applied.
            curve = CLIPS.get(shot, {}).get("rootYawDegrees", [0, 0])
            rig.rotation_euler.z = -np.radians(np.interp((f - start) / (stop - start), np.linspace(0, 1, len(curve)), curve))
            aim(view, (0, 0, 0.9), 1.95, 300)
            cells.append(shoot(output / "cell.png"))
        rows.append(cells)
    rig.rotation_euler.z = 0
    sheet(shot, rows)
