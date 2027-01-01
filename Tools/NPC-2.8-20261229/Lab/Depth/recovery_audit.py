"""Compare native editable control fits against animated and edited browser frames."""
from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from recover import *
import numpy as np
bpy.ops.wm.open_mainfile(filepath=str(OUT/'Iris-pose.blend'),load_ui=False,use_scripts=False)
rig=next(o for o in bpy.context.scene.objects if o.type=='ARMATURE')
rows=json.loads((PROOFS/'recovery-fixtures.json').read_text())
results=[]
for i,item in enumerate(rows):
    poses,morphs=pose_data(item['data'])
    fit_body(rig,poses);fit_digits(rig,poses);fit_face(rig,morphs)
    out=report(rig,poses,morphs,False)
    summary=out['summary']
    summary.update(tag=item['tag'],frame=item['f'],largestJoint=max(out['jointOriginsPx'],key=out['jointOriginsPx'].get),
           largestAngle=max(out['angleDegrees'],key=out['angleDegrees'].get),largestShape=max(out['weights'],key=out['weights'].get))
    results.append(summary)
    if i%20==0:print('Recovered',i+1,'of',len(rows),flush=True)
groups={}
for key in ['marker','custom','customDigits']:
    selected=[x for x in results if x['tag']==key]
    groups[key]=dict(samples=len(selected))
    for field in ['maxJointErrorPx','maxTargetErrorPx','maxRotationErrorDegrees','maxWeightError']:
        values=[x[field] for x in selected]
        groups[key][field]={'max':max(values),'p50':float(np.percentile(values,50))}
    print(key,groups[key])
    print('Largest',max(selected,key=lambda x:x['maxJointErrorPx']))
target=OUT if '--publish' in sys.argv else PROOFS
passed=bool(len(results)==78 and all(row['maxJointErrorPx']<.1 and row['maxRotationErrorDegrees']<.25 and row['maxWeightError']<.0001 for row in results))
(target/'recovery-audit.json').write_text(json.dumps({'passed':passed,'groups':groups,'poses':results},indent=2))
assert passed,'Inspect recovery-audit.json'
