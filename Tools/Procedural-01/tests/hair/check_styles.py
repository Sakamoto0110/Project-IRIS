"""Headless smoke checks for the standalone procedural hairstyles."""
import hashlib
import json
import math
from pathlib import Path
import struct
import sys

sys.dont_write_bytecode=True
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent.parent/'generator'))
from geometry import palette
from hairstyles import make

def test(style,seed):
    surfaces=make(style,seed)
    h=hashlib.sha256()
    triangles=0
    pupil_overlap=0
    for obj in surfaces:
        assert len(obj.skin)==len(obj.pts)
        assert all(w=={'head':1.0} for w in obj.skin)
        assert len(obj.faces)==len(obj.assign)
        assert set(obj.assign)<=set(palette)
        for x,y,z in obj.pts:
            assert math.isfinite(x+y+z)
            h.update(struct.pack('<fff',x,y,z))
            if 24 < abs(x-508)<44 and 206<y<223 and z < -66:
                pupil_overlap+=1
        for face in obj.faces:
            assert min(face)>=0 and max(face)<len(obj.pts) and len(set(face))>=3
            triangles+=len(face)-2
    assert not pupil_overlap, (style,seed,pupil_overlap)
    return h.hexdigest(),triangles

results={}
for style in ('bob','pixie','ponytail','braids'):
    seeds=[82,0,999999,17,525,3077]
    checks=[test(style,s) for s in seeds]
    assert checks[0]==test(style,seeds[0])
    count=len(set(d for d,n in checks))
    assert count==(1 if style=='bob' else len(seeds))
    results[style]=dict(seeds=seeds,distinct=count,triangles=checks[0][1],
                        digests=[d for d,n in checks],repeatable=True)
(root/'checks.json').write_text(json.dumps(results,indent=2))
print('All hair checks passed.')
