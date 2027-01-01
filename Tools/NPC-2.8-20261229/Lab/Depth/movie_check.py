"""Verify the two synchronized panels do not obscure each other in the native scene."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from movie import *
import numpy as np
root=OUT if '--publish' in sys.argv else PROOFS
bpy.ops.wm.open_mainfile(filepath=str(root/'Iris-depth.blend'),load_ui=False,use_scripts=False)
scene=bpy.context.scene
rig,inst=stage(scene,900)
items=[o for o in scene.objects if o.type=='MESH' and o.parent==rig]
results=[]
for f in range(1,293):
    scene.frame_set(f)
    dg=bpy.context.evaluated_depsgraph_get()
    matrix=np.array(inst.matrix_world,dtype=np.float32)
    extent=[]
    for ob in items:
        p=ob.evaluated_get(dg).data.vertices
        coords=np.empty((len(p),3),np.float32)
        p.foreach_get('co',coords.ravel())
        xx=LEFT+sum(coords[:,j]*matrix[0,j] for j in range(3))/SCALE+matrix[0,-1]/SCALE
        yy=FLOOR-sum(coords[:,j]*matrix[2,j] for j in range(3))/SCALE-matrix[2,-1]/SCALE
        extent.append([xx.min()-SPLIT,W-xx.max(), yy.min()-78,H-yy.max(), LEFT+coords[:,0].min()/SCALE,SPLIT-LEFT-coords[:,0].max()/SCALE])
    results.append([f]+[round(float(x),1) for x in np.min(extent,axis=0)])
a=np.array(results)
labels=['f','divider','outer','header','bottom','front left','front right']
for i in range(1,len(labels)):print(labels[i],round(a[:,i].min(),2),'at',a[:,i].argmin()+1,'crossings',int((a[:,i]<0).sum()))
print('feet movement',np.min(a[134:253,4]))
print('Crossings',a[(a[:,1]<0)|(a[:,2]<0),0])
(PROOFS/'movie-check.json').write_text(json.dumps({'columns':labels,'samples':results},indent=2))
