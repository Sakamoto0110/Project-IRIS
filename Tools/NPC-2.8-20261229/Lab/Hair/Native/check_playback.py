"""Exercise Blender's actual text operator and the live controller in a body-only clip."""
import bpy
import json
import math
import sys
import time
from pathlib import Path

lab = Path(__file__).resolve().parent
src = lab.parents[2] / 'artifacts' / 'Depth-Hair'
sys.path.insert(0, str(src))
import IrisHair as h
def rig_of(path):
    bpy.ops.wm.open_mainfile(filepath=str(path), load_ui=False, use_scripts=False)
    return next(ob for ob in bpy.context.scene.objects if ob.type=='ARMATURE')

test_file = src / 'Iris-pose.blend'
delivery = test_file.is_file()
rig = rig_of(test_file if delivery else lab.parent / 'proofs' / 'Iris-pose.blend')
assert bpy.app.driver_namespace.get(h._NAMESPACE) is None
script = src / 'IrisHair.py'
if delivery:
    text = bpy.data.texts['IrisHair.py']
    assert not text.use_module
    assert text.as_string().strip() == script.read_text(encoding='utf8').strip()
else:
    text = bpy.data.texts.load(str(script), internal=True)
    text.use_module = False

area = next(a for a in bpy.context.screen.areas if a.type == 'VIEW_3D')
area.type = 'TEXT_EDITOR'
area.spaces.active.text = text
region = next(r for r in area.regions if r.type == 'WINDOW')
for attempt in range(2):
    with bpy.context.temp_override(area=area, region=region):
        assert bpy.ops.text.run_script() == {'FINISHED'}
    assert bpy.app.driver_namespace.get(h._NAMESPACE)
    assert bpy.ops.iris_a09.stop_bob(freeze=False) == {'FINISHED'}
    assert bpy.ops.iris_a09.start_bob() == {'FINISHED'}
print('Text Editor launch and relaunch OK', flush=True)
rig = rig_of(lab.parent / 'proofs' / 'Iris-depth.blend')
scene = bpy.context.scene
assert bpy.app.driver_namespace.get(h._NAMESPACE) is None
assert rig.animation_data.action and not h.has_hair_keys(rig)
h.register()
assert bpy.ops.iris_a09.start_bob() == {'FINISHED'}
runtime = h._live
fps = scene.render.fps / scene.render.fps_base
peak = 0
motion = 0
for frame in range(scene.frame_start, scene.frame_end+1):
    scene.frame_set(frame)
    runtime.last = time.perf_counter()-1./fps
    assert runtime.tick() is not None
    angular = max(rig.pose.bones[k].rotation_quaternion.angle for k in runtime.solver.names)
    if angular > .01:
        motion += 1
    peak = max(peak, angular)
assert peak > .05 and motion > 50 and not h.has_hair_keys(rig)
assert bpy.ops.iris_a09.stop_bob(freeze=False) == {'FINISHED'}
h.unregister()
summary = dict(
    textRunScriptOperator=True, scriptRuns=2, fileSwitch=True, embeddedInPublishedPose=delivery,
    bodyOnlyPlayback=dict(fps=fps, frames=scene.frame_end-scene.frame_start+1,
                          peakDegrees=math.degrees(peak), framesAbovePointZeroOneRadian=motion,
                          hairKeysAdded=False),
    method="Blender background process. Text Editor context override for run_script, frame_set and direct timer callback for simulation."
)
print(summary)
(lab / 'playback.json').write_text(json.dumps(summary, indent=2))
