"""Reconstruct the exported skin rotations from the binary GLB without a renderer."""
import json, math, struct
import numpy as np

def normalize(q):
    return q/np.linalg.norm(q, axis=-1, keepdims=True)

def rotation(q):
    # The input and output matrices are in the asset's coordinate space.
    x,y,z,w=np.moveaxis(normalize(np.asarray(q,dtype=np.float64)),-1,0)
    return np.stack([
        1-2*(y*y+z*z),2*(x*y-w*z),2*(x*z+w*y),
        2*(x*y+w*z),1-2*(x*x+z*z),2*(y*z-w*x),
        2*(x*z-w*y),2*(y*z+w*x),1-2*(x*x+y*y)
    ],axis=-1).reshape(np.shape(x)+(3,3))

def audit_glb(path, motion, names, fps):
    frames=len(motion)
    blob=path.read_bytes()
    magic,version,length,headerLength,chunk=struct.unpack_from('<4s4I',blob,0)
    assert (magic,version,length,chunk)==(b'glTF',2,len(blob),0x4e4f534a)
    doc=json.loads(blob[20:20+headerLength])
    base=28+headerLength
    anim,=doc['animations']
    skin,=doc['skins']
    nodes=doc['nodes']
    lookup={nodes[i]['name']:i for i in skin['joints']}
    assert all(n in lookup for n in names)
    def read(index):
        acc=doc['accessors'][index];v=doc['bufferViews'][acc['bufferView']]
        assert acc['componentType']==5126 and 'byteStride' not in v and 'sparse' not in acc
        size={'SCALAR':1,'VEC3':3,'VEC4':4,'MAT4':16}[acc['type']]
        offset=base+v.get('byteOffset',0)+acc.get('byteOffset',0)
        return np.frombuffer(blob,dtype='<f',offset=offset,count=size*acc['count']).reshape(-1,size).astype(np.float64)
    ibm=read(skin['inverseBindMatrices']).reshape(-1,4,4).transpose(0,2,1)
    parents={j:i for i,n in enumerate(nodes) for j in n.get('children',[])}
    keys={};blinks={};duration=0
    translations={};scales={}
    for c in anim['channels']:
        target=c['target'];idx=target['node'];key=target['path']
        sam=anim['samplers'][c['sampler']]
        t=read(sam['input'])[:,0]
        duration=max(duration,float(t[-1]))
        if key in ('rotation','weights','scale','translation'):
            out=read(sam['output']).reshape(len(t),-1)
            if len(t)==frames:
                assert np.max(np.abs(t-(1+np.arange(frames))/fps))<.00001
            else:
                assert len(t)<=2 and np.max(np.abs(out[0]-out[-1]))<1e-5,(key,nodes[idx]['name'],len(t))
                out=np.repeat(out[:1],frames,axis=0)
            if key=='rotation':
                keys[idx]=rotation(out)
            elif key=='translation':
                translations[idx]=out
            elif key=='scale':
                scales[idx]=out
            else:
                morphs=doc['meshes'][nodes[idx]['mesh']]['extras']['targetNames']
                for j,m in enumerate(morphs):
                    if 'blink' in m.lower():
                        blinks[m]=max(float(np.max(out[:,j])),blinks.get(m,0))
    assert abs(duration-frames/fps)<.0001
    world={};positions={}
    def matrix(i):
        if i in world:return world[i]
        n=nodes[i]
        if i in keys:rot=keys[i]
        elif 'matrix' in n:rot=np.array(n['matrix']).reshape(4,4).T[:3,:3]
        else:rot=rotation(n.get('rotation',[0,0,0,1]))
        local=rot*np.array(scales.get(i,n.get('scale',[1,1,1])))[...,None,:]
        point=np.array(translations.get(i,n.get('translation',[0,0,0])))
        if i in parents:
            p=parents[i]
            parent=matrix(p)
            world[i]=parent@local
            positions[i]=positions[p]+(parent@point[...,None])[...,0]
        else:
            world[i]=local
            positions[i]=point
        return world[i]
    err=0;positionError=0.
    binds=np.linalg.inv(ibm)
    origins={i:binds[j,:3,3] for j,i in enumerate(skin['joints'])}
    desiredOrientations={lookup[name]:rotation(motion[:,j,:]) for j,name in enumerate(names)}
    desiredPositions={}
    def expected(i):
        if i in desiredPositions:return desiredPositions[i]
        p=parents[i]
        if p not in desiredOrientations:
            assert nodes[i]['name']=='head'
            return origins[i]
        desiredPositions[i]=expected(p)+(desiredOrientations[p]@(origins[i]-origins[p]))
        return desiredPositions[i]
    for j,name in enumerate(names):
        i=lookup[name]
        delta=matrix(i)@ibm[skin['joints'].index(i),:3,:3]
        err=max(err,float(np.max(np.abs(delta-desiredOrientations[i]))))
        positionError=max(positionError,float(np.max(np.linalg.norm(positions[i]-expected(i),axis=-1))))
    assert err<.00015,('Unmatched GLB world rotation',err)
    assert positionError<.0001,('Unmatched GLB position',positionError)
    return dict(verifiedFrames=frames,verifiedBones=len(names),skinJointCount=len(lookup),
        channels=len(anim['channels']),durationToLastSample=duration,blinkPeaks=blinks,
        maxAbsoluteRotationMatrixError=err,maxPositionErrorMeters=positionError)
