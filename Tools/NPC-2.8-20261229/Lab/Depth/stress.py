"""Stress native 3D controls after loading the saved file with scripts disabled.
Only modifies the in-memory copy. Never writes back the Blender file."""
import sys, argparse, math as m, random, json, time, hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from motion import place,configure
from layout import *
import numpy as np

def percentile(values):
    return {name:float(np.percentile(values,p)) for name,p in [('min',0),('p50',50),('p95',95),('p99',99),('max',100)]}

def run(base,count,seed):
    start=time.monotonic()
    filename=base/'Iris-depth.blend'
    bpy.ops.wm.open_mainfile(filepath=str(filename),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    pb=rig.pose.bones
    obs=[o for o in scene.objects if o.type=='MESH' and o.parent==rig]
    face=next(o for o in obs if o.name.startswith('02'))
    drivers=[*rig.animation_data.drivers]
    for o in obs:
        if o.data.shape_keys:drivers.extend(o.data.shape_keys.animation_data.drivers)
    def stamp():
        dg=bpy.context.evaluated_depsgraph_get()
        data={}
        for o in obs:
            e=o.evaluated_get(dg)
            coords=np.empty(len(e.data.vertices)*3,np.float32)
            e.data.vertices.foreach_get('co',coords)
            if not np.isfinite(coords).all():raise ArithmeticError(o.name)
            data[o.name]=coords.reshape((-1,3))
        return data
    def assert_valid():
        invalid=[fc.data_path for fc in drivers if not fc.driver.is_valid]
        if invalid:raise RuntimeError(('broken drivers',invalid))
        for item in rig.pose.bones:
            if not all(m.isfinite(t) for row in item.matrix for t in row):raise ArithmeticError(item.name)
    scene.frame_set(1)
    assert_valid()
    # Compare a random-access playback pass to the same frames sampled sequentially.
    markers=[int(marker.frame) for marker in scene.timeline_markers]
    samples={}
    for i in markers:
        scene.frame_set(i);coordinates=stamp()
        samples[i]={k:v[::61,:] for k,v in coordinates.items()}
    rng=random.Random(seed)
    differences=[]
    test=markers[:];rng.shuffle(test)
    for i in test:
        scene.frame_set(i);coords=stamp()
        differences.append(max(float(np.max(np.abs(v[::61,:]-samples[i][k])))/SCALE for k,v in coords.items()))
    scene.frame_set(1);rig.animation_data.action=None
    configure(rig,'Neutral')
    bpy.context.view_layer.update()
    # Signed grip offsets independently cancel or reinforce a hand grip.
    digits={'samples':0,'maxRotationErrorRadians':0.,'maxInactiveHandShiftPx':0.}
    for side in 'RL':
        ctrl=pb['IK.Hand.'+side]
        other='L' if side=='R' else 'R'
        reference=[pb[f'{k}.3.{other}'].tail.copy() for k in FINGERS]
        ctrl['Fan']=0.
        for pattern in range(32):
            for grip in (0.,1.):
                ctrl['Grip']=grip
                for i,f in enumerate(FINGERS):ctrl[f.title()]=float(bool(pattern&(1<<i)))-grip
                rig.update_tag();bpy.context.view_layer.update()
                digits['samples']+=1
                for i,f in enumerate(FINGERS[:4]):
                    target=m.radians(76) if pattern&(1<<i) else 0.
                    err=abs(pb[f+'.1.'+side].rotation_euler.x-target)
                    digits['maxRotationErrorRadians']=max(digits['maxRotationErrorRadians'],err)
                for i,f in enumerate(FINGERS):
                    err=(pb[f'{f}.3.{other}'].tail-reference[i]).length/SCALE
                    digits['maxInactiveHandShiftPx']=max(digits['maxInactiveHandShiftPx'],err)
                assert_valid()
        configure(rig,'Neutral');rig.update_tag();bpy.context.view_layer.update()
    # IK samples are reachable in an annulus except for the deliberately
    # unreachable outer 20 percent of test cases. A pole stays off-axis.
    reachable=[];far=[];in_body=[];lengths=[];driver_err=[];clip=[];fr_errors=[]
    pregs={};ex=[];maximum=0
    for s,side in SIDES:
        for limb,label,a,b,pole,nodes in [('Arm','Hand','upper','fore','Elbow',ARM[side]),('Leg','Foot','thigh','calf','Knee',LEG[side])]:
            name=f'IK.{label}.{side}'
            pregs[name]=(side,limb,pb[a+'.'+side],pb[b+'.'+side],pb['Pole.'+pole+'.'+side],nodes)
    for i in range(count):
        expected={}
        for j,(name,(side,limb,a,b,pole,nodes)) in enumerate(pregs.items()):
            hand=limb=='Arm'
            signed=-1 if side=='R' else 1
            reach=(a.bone.length+b.bone.length)/SCALE
            theta=rng.uniform(-1.1,1.2) if hand else rng.uniform(-.72,.54)
            phi=rng.uniform(-.66,1.46) if hand else rng.uniform(-.23,.58)
            direction=V((signed*m.sin(phi)*m.cos(theta),m.cos(phi)*m.cos(theta),m.sin(theta)))
            category=(i+j)%10
            if category in [0,1]:radius=reach*rng.uniform(1.02,1.42)
            elif category==2:radius=reach*.999
            else:radius=reach*rng.uniform(.43 if hand else .57,.992)
            anchor=V(nodes[0]);dest=anchor+direction*radius
            pole_point=anchor+direction*reach*.4+V((signed*129,16,248 if hand else -248))
            if abs((pole_point-anchor).normalized().dot(direction))>.99:
                pole_point=anchor+direction*reach*.6+V((310,0,0))
            place(pb[name],dest);place(pole,pole_point)
            expected[name]=(dest,radius,reach)
            if hand:
                pb[name]['Grip']=rng.random()
                pb[name]['Fan']=rng.uniform(-.5,1.)
                for f in FINGERS:pb[name][f.title()]=rng.uniform(-1,1)
        for k in ['Blink.R','Blink.L','Smile','Open','Frown','Tense','Round']:
            pb['FACE'][k]=rng.random()
        for k in ['Brow.R','Brow.L']:pb['FACE'][k]=rng.uniform(-1,1)
        pb['Gaze'].location=(rng.uniform(-46,46)*SCALE,rng.uniform(-32,32)*SCALE,0)
        rig.update_tag();bpy.context.view_layer.update()
        assert_valid()
        for name,(dest,radius,reach) in expected.items():
            _,_,a,b,_,_=pregs[name]
            actual=author(b.tail)
            e=(actual-dest).length
            if radius<=reach:reachable.append(e)
            else:far.append(abs(e-(radius-reach)))
            lengths.extend([abs(bone.vector.length-bone.bone.length)/SCALE for bone in (a,b)])
            in_body.append(max(0,(actual-author(a.head)).length-reach))
            if abs(e-max(0,radius-reach))>1 and len(ex)<12:ex.append([i,name,e,max(0,radius-reach)])
        k=face.data.shape_keys.key_blocks
        for prop in ('Blink.R','Blink.L','Smile','Open'):
            driver_err.append(abs(k[prop].value-pb['FACE'][prop]))
        for channel in k[1:]:clip.append(max(0,-channel.value,channel.value-1))
        if i%32==0:stamp()
        if i%500==0:print('3D stress',i,'/',count,round(time.monotonic()-start,1),flush=True)
    # FK switch turns off the IK and angle lock constraints independently.
    configure(rig,'Neutral')
    switch={}
    for name,(side,limb,a,b,pole,nodes) in pregs.items():
        pb[name]['IK']=0.
        before=pb[name].location.copy()
        pb[name].location+=V((.19,.23,-.2))
        rig.update_tag();bpy.context.view_layer.update()
        residual=(b.tail-b.bone.tail_local).length/SCALE
        switch[name]=dict(disabledInfluence=b.constraints[0].influence,restResidualPx=residual)
        pb[name].location=before;pb[name]['IK']=1.
    rig.update_tag();bpy.context.view_layer.update();assert_valid()
    results={'seed':seed,'native':filename.name,'authority':'A09 original-pixel units','blender':bpy.app.version_string,
             'sha256':hashlib.sha256(filename.read_bytes()).hexdigest(),'elapsedSeconds':time.monotonic()-start,
             'autoExecute':bpy.context.preferences.filepaths.use_scripts_auto_execute,
             'bones':len(pb),'deformBones':sum(1 for b in rig.data.bones if b.use_deform),
             'drivers':len(drivers),'simpleDrivers':sum(d.driver.is_simple_expression for d in drivers),
             'faceMorphs':len(face.data.shape_keys.key_blocks)-1,'markerReplay':len(markers),
             'markerPositionDeltaPx':percentile(differences),'fingerOffsets':digits,
             'rounds':count,'effectors':len(reachable)+len(far),'reachable':len(reachable),'outside':len(far),
             'reachErrorPx':percentile(reachable),'outsideClampErrorPx':percentile(far),
             'segmentLengthErrorPx':percentile(lengths),'maxReachOvershootPx':max(in_body),
             'maxMorphError':max(driver_err),'maxMorphLimitViolation':max(clip),'fk':switch,
             'largestErrorExamples':ex}
    results['passed']=(max(differences)<.1 and digits['maxRotationErrorRadians']<.0001 and digits['maxInactiveHandShiftPx']<.01
       and max(reachable)<1.0 and max(far)<1.0 and max(lengths)<.05 and max(driver_err)<.0001 and max(clip)<.0001
       and all(v['restResidualPx']<.1 and v['disabledInfluence']<.0001 for v in switch.values()))
    (base/'stress.json').write_text(json.dumps(results,indent=2))
    print(json.dumps(results,indent=2))
    if not results['passed']:raise AssertionError('See stress.json')

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--publish',action='store_true')
    p.add_argument('--count',default=128,type=int)
    p.add_argument('--seed',default=20261229,type=int)
    a=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    run(OUT if a.publish else PROOFS,a.count,a.seed)
