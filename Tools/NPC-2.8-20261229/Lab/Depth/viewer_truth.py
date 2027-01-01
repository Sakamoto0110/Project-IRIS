"""World-space reference for an independent local JavaScript skinning check."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Iris-depth.blend'),load_ui=False,use_scripts=False)
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
names=[b.name for b in rig.data.bones if b.use_deform]
morphs={k.name:k for obj in scene.objects if obj.type=='MESH' and obj.data.shape_keys for k in obj.data.shape_keys.key_blocks[1:]}
samples=[]
for f in range(1,293):
    scene.frame_set(f)
    points=[]
    for name in names:
        v=rig.matrix_world@rig.pose.bones[name].head
        points.append([v.x,v.z,-v.y])
    samples.append([points,[k.value for k in morphs.values()]])
(PROOFS/'truth.json').write_text(json.dumps({'joints':names,'morphs':list(morphs.keys()),'frames':samples}))
print('Reference samples',len(samples),len(names),len(morphs))
