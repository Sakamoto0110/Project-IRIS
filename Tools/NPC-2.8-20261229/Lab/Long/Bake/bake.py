"""Bake per-joint world-space motion into the long Iris armature.

Usage from the experiment root
  pwsh -NoProfile -File Lab/Long/Bake/run.ps1
  pwsh -NoProfile -File Lab/Long/Bake/run.ps1 -Smoke
"""
import bpy,sys,math,json,time,hashlib
from pathlib import Path
import numpy as np

HERE=Path(__file__).resolve().parent
LAB=HERE.parents[1]
ROOT=LAB.parent
PUB=ROOT/'artifacts'/'Depth-Long'
sys.path[:0]=[str(HERE),str(LAB/'Depth')]
from audit import normalize, rotation, audit_glb
import delivery

def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()

def select_rig():
    obj,=[o for o in bpy.context.scene.objects if o.type=='ARMATURE']
    assert np.max(np.abs(np.array(obj.matrix_world)-np.eye(4)))<1e-5
    bpy.context.view_layer.objects.active=obj
    return obj

def mul(a,b):
    v,w=a[...,:3],a[...,3:]
    u,s=b[...,:3],b[...,3:]
    return np.concatenate((v*s+u*w+np.cross(v,u),s*w-np.sum(v*u,axis=-1,keepdims=True)),axis=-1)

def inv(a):
    return a*np.array([-1.,-1.,-1.,1.])

def rest(rig,name):
    q=rig.data.bones[name].matrix_local.to_quaternion()
    return np.array([q.x,q.y,q.z,q.w],dtype=np.float64)

def basis(rig,names,data):
    # glTF Y-up to Blender Z-up, vectors only. The scalar component is invariant.
    delta=data[:,:,[0,2,1,3]]*np.array([1.,-1.,1.,1.])
    identity=np.zeros((len(data),1,4));identity[:,:,3]=1.
    parents=[]
    for n in names:
        p=rig.data.bones[n].parent
        if n!='head':assert p and p.name in names,(n,p)
        parents.append(names.index(p.name) if p and p.name in names else len(names))
    pd=np.concatenate([delta,identity],axis=1)[:,parents,:]
    bind=np.stack([rest(rig,k) for k in names])
    result=normalize(mul(inv(bind),mul(inv(pd),mul(delta,bind))))
    return result,delta,bind

def continuous(q):
    dots=np.sum(q[1:]*q[:-1],axis=-1)
    out=q.copy()
    out[1:]*=np.cumprod(np.where(dots<0,-1,1),axis=0)[...,None]
    return out

def key(rig,scene,names,local,fps):
    assert not (rig.animation_data and rig.animation_data.action),'Expected an unkeyed pose file'
    n=len(local)
    scene.frame_start=1;scene.frame_end=n
    scene.use_preview_range=False
    scene.render.fps=fps;scene.render.fps_base=1.
    scene.timeline_markers.clear()
    action=bpy.data.actions.new('Iris | Wind and head turns')
    slot=action.slots.new(id_type='OBJECT',name=rig.name)
    rig.animation_data_create().action=action
    rig.animation_data.action_slot=slot
    bag=action.layers.new('Motion').strips.new(type='KEYFRAME').channelbag(slot,ensure=True)
    xy=np.empty((n,2),dtype=np.float32)
    xy[:,0]=np.arange(1,n+1)
    linear=bpy.types.Keyframe.bl_rna.properties['interpolation'].enum_items['LINEAR'].value
    interp=np.full(n,linear,dtype=np.int32)
    def curve(path,index,values):
        fc=bag.fcurves.new(data_path=path,index=index)
        fc.keyframe_points.add(n)
        xy[:,1]=values
        fc.keyframe_points.foreach_set('co',xy.ravel())
        fc.keyframe_points.foreach_set('interpolation',interp)
        fc.update()
    def insert_quat(name,values):
        bone=rig.pose.bones[name];bone.rotation_mode='QUATERNION'
        path=bone.path_from_id('rotation_quaternion')
        for i,j in enumerate((3,0,1,2)):
            curve(path,i,values[:,j])
    aligned=continuous(local)
    for j,name in enumerate(names):
        insert_quat(name,aligned[:,j,:])
    # Short asymmetric eye closure and return. Ear movement inherits head yaw.
    t=np.arange(n)/fps
    for side,sign in [('R',-1),('L',1)]:
        blink=np.zeros(n)
        for when in ([0.54] if n<100 else [1.13,4.37,7.79,10.37,12.98,16.15,19.76,22.1,25.89,28.35]):
            blink=np.maximum(blink,np.interp(t,when+np.array([-.087,-.01,.03,.087,.19]),[0,1,1,.31,0]))
        face=rig.pose.bones['FACE']
        curve(face.path_from_id()+'["Blink.'+side+'"]',0,blink)
        angle=np.zeros(n)
        for when,amount in [(0.45,2.5),(3.91,3.6),(8.34,2.3),(14.25,4.5),(20.08,3.0),(26.15,3.5)]:
            offset=t-when-.034*sign
            angle+=np.interp(offset,[-.16,-.03,0,.09,.164,.35],[0,.78,1,-.27,-.09,0])*amount*sign
        a=np.deg2rad(angle*.5)
        q=np.zeros((n,4));q[:,1]=np.sin(a);q[:,3]=np.cos(a)
        ear='ear.'+side
        b=rest(rig,ear)
        insert_quat(ear,mul(inv(b),mul(q,b)))
    rig.update_tag()
    scene.frame_set(1)
    bpy.context.view_layer.update()
    return len(bag.fcurves)

def audit_native(scene,rig,names,delta,bind):
    # Evaluate actual Blender matrices on sampled frames. The exported GLB
    # audit separately reconstructs world transforms on every single frame.
    frame_ids=sorted(set([0,len(delta)-1,*range(0,len(delta),21)]))
    error=0.
    for f in frame_ids:
        scene.frame_set(f+1)
        actual=np.stack([np.asarray(rig.pose.bones[k].matrix)[:3,:3] for k in names])
        desired=rotation(mul(delta[f],bind))
        error=max(error,float(np.max(np.abs(actual-desired))))
    scene.frame_set(1)
    assert error<.00015,('Unexpected native world rotation',error)
    return dict(frames=len(delta),fps=scene.render.fps,bones=len(names),sampledFrames=len(frame_ids),maxAbsoluteRotationMatrixError=error)

def run():
    start=time.perf_counter()
    smoke='--smoke' in sys.argv
    dest=HERE/'tmp' if smoke else PUB
    dest.mkdir(exist_ok=True)
    source=PUB/'Iris-long-pose.blend'
    target=dest/'Iris-long.blend';export=dest/'Iris-long.glb'
    assert source.resolve()!=target.resolve()
    input_path=HERE.parent/'motion.json'
    source_hash=sha(source)
    bpy.ops.wm.open_mainfile(filepath=str(source),use_scripts=False)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    rig=select_rig()
    if smoke:
        n=900;fps=30
        names=['head']+[b.name for b in rig.data.bones if b.name.startswith(('Hair.','Long.'))]
        data=np.zeros((n,len(names),4))
        angle=np.sin(np.linspace(0,12*np.pi,n)[:,None]+np.arange(len(names))[None,:]*.014)*.28
        data[:,:,1]=np.sin(angle);data[:,:,3]=np.cos(angle)
        data[:,:,0]=.16*np.cos(3.2*angle)
        data[:,:,2]=.17*np.sin(2.3*angle)
        data=normalize(data)
        motion_hash='smoke'
    else:
        motion_hash=sha(input_path)
        obj=json.loads(input_path.read_text(encoding='utf-8-sig'))
        n=obj['frames'];fps=obj['fps'];names=obj['bones']
        data=np.array(obj['data'],dtype=np.float64)
        assert n==900 and fps==30 and data.shape==(n,len(names),4)
        assert len(set(names))==len(names) and 'head' in names
        assert np.isfinite(data).all() and np.max(np.abs(np.linalg.norm(data,axis=2)-1))<.001
        data=normalize(data)
    local,delta,bind=basis(rig,names,data)
    count=key(rig,scene,names,local,fps)
    print('Curves ready',count,'Time',round(time.perf_counter()-start,2),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(target),compress=True)
    bpy.ops.wm.open_mainfile(filepath=str(target),use_scripts=False)
    scene=bpy.context.scene;rig=select_rig()
    native=audit_native(scene,rig,names,delta,bind)
    print('Native verification',native,flush=True)
    delivery.export_glb(scene,rig,export)
    gltf=audit_glb(export,data,names,fps)
    assert len(gltf['blinkPeaks'])>=2 and min(gltf['blinkPeaks'].values())>.95
    assert sha(source)==source_hash
    if not smoke:assert sha(input_path)==motion_hash
    seconds=round(time.perf_counter()-start,3)
    checks=dict(sha256={source.name:source_hash,target.name:sha(target),export.name:sha(export),'motion.json':motion_hash},
        changes='Head and guide rotations from provided world-space motion. Added ear twitches and blink controllers.',
        curves=count,native=native,glb=gltf,elapsedSeconds=seconds,blender=bpy.app.version_string)
    (HERE/('smoke.json' if smoke else 'checks.json')).write_text(json.dumps(checks,indent=2))
    print('Audits passed',native,gltf,'in',seconds,flush=True)

if __name__=='__main__':run()
