"""Execute the manual script in a temporary background process, without saving."""
import bpy,sys,time,math,json,statistics
from pathlib import Path
from mathutils import Vector,Quaternion
LAB=Path(__file__).resolve().parent
ROOT=LAB.parents[2]
SRC=ROOT/'artifacts'/'Depth-Hair'
sys.path.insert(0,str(SRC))
import IrisHair as h
proof=LAB.parent/'proofs'/'Iris-pose.blend'
def open_rig(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False,use_scripts=False)
    r=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
    return bpy.context.scene,r

scene,rig=open_rig(proof)
h.register()
print('REGISTERED',len(h.hair_names(rig)),h._find(bpy.context).name)
assert bpy.ops.iris_a09.start_bob()=={'FINISHED'}
assert h._live.name==rig.name and bpy.app.timers.is_registered(h._live.timer)
runtime=h._live
names=runtime.solver.names
head=rig.pose.bones['head']
stored=head.rotation_quaternion.copy()
def tick():
    runtime.last=time.perf_counter()-1/60
    assert runtime.tick() is not None,runtime.note
def maxangle():
    return max(rig.pose.bones[k].rotation_quaternion.angle for k in names)
for _ in range(180):
    tick()
assert maxangle()<.001
def sequence(dt,frames):
    start=runtime.count
    for i in range(frames):
        head.rotation_quaternion=Quaternion((0,1,0),math.radians(29.*math.sin(i*.13)))
        tick()
    return runtime.count-start
assert sequence(1/60,30)>=29
peak_live=maxangle()
print('Moving peak degrees',math.degrees(peak_live))
assert peak_live>.015
head.rotation_quaternion=stored
for _ in range(150):tick()
assert maxangle()<.001
idle=runtime.count
for _ in range(20):tick()
assert runtime.count==idle
bpy.context.window_manager.iris_a09_air=.95
for _ in range(100):tick()
wind=maxangle()
assert wind>.01
assert bpy.ops.iris_a09.stop_bob(freeze=False)=={'FINISHED'}
assert not bpy.app.timers.is_registered(runtime.timer)
assert maxangle()<1e-6
assert bpy.ops.iris_a09.start_bob()=={'FINISHED'}
for _ in range(90):tick()
frozen=maxangle()
assert bpy.ops.iris_a09.stop_bob(freeze=True)=={'FINISHED'}
assert abs(maxangle()-frozen)<1e-6
h.unregister()
h.register()
assert bpy.ops.iris_a09.start_bob()=={'FINISHED'}
h.unregister()
print('Manual start and stop, wake and reset passed')
scene,rig=open_rig(proof)
def run_text():
    data={'__name__':'__main__'}
    body=(SRC/'IrisHair.py').read_text('utf8')
    exec(compile(body,'IrisHair.py','exec'),data)
    return data
m1=run_text();assert m1['_live'].name==rig.name
m2=run_text();assert m2['_live'].name==rig.name and not m1['_live'].name
old=m2['_live'].timer
scene,rig=open_rig(LAB/'tmp'/'baked.blend')
assert not bpy.app.timers.is_registered(old)
m3=run_text();assert not m3['_live'].name
assert h.has_hair_keys(rig)
m3['unregister']()
print('Rerun, file switch and protection of keyed scene passed')

# Controlled simulations at varying render rates and time steps.
scene,rig=open_rig(proof)
rest=h.Dynamics(rig).transform(rig)
from mathutils import Matrix
def matrix(t):
    a=min(1.,max(0.,t/.29))
    y=.37*(1.-math.cos(a*math.pi))
    return Matrix.Translation((0,0,1.64)) @ Matrix.Rotation(y,4,'Z') @ Matrix.Translation((0,0,-1.64)) @ rest
report={}
for fps in [15,24,30,60,120]:
    sim=h.Dynamics(rig)
    cost=[]; peak=0;tip=0.;after=0.;settled=0;first=0;excess=0;inside=0
    for i in range(3*fps+1):
        t=i/fps
        transform=matrix(t)
        now=time.perf_counter_ns()
        ks=sim.step(transform,1/fps)
        cost.append((time.perf_counter_ns()-now)/1e6)
        mx=max(k.angle for k in ks)
        peak=max(peak,mx)
        if t>=.29:
            after=max(mx,after)
        if t>=1.5:
            settled=max(mx,settled)
        for q,part in zip(ks,sim.links):
            excess=max(excess,q.angle-part.max_angle)
            inside=max(inside,-part.offset.dot(part.radial)-part.clearance)
            assert all(math.isfinite(v) for v in q)
    assert inside<.00001 and excess<.0001 and peak>.025 and after>.015 and settled<.001
    report[fps]=dict(peakDegrees=math.degrees(peak),afterStopDegrees=math.degrees(after),
                     residualAfter1_5sDegrees=math.degrees(settled),maxAngleExcess=excess,
                     clearanceExcessMeters=inside,medianMs=statistics.median(cost),
                     p95Ms=sorted(cost)[int(.95*len(cost))])
    print(fps,report[fps])
summary=dict(blender=bpy.app.version_string,links=len(names),
   methodology='In-process Blender, automatic execution disabled. Manually ran script twice and invoked timer callbacks in the background. Solver timings exclude mesh and viewport drawing.',
   phases=['register','operator start','head motion','settle','sleep','wind','restore','freeze','re-register','manual script rerun','file switch','keyed action protection'],
   livePeakDegrees=math.degrees(peak_live),windDegrees=math.degrees(wind),deterministicYaw=report)
(LAB/'live.json').write_text(json.dumps(summary,indent=2))
