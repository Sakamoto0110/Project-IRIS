"""Compare every joint position and facial weight on reimport with native playback.
The GLB stores positions and rotations. Blender rebuilds bone roll on import,
so compare world-space joint origins rather than arbitrary local rest frames.
"""
import sys, json, hashlib
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from delivery import read_glb
from stress import percentile
import numpy as np

def measure(joints):
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    bones=[rig.pose.bones[k] for k in joints]
    shapes={key.name:key for obj in scene.objects if obj.type=='MESH' and obj.data.shape_keys
            for key in obj.data.shape_keys.key_blocks[1:]}
    names=sorted(shapes)
    assert len(names)==21, names
    loc=[];val=[];q=[]
    for frame in range(1,293):
        scene.frame_set(frame)
        mt=rig.matrix_world
        loc.append([tuple((mt@bone.head)/SCALE) for bone in bones])
        val.append([float(shapes[n].value) for n in names])
        q.append([tuple((mt@bone.matrix).to_quaternion().normalized()) for bone in bones])
    return np.array(loc),np.array(val),names,np.array(q)

def compare(base):
    binary=base/'Iris-depth.glb'
    source=base/'Iris-depth.blend'
    data=read_glb(binary)
    joints=[data['nodes'][i]['name'] for i in data['skins'][0]['joints']]
    assert len(set(joints))==len(joints)==62,joints
    assert len(data['skins'])==1 and len(data['animations'])==1
    external=[buf.get('uri') for t in ['buffers','images'] for buf in data.get(t,[]) if buf.get('uri')]
    assert not external,external
    bpy.ops.wm.open_mainfile(filepath=str(source),load_ui=False,use_scripts=False)
    native,expression,labels,orient=measure(joints)
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.scene.render.fps=24
    assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(binary),import_pack_images=False)
    glb,morph,names,q=measure(joints)
    assert labels==names
    pos=np.linalg.norm(glb-native,axis=2)
    shapes=np.abs(morph-expression)
    rot=np.degrees(2*np.arccos(np.clip(np.abs(np.sum(orient[1:]*orient[:-1],axis=2)),0,1)))
    def max_with_keys(a,keys):
        frame,j=np.unravel_index(a.argmax(),a.shape)
        return {'value':float(a[frame,j]),'frame':int(frame)+1,'name':keys[j]}
    fastest={k:dict(maxDegrees=round(float(rot[:,j].max()),5),frame=int(rot[:,j].argmax())+2)
             for j,k in enumerate(joints)}
    results={
        'source':source.name,'binary':binary.name,
        'sha256':{p.name:hashlib.sha256(p.read_bytes()).hexdigest() for p in (source,binary)},
        'blender':bpy.app.version_string,
        'meshes':len(data['meshes']),'joints':len(joints),'shapeWeights':len(names),
        'clips':len(data['animations']),'channels':len(data['animations'][0]['channels']),
        'animatedWeightChannels':sum(c['target']['path']=='weights' for c in data['animations'][0]['channels']),
        'frames':len(pos),'fps':24,'externalURIs':external,
        'jointOriginsCompared':pos.size,'shapeSamplesCompared':shapes.size,
        'jointErrorPx':percentile(pos),'peakJointError':max_with_keys(pos,joints),
        'morphError':percentile(shapes),'peakShapeError':max_with_keys(shapes,names),
        'jointErrorByNamePx':{k:float(pos[:,i].max()) for i,k in enumerate(joints)},
        'morphErrorByName':{k:float(shapes[:,i].max()) for i,k in enumerate(names)},
        'nativeMaxAngularStep':fastest,
        'passed':bool(np.isfinite(pos).all() and np.isfinite(shapes).all() and pos.max()<.05 and shapes.max()<.001)}
    print('Max joint error in original px:',results['peakJointError'])
    print('Max weight error:',results['peakShapeError'])
    print('Largest frame steps:',sorted(fastest.items(),key=lambda x:-x[1]['maxDegrees'])[:12])
    (base/'roundtrip.json').write_text(json.dumps(results,indent=2))
    assert results['passed'],'Inspect roundtrip.json'

if __name__=='__main__':compare(OUT if '--publish' in sys.argv else PROOFS)
