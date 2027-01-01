"""Seam-excluded collision screen. Uses evaluated triangles, not source capsules.
Overlaps identify intersecting triangle pairs. Entirely enclosed volumes and
normals, grazing margins or exact contact are outside the test."""
import sys, argparse, time, json, collections, math
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from mathutils.bvhtree import BVHTree
import numpy as np

def build_regions(scene):
    # Rest-space masks exclude known seams and intended internal overlaps.
    regions={}
    for obj in scene.objects:
        if obj.type!='MESH' or obj.parent is None:continue
        key=obj.name[:2]
        s=obj.name[-1]
        filters={}
        if key=='10':
            filters['fingers.'+s]=lambda p:p.y>774
            filters['fore.'+s]=lambda p:575<p.y<776
            filters['elbow.'+s]=lambda p:496<p.y<592
        elif key=='09':
            filters['pants']=lambda p:p.y>694
            filters['knee.R']=lambda p:p.x<504 and p.y>820
            filters['knee.L']=lambda p:p.x>=504 and p.y>820
        elif key=='07':filters['shirt']=lambda p:p.y>372
        elif key=='12':filters['tail']=lambda p:p.z>95 or p.x>681
        elif key=='01':filters['face']=lambda p:True
        elif key in ('04','05'):filters['hair'+key]=lambda p:True
        elif key=='11':filters['shoe.'+s]=lambda p:p.y>1367
        else:continue
        obj.data.calc_loop_triangles()
        points=[author(v.co) for v in obj.data.vertices]
        tris=[tuple(t.vertices) for t in obj.data.loop_triangles]
        for region,fn in filters.items():
            valid={i for i,p in enumerate(points) if fn(p)}
            polys=[tri for tri in tris if all(ii in valid for ii in tri)]
            ids=sorted({i for tri in polys for i in tri})
            mapping={v:i for i,v in enumerate(ids)}
            regions[region]=(obj,ids,[tuple(mapping[i] for i in tri) for tri in polys])
    return regions

def screen(scene,zero=1,stride=1):
    regions=build_regions(scene)
    pairs=[]
    for s in 'RL':
        for arm in ('fingers','fore','elbow'):
            for body in ('shirt','pants','tail','face','hair04','hair05'):
                pairs.append((arm+'.'+s,body))
    for a in ('fingers','fore'):
        for b in ('fingers','fore'):
            pairs.append((a+'.R',b+'.L'))
    pairs.extend([('shoe.L','shoe.R'),('tail','pants'),('tail','shirt'),('knee.R','knee.L')])
    log=collections.defaultdict(list)
    walk=[]
    start=time.monotonic()
    for i in range(0,292,stride):
        scene.frame_set(i+zero)
        dg=bpy.context.evaluated_depsgraph_get()
        trees={}
        arrays={}
        def xyz(region):
            obj,ids,polys=regions[region]
            if obj.name not in arrays:
                eval_obj=obj.evaluated_get(dg)
                points=np.empty((len(eval_obj.data.vertices),3),np.float32)
                eval_obj.data.vertices.foreach_get('co',points.ravel())
                arrays[obj.name]=points
            points=arrays[obj.name][ids]
            return points
        def tree(region):
            if region not in trees:
                points=xyz(region)
                trees[region]=BVHTree.FromPolygons(points.tolist(),regions[region][2],all_triangles=True,epsilon=0.)
            return trees[region]
        boxes={k:(xyz(k).min(axis=0),xyz(k).max(axis=0)) for k in regions}
        lowest=[round(float(boxes['shoe.'+s][0][2])/SCALE,4) for s in 'RL']
        walk.append([i+1]+lowest)
        for left,right in pairs:
            l,r=boxes[left],boxes[right]
            if (l[1]<r[0]).any() or (r[1]<l[0]).any():continue
            contacts=tree(left).overlap(tree(right))
            if contacts:log[left+' / '+right].append([i+1,len(contacts)])
        if i%50==0:
            print('Scan',i+1,'in',round(time.monotonic()-start,2),'seconds',flush=True)
    info={'sampled':len(walk),'zero':zero,'stride':stride,'pairs':len(pairs),'intersections':dict(log),'soleClearancePx':walk,
          'areas':{key:len(val[2]) for key,val in regions.items()},'seconds':time.monotonic()-start}
    print('Summary',[(name,len(v),min(k[0] for k in v),max(k[0] for k in v),max(k[1] for k in v)) for name,v in log.items()])
    print('Sole minima',np.min(np.array(walk)[:,1:],axis=0))
    return info

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--publish',action='store_true')
    p.add_argument('--glb',action='store_true')
    p.add_argument('--stride',type=int,default=1)
    opts=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    base=OUT if opts.publish else PROOFS
    if opts.glb:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.render.fps=24
        bpy.ops.import_scene.gltf(filepath=str(base/'Iris-depth.glb'))
    else:bpy.ops.wm.open_mainfile(filepath=str(base/'Iris-depth.blend'),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    results=screen(scene,1,opts.stride)
    label='collision-glb' if opts.glb else 'collision-blend'
    (base/(label+'.json')).write_text(json.dumps(results,indent=2))

if __name__=='__main__':main()
