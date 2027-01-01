"""Verify dynamic keys, transforms, limits and playback without running any text."""
import bpy,sys,time,math,json,hashlib
from pathlib import Path
from mathutils import Vector,Quaternion
LAB=Path(__file__).resolve().parent
ROOT=LAB.parents[2]
SRC=ROOT/'artifacts'/'Depth-Hair'
sys.path.insert(0,str(SRC))
import IrisHair as h
proof=LAB.parent/'proofs'/'Iris-depth.blend'
def open_rig(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    r=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    return bpy.context.scene,r
def body(scene,rig):
    output=[]
    for frame in range(scene.frame_start,scene.frame_end+1):
        scene.frame_set(frame)
        output.append([tuple(v for row in p.matrix for v in row) for p in rig.pose.bones if not p.name.startswith('Hair.')])
    return output
def error(a,b):
    return max(abs(x-y) for p,q in zip(a,b) for u,v in zip(p,q) for x,y in zip(u,v))
scene,rig=open_rig(proof)
print("Loaded",proof,len(rig.pose.bones),flush=True)
before=body(scene,rig)
t=time.perf_counter()
res=h.bake(scene,rig)
print('Elapsed',time.perf_counter()-t,flush=True)
bpy.context.preferences.filepaths.save_version=0
saved=LAB/'tmp'/'baked.blend'
bpy.ops.wm.save_as_mainfile(filepath=str(saved))
scene,rig=open_rig(saved)
after=body(scene,rig)
body_error=error(before,after)
solver=h.Dynamics(rig)
centers={};peak=0.;maxlen=0.;peak_frame=0;peaka=0;worse=0
first=None
per={name:0. for name in solver.names}
keys=0
for layer in rig.animation_data.action.layers:
    for strip in layer.strips:
        for bag in strip.channelbags:
            for fc in bag.fcurves:
                if fc.data_path.startswith('pose.bones["Hair.'):
                    keys+=len(fc.keyframe_points)
for f in range(scene.frame_start,scene.frame_end+1):
    scene.frame_set(f)
    transform=solver.transform(rig)
    qlist=[]
    for p in solver.links:
        pb=rig.pose.bones[p.name]
        angle=pb.rotation_quaternion.angle
        qlist.append(tuple(pb.rotation_quaternion))
        drift=(pb.tail-(transform@pb.bone.tail_local)).length
        maxlen=max(maxlen,abs((pb.tail-pb.head).length-pb.bone.length))
        if drift>peak:
            peak=drift;peak_frame=f
        peaka=max(peaka,angle)
        per[p.name]=max(per[p.name],drift)
        worse=max(worse,angle-p.max_angle)
    if f==1:first=qlist
end=max(abs(a-b) for u,v in zip(qlist,first) for a,b in zip(u,v))
res.update(bodyMatrixError=body_error,peakTipMeters=peak,peakFrame=peak_frame,
           linkLengthErrorMeters=maxlen,maxAngleDegrees=math.degrees(peaka),angleExcess=math.degrees(worse),
           loopSeamError=end,minPeakMeters=min(per.values()),quaternionChannels=len(solver.links)*4,
           keys=keys,commandsUsed='bake, save, reopen with scripts disabled, measure all frames')
print('RESULT',res,flush=True)
assert keys==len(solver.links)*4*292 and body_error<1e-5 and end<1e-5
assert peak>.003 and maxlen<1e-5 and worse<.0002 and min(per.values())>.0001
(LAB/'bake.json').write_text(json.dumps(res,indent=2))
