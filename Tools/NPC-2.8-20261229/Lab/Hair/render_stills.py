"""Check the baked file in Blender with its actual cel materials and line pass."""
import bpy, sys, json
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path.insert(0,str(here.parent/'Depth'))
import build
root=here.parents[1]/'artifacts'/'Depth-Hair'
bpy.ops.wm.open_mainfile(filepath=str(root/'Iris-depth.blend'),load_ui=False,use_scripts=False)
scene=bpy.context.scene
print('Engine',scene.render.engine,scene.render.use_freestyle,'VSE',hasattr(scene.sequence_editor_create(),'strips'),flush=True)
scene.sequence_editor_clear()
scene.cycles.samples=6
scene.frame_set(1)
for angle in ['beauty','profile','backhair','face']:
    build.render(scene,scene.camera,angle,root/'renders'/(angle+'.png'),768)
