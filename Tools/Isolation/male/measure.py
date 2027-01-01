import json, sys
from pathlib import Path
from PIL import Image
from statistics import median

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline import inputs

args = inputs('build')
stage, root = args.stage, args.root

store=stage/'pose-audit.json'
metrics={}
for file in sorted(root.glob('*/originals/*.png')):
    id=file.stem[:3]
    if id in metrics:continue
    with Image.open(file) as img:
        assert img.mode=='RGBA' and img.size==(1024,1536)
        alpha=img.getchannel('A')
        x0,y0,x1,y1=alpha.getbbox()
        px=img.load()
        def samples(fr):
            y=round(y0+(y1-y0)*fr)
            return [(x,px[x,y]) for x in range(x0,x1) if px[x,y][-1]>=140]
        def spans(fr):
            xx=[x for x,c in samples(fr)]
            return xx[-1]-xx[0]+1
        def white(fr):
            return [x for x,(r,g,b,a) in samples(fr) if min(r,g,b)>158 and abs(r-b)<22 and abs(g-b)<30]
        def cloth(fr):
            xs=white(fr)
            return len(xs)
        height=y1-y0
        width=median(spans(i/1000) for i in range(245,274,4))
        chest=median(cloth(i/1000) for i in range(284,316,4))
        waist=median(cloth(i/1000) for i in range(386,416,4))
        shorts=median(cloth(i/1000) for i in range(495,525,4))
        metrics[id]={'height':height,'width':width,'chest':chest,'waist':waist,'shorts':shorts,'widthPct':round(100*width/height,2)}
store.write_text(json.dumps(metrics,indent=2))
print('Read',len(metrics),'candidates. Low white clothing coverage:',[k for k,r in metrics.items() if min(r['chest'],r['waist'],r['shorts'])<106])
if args.build:
    for k in sorted(metrics):
        if int(k)<=19: print(k,list(metrics[k].values()))
