from pathlib import Path
import sys
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from motion import place
bpy.ops.wm.open_mainfile(filepath=str(PROOFS/'Iris-depth.blend'),load_ui=False,use_scripts=False)
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
pb=rig.pose.bones
for f in (1,148,160,172,184,219,231):
    scene.frame_set(f)
    print('Pose',f,'knees at',*[tuple(round(x,2) for x in author(pb['calf.'+s].head)) for s in 'RL'])
    for side in 'RL':
        p=pb['Pole.Knee.'+side]
        saved=p.location.copy()
        v=author(p.bone.head_local)
        values=[]
        for x in (30,140,220,300,380,480,550,630,710,790,880,980):
            place(p,(x,v.y,v.z))
            rig.update_tag();bpy.context.view_layer.update()
            values.append((x,round(author(pb['calf.'+side].head).x)))
        print(side,values)
        p.location=saved;rig.update_tag();bpy.context.view_layer.update()
