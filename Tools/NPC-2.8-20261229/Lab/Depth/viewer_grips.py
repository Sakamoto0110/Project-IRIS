"""Sample native finger controls in glTF parent space for the local viewer."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from layout import FINGERS
base=OUT if '--publish' in sys.argv else PROOFS
bpy.ops.wm.open_mainfile(filepath=str(base/'Iris-pose.blend'),load_ui=False,use_scripts=False)
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
pb=rig.pose.bones
poses={'Open':dict(Grip=.03,Fan=.69),'Fist':dict(Grip=1,Fan=.05),'Point':dict(Grip=.96,Fan=.05,Index=-.96,Thumb=-.25),
       'V sign':dict(Grip=.98,Fan=1.,Index=-.98,Middle=-.98),'Soft':dict(Grip=.23,Fan=-.08,Thumb=-.18,Index=-.036)}
result={}
def control_values():
    hands={}
    for side in 'RL':
        goal=pb['IK.Hand.'+side]
        hands[side]={'fan':round(goal['Fan'],7)}
        for digit in FINGERS:
            hands[side][digit]=round(unit(goal['Grip']+goal[digit.title()]),7)
    return hands
rest={}
for p in pb:
    if p.name.split('.')[0] in FINGERS:
        q=(p.parent.bone.matrix_local.inverted()@p.bone.matrix_local).to_quaternion().normalized()
        rest[p.name]=[round(k,10) for k in (q.x,q.y,q.z,q.w)]
controls={'frames':[],'rest':rest,'hands':{}}
for label,values in poses.items():
    result[label]={}
    for side in 'RL':
        goal=pb['IK.Hand.'+side]
        for f in ['Grip','Fan']+[k.title() for k in FINGERS]:
            goal[f]=float(values.get(f,0.))
    rig.update_tag();bpy.context.view_layer.update()
    controls['hands'][label]=control_values()
    for side in 'RL':
        for digit in FINGERS:
            for n in range(1,4):
                name=f'{digit}.{n}.{side}'
                p=pb[name]
                q=(p.parent.matrix.inverted()@p.matrix).to_quaternion().normalized()
                result[label][name]=[round(x,9) for x in [q.x,q.y,q.z,q.w]]
(PROOFS/'viewer-grips.json').write_text(json.dumps(result,indent=2))
print('Grips',len(result),len(result['Open']),'joint rotations per pose')
bpy.ops.wm.open_mainfile(filepath=str(base/'Iris-depth.blend'),load_ui=False,use_scripts=False)
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
pb=rig.pose.bones
for frame in range(1,293):
    scene.frame_set(frame)
    entry=control_values()
    gaze=pb['Gaze'].location
    entry['gaze']=[round(gaze[0]/(34*SCALE),7),round(gaze[1]/(23*SCALE),7)]
    controls['frames'].append(entry)
(PROOFS/'viewer-calibration.json').write_text(json.dumps(controls))
