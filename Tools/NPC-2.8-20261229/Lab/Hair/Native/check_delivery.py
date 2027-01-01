"""Read the published pair in Blender 5.3.1 without modifying either file."""
from pathlib import Path
import hashlib
import json
import math
import sys
import time

import bpy
from mathutils import Quaternion

lab = Path(__file__).resolve().parent
src = lab.parents[2] / 'artifacts' / 'Depth-Hair'
sys.dont_write_bytecode = True
sys.path.insert(0, str(src))
import IrisHair as hair


def open_scene(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=True, use_scripts=False)
    assert hair._NAMESPACE not in bpy.app.driver_namespace
    rig = bpy.context.view_layer.objects.active
    assert hair.compatible(rig)
    assert len(hair.hair_names(rig)) == 22
    text = bpy.data.texts['IrisHair.py']
    assert not text.use_module
    assert text.as_string().strip() == (src / 'IrisHair.py').read_text(encoding='utf8').strip()
    return rig, text


def vertices(meshes):
    dg = bpy.context.evaluated_depsgraph_get()
    return {obj.name: [v.co.copy() for v in obj.evaluated_get(dg).data.vertices] for obj in meshes}


def difference(before, after):
    return {k: max((a - b).length for a, b in zip(before[k], after[k])) for k in before}


def sha256(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


report = {'blender': bpy.app.version_string,
          'method': 'Read final files with saved UI and automatic script execution disabled. In the background process, initialize the Scripting editor by re-entering its area type, then call the Run Script operator used by Alt+P. Invoke its registered callback directly while moving the head. No keyboard input or viewport latency measurement.',
          'sha256': {n: sha256(src / n) for n in ['Iris-pose.blend', 'Iris-depth.blend', 'IrisHair.py']}}
rig, text = open_scene(src / 'Iris-pose.blend')
assert not (rig.animation_data and rig.animation_data.action)
assert rig.mode == 'POSE'
solver = hair.Dynamics(rig)
names = solver.names
bones = rig.pose.bones
assert all(bones[k].rotation_mode == 'QUATERNION' for k in names)
assert all(tuple(bones[k].rotation_quaternion) == (1., 0., 0., 0.) for k in names)
meshes = [o for o in bpy.context.scene.objects if o.type == 'MESH' and any(g.name.startswith('Hair.') for g in o.vertex_groups)]
weights = {}
for obj in meshes:
    mapping = {g.index: g.name for g in obj.vertex_groups if g.name in names}
    for v in obj.data.vertices:
        for w in v.groups:
            if w.group in mapping and w.weight > .0001:
                k = mapping[w.group]
                weights[k] = weights.get(k, 0) + 1
print('Meshes', [(o.name, len(o.data.vertices)) for o in meshes], 'links with weights', len(weights), flush=True)
assert len(weights) == 44 and len(meshes) >= 2
screen = next(iter(bpy.data.workspaces['Scripting'].screens))
area = next(a for a in screen.areas if a.type == 'TEXT_EDITOR')
assert area.spaces.active.text == text
with bpy.context.temp_override(screen=screen):
    area.type = 'VIEW_3D'
    area.type = 'TEXT_EDITOR'
region = next(r for r in area.regions if r.type == 'WINDOW')
with bpy.context.temp_override(screen=screen), bpy.context.temp_override(area=area, region=region):
    assert bpy.context.space_data.text == text
    assert bpy.context.workspace.name == 'Scripting'
    assert bpy.ops.text.run_script() == {'FINISHED'}
control = bpy.app.driver_namespace[hair._NAMESPACE].__globals__['_live']
assert control.name == rig.name and bpy.app.timers.is_registered(control.timer)
head = bones['head']
original = head.rotation_quaternion.copy()
print('Head rotation mode', head.rotation_mode, flush=True)
assert head.rotation_mode == 'QUATERNION'
for i in range(1, 16):
    head.rotation_quaternion = original @ Quaternion((0., 1., 0.), .55 * i / 15)
    control.last = time.perf_counter() - 1. / 60
    assert control.timer()
active = vertices(meshes)
angles = [bones[k].rotation_quaternion.angle for k in names]
assert max(angles) > .02
assert bpy.ops.iris_a09.stop_bob(freeze=False) == {'FINISHED'}
assert not bpy.app.timers.is_registered(control.timer)
assert all(tuple(bones[k].rotation_quaternion) == (1., 0., 0., 0.) for k in names)
assert not hair.has_hair_keys(rig)
diff = difference(active, vertices(meshes))
print('Maximum displacement by mesh in m', diff, flush=True)
assert min(diff.values()) > .0001
report['pose'] = dict(scriptingText=text.name, scriptAutomatic=False, sourceMatch=True,
                      activeAction=False, initialIdentityRotations=len(names), linksWithWeights=len(weights),
                      registeredCallback=True, runScript=True, anglesAbovePointZeroOneRad=sum(a > .01 for a in angles),
                      maxDegrees=math.degrees(max(angles)), keysAdded=False, stopRestoresNeutral=True,
                      maxVertexDisplacementAtSameHeadPoseMeters=diff)

rig, text = open_scene(src / 'Iris-depth.blend')
assert hair.has_hair_keys(rig)
scene = bpy.context.scene
solver = hair.Dynamics(rig)
assert names == solver.names
frames = list(range(scene.frame_start, scene.frame_end + 1))
assert len(frames) == 292
action = rig.animation_data.action
curves = [fc for layer in action.layers for strip in layer.strips for bag in strip.channelbags
          for fc in bag.fcurves if fc.data_path.startswith('pose.bones["Hair.')]
assert len(curves) == 4 * len(names)
assert {(fc.data_path, fc.array_index) for fc in curves} == {
    ('pose.bones["'+k+'"].rotation_quaternion', idx) for k in names for idx in range(4)}
assert all([k.co.x for k in fc.keyframe_points] == frames for fc in curves)
assert all(k.interpolation == 'LINEAR' for fc in curves for k in fc.keyframe_points)
bodies = {}
peak = 0.
length_error = 0.
angle_peak = 0.
mesh_peaks = {}
for frame in frames:
    scene.frame_set(frame)
    transform = solver.transform(rig)
    rotations = []
    for part in solver.links:
        pb = rig.pose.bones[part.name]
        q = pb.rotation_quaternion
        assert all(math.isfinite(v) for v in q)
        rotations.append(tuple(q))
        assert q.angle <= part.max_angle + .0002
        angle_peak = max(angle_peak, q.angle)
        deviation = (pb.tail - (transform @ pb.bone.tail_local)).length
        mesh_peaks[pb.name] = max(mesh_peaks.get(pb.name, 0.), deviation)
        if deviation > peak:
            peak = deviation
            peak_frame = frame
        length_error = max(length_error, abs((pb.tail - pb.head).length - pb.bone.length))
    if frame == frames[0]:
        start_rotations = rotations
    bodies[frame] = {p.name: tuple(v for row in p.matrix for v in row)
                     for p in rig.pose.bones if not p.name.startswith('Hair.')}
assert rotations == start_rotations
assert peak > .005 and min(mesh_peaks.values()) > .0001 and length_error < 1.e-5
report['depth'] = dict(action=action.name, fps=scene.render.fps / scene.render.fps_base,
                       frames=len(frames), quaternionChannels=len(curves), keys=len(curves) * len(frames),
                       allLinear=True, identicalEndpointHairRotations=True, peakFrame=peak_frame,
                       peakTipMeters=peak, maxLengthErrorMeters=length_error,
                       maxDegrees=math.degrees(angle_peak), autoExecution=False)

# Verify that the release bake left the body motion from the original body-only proof intact.
original_path = lab.parent / 'proofs' / 'Iris-depth.blend'
if original_path.exists():
    bpy.ops.wm.open_mainfile(filepath=str(original_path), load_ui=False, use_scripts=False)
    scene = bpy.context.scene
    rig = next(o for o in scene.objects if hair.compatible(o))
    if not hair.has_hair_keys(rig):
        err = 0.
        for f in frames:
            scene.frame_set(f)
            for name, target in bodies[f].items():
                values = [v for row in rig.pose.bones[name].matrix for v in row]
                err = max(err, max(abs(a-b) for a,b in zip(values, target)))
        report['depth']['maxBodyMatrixErrorVsBodyOnlyProof'] = err
        assert err < 1.e-5

assert all(sha256(src / k) == value for k, value in report['sha256'].items())
(lab / 'delivery.json').write_text(json.dumps(report, indent=2))
print(json.dumps(report, indent=2), flush=True)
