import sys, json
from statistics import median
from pathlib import Path
from PIL import Image
from concurrent.futures import ThreadPoolExecutor
root=Path(sys.argv[1])
sys.path.insert(0,str(root/'scripts'))
import measure,hashlib
d=json.loads((root/'artifacts/measurements.json').read_text('utf8'))
def sample(a):
    im=Image.open(root.parent/a['png'])
    s=a['scale']
    cx=a['centerX']
    floor=a['soleY']
    def xy(x,y):return (int(round(cx+x/s)),int(round(floor+(y-1465)/s)))
    def ink(x,y):
        r,g,b,k=im.getpixel(xy(x,y))
        return k>125 and r>175 and g>124 and r-b>27
    def cotton(x,y):
        r,g,b,k=im.getpixel(xy(x,y))
        return k>125 and b>154 and r-b<19
    def red(x,y):
        r,g,b,k=im.getpixel(xy(x,y))
        return k>125 and r>58 and r-g>32 and g<128
    fingers=[y for y in range(930,719,-3) if sum(ink(-x,y) for x in range(138,221,3))>=2]
    hem=[y for y in range(950,650,-3) if sum(cotton(x,y) for x in (-90,-75,-60,-45,45,60,75,90))>=6]
    tail=[(x,y) for x in range(200,430,6) for y in range(520,1100,6) if red(x,y)]
    xs,ys=zip(*tail) if tail else ([None],[None])
    return [fingers[0] if fingers else None,hem[0] if hem else None,max(xs),min(ys),max(ys)]
with ThreadPoolExecutor(5) as pool:
    for sex in ['female','male']:
        rows=list(pool.map(sample,[a for a in d['samples'] if a['sex']==sex and not a['bodyVariant']]))
        print(sex,[(median(k for k in v if k),sum(k is None for k in v)) for v in zip(*rows)])
        path=root/'artifacts'/sex/'views/front.png'
        a=measure.sample({'png':str(path),'sha256':hashlib.sha256(path.read_bytes()).hexdigest()})
        print('render',sample(a))
