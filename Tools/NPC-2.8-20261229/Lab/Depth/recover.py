"""Fit a browser-exported Iris pose back onto the editable native control rig.
Requires the original unkeyed local Iris-pose.blend and a static viewer GLB.
No exported mesh or script is executed. The pose is read from the GLB's JSON.
"""
import sys,json,argparse,re,datetime,statistics
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from layout import FINGERS,SIDES
from delivery import read_glb
from mathutils import Matrix,Quaternion

def read_pose(src):
    return pose_data(read_glb(src))

def pose_data(data):
    if data.get('asset',{}).get('generator')!='Iris A09 · local pose studio':
        raise ValueError('Choose a static GLB saved from this Iris viewer.')
    if len(data.get('nodes',[]))!=79 or data.get('animations') or len(data.get('skins',[]))!=1 or len(data['skins'][0]['joints'])!=62:
        raise ValueError('Unexpected joint hierarchy.')
    poses={};morphs={};visited=set()
    def walk(i,parent):
        if i in visited:raise ValueError('Duplicate joint link')
        visited.add(i)
        n=data['nodes'][i]
        mat=n.get('matrix')
        if mat is not None:
            if len(mat)!=16 or any(not m.isfinite(x) or abs(x)>20 for x in mat):raise ValueError('Invalid transform')
            local=Matrix([mat[i:i+4] for i in range(0,16,4)]).transposed()
        else:local=Matrix.Identity(4)
        world=parent@local
        if i in data['skins'][0]['joints']:poses[n['name']]=world
        if n.get('weights'):
            labels=data['meshes'][n['mesh']]['extras']['targetNames']
            morphs.update({key:float(v) for key,v in zip(labels,n['weights'])})
        for child in n.get('children',[]):walk(child,world)
    walk(data['scenes'][0]['nodes'][0],Matrix.Rotation(PI/2,4,'X'))
    if len(poses)!=62 or len(morphs)!=21:raise ValueError('Incomplete pose')
    if not all(0<=v<=1 for v in morphs.values()):raise ValueError('Morph outside range')
    return poses,morphs

def refresh(rig):
    rig.update_tag();bpy.context.view_layer.update()

def move(goal,point):
    goal.location=goal.bone.matrix_local.to_3x3().inverted()@(point-goal.bone.head_local)

def fit_body(rig,target):
    pb=rig.pose.bones
    ordered=['pelvis','spine','chest','neck','head','clavicle.R','clavicle.L','ear.R','ear.L']
    ordered += [f'tail.{i:02d}' for i in range(1,10)]
    for name in ordered:
        p=pb[name];p.matrix=target[name]
        p.scale=(1,1,1)
        refresh(rig)
    for s,side in SIDES:
        for label,dist in [('Hand','hand'),('Foot','foot')]:
            goal=pb[f'IK.{label}.{side}']
            goal.matrix=target[dist+'.'+side]
            goal.scale=(1,1,1)
    refresh(rig)
    fits={}
    for s,side in SIDES:
        for root,mid,goal,label in [('upper','fore','hand','Elbow'),('thigh','calf','foot','Knee')]:
            a,b,c=[target[name+'.'+side].translation.copy() for name in (root,mid,goal)]
            axis=(c-a).normalized()
            anchor=a+axis*(b-a).dot(axis)
            direction=(b-anchor).normalized()
            if direction.length<.1:
                direction=axis.orthogonal().normalized()
            pole=pb[f'Pole.{label}.{side}']
            middle=pb[mid+'.'+side]
            def fit(delta):
                move(pole,anchor+(Quaternion(axis,delta)@direction)*((b-anchor).length+.25))
                refresh(rig)
                return (middle.head-b).length/SCALE
            err0=fit(0)
            local=middle.head-a;current=(local-axis*axis.dot(local)).normalized()
            angle=m.atan2(axis.dot(current.cross(direction)),current.dot(direction))
            errors=[(err0,0),(fit(angle),angle),(fit(-angle),-angle)]
            error,theta=min(errors)
            fit(theta)
            # Correct any small residual roll difference in the actual solve.
            for _ in range(2):
                local=middle.head-a;current=(local-axis*axis.dot(local)).normalized()
                correction=m.atan2(axis.dot(current.cross(direction)),current.dot(direction))
                if abs(correction)<1e-6:break
                choices=[(error,theta)]
                for ang in [theta+correction,theta-correction]:choices.append((fit(ang),ang))
                error,theta=min(choices);fit(theta)
            fits[pole.name]={'positionErrorPx':error,'poleRotationDegrees':m.degrees(theta)}
        tip=pb['toes.'+side];tip.matrix=target[tip.name];tip.scale=(1,1,1)
        refresh(rig)
    return fits

def fit_digits(rig,poses):
    pb=rig.pose.bones
    for _,side in SIDES:
        ctrl=pb['IK.Hand.'+side]
        ctrl['Grip']=1.;ctrl['Fan']=0.
        for key in FINGERS:ctrl[key.title()]=0.
    refresh(rig)
    def local_delta(key):
        p=pb[key];par=p.parent
        rest=par.bone.matrix_local.to_quaternion().inverted()@p.bone.matrix_local.to_quaternion()
        local=poses[par.name].to_quaternion().inverted()@poses[key].to_quaternion()
        return (rest.inverted()@local).normalized()
    values={}
    for s,side in SIDES:
        ctrl=pb['IK.Hand.'+side]
        curls={};spread=[]
        for i,digit in enumerate(FINGERS[:4]):
            angles=[]
            for j,amp in enumerate((76,91,66),1):
                q=local_delta(f'{digit}.{j}.{side}')
                e=q.to_euler('XYZ')
                angles.append(unit(e.x/m.radians(amp)))
                if j==1:raw=e.z
            curl=sum(angles)/3
            curls[digit.title()]=curl
            span=m.radians((15,1,-9,-20)[i])*s*(1-.8*curl)
            spread.append((span,raw))
        # The opposable thumb follows a normalized linear quaternion arc.
        inferred=[]
        for j in (1,2,3):
            name=f'thumb.{j}.{side}'
            ref=pb[name].rotation_quaternion.normalized()
            desired=local_delta(name)
            if ref.w<0:ref.negate()
            if desired.w<0:desired.negate()
            sa=V(ref[1:]).length;sb=V(desired[1:]).dot(V(ref[1:]).normalized())
            den=sa*desired.w+sb*(1-ref.w)
            if abs(den)>1e-5:inferred.append(unit(sb/den))
        curls['Thumb']=statistics.median(inferred) if inferred else 0.
        grip=statistics.median(curls.values())
        ctrl['Grip']=float(grip)
        ctrl['Fan']=float(unit(sum(a*b for a,b in spread)/sum(a*a for a,b in spread),-1,1))
        for key,curl in curls.items():ctrl[key]=float(curl-grip)
        values[side]={'grip':ctrl['Grip'],'fan':ctrl['Fan'],'curl':curls}
    refresh(rig)
    return values

def fit_face(rig,shapes):
    p=rig.pose.bones['FACE']
    p['Smile']=shapes['Smile'];p['Frown']=shapes['Sad'];p['Round']=shapes['Round'];p['Open']=shapes['Open']
    p['Tense']=(shapes['BrowTense.R']+shapes['BrowTense.L'])/2
    gaze=V((0,0));total=0
    for side in ('.R','.L'):
        p['Brow'+side]=shapes['BrowUp'+side]-shapes['BrowDown'+side]
        blink=shapes['Blink'+side];p['Blink'+side]=blink
        value=V((shapes['LookLeft'+side]-shapes['LookRight'+side],shapes['LookUp'+side]-shapes['LookDown'+side]))
        weight=1-blink
        gaze+=value*weight
        total+=weight*weight
    if total>1e-6:gaze/=total
    rig.pose.bones['Gaze'].location=(unit(gaze.x,-1,1)*34*SCALE,unit(gaze.y,-1,1)*23*SCALE,0)
    refresh(rig)

def report(rig,poses,morphs,verbose=True):
    ends={};angles={}
    for p in rig.pose.bones:
        if p.name not in poses:continue
        target=poses[p.name]
        ends[p.name]=(p.head-target.translation).length/SCALE
        q=target.to_quaternion().rotation_difference(p.matrix.to_quaternion())
        angles[p.name]=m.degrees(2*m.atan2(V(q[1:]).length,abs(q.w)))
    actual={k.name:k.value for o in bpy.context.scene.objects if o.type=='MESH' and o.data.shape_keys
            for k in o.data.shape_keys.key_blocks[1:]}
    strokes={k:abs(morphs[k]-v) for k,v in actual.items()}
    goals={k:ends[k] for k in ('hand.R','hand.L','foot.R','foot.L')}
    stats={'maxJointErrorPx':max(ends.values()),'maxTargetErrorPx':max(goals.values()),
          'maxRotationErrorDegrees':max(angles.values()),'maxWeightError':max(strokes.values())}
    if verbose:
        print('Pose diagnostics',stats)
        print('Largest position errors',sorted(ends.items(),key=lambda i:-i[1])[:6])
        print('Largest angular errors',sorted(angles.items(),key=lambda i:-i[1])[:6])
    return {'summary':stats,'targets':goals,'jointOriginsPx':ends,'angleDegrees':angles,'weights':strokes}

def run(opts):
    poses,morphs=read_pose(opts.input)
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    label=re.sub(r'[^A-Za-z0-9_-]+','-',opts.input.stem)[:56]
    folder=PROOFS/'recovery' if opts.proof else OUT/'exports'/(stamp+'-'+label)
    folder.mkdir(parents=True,exist_ok=opts.proof)
    bpy.ops.wm.open_mainfile(filepath=str(OUT/'Iris-pose.blend'),load_ui=True,use_scripts=False)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    if set(poses)!={p.name for p in rig.pose.bones if p.bone.use_deform}:raise ValueError('Unexpected bone names')
    jointFit=fit_body(rig,poses)
    digits=fit_digits(rig,poses)
    fit_face(rig,morphs)
    result={'input':opts.input.name,'blender':bpy.app.version_string,'bendPlanes':jointFit,'digits':digits,'fit':report(rig,poses,morphs)}
    if opts.save:
        outfile=folder/'Iris-editable.blend'
        bpy.ops.wm.save_as_mainfile(filepath=str(outfile),compress=True)
        bpy.ops.wm.open_mainfile(filepath=str(outfile),load_ui=False,use_scripts=False)
        rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
        result['reopen']=report(rig,poses,morphs)
    if opts.preview:
        import build
        scene=bpy.context.scene
        build.render(scene,scene.camera,'front',folder/'front.png',opts.preview)
    (folder/'recovery.json').write_text(json.dumps(result,indent=2))
    print('Output',folder)

if __name__=='__main__':
    args=argparse.ArgumentParser()
    args.add_argument('--input',type=Path,required=True)
    args.add_argument('--proof',action='store_true')
    args.add_argument('--save',action='store_true')
    args.add_argument('--preview',type=int,default=0)
    run(args.parse_args(sys.argv[sys.argv.index('--')+1:]))
