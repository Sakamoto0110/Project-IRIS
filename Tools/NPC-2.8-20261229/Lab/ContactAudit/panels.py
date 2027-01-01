"""Independent fixed-window review of real exported PNGs from the Contact UI."""
from pathlib import Path
from PIL import Image, ImageDraw, ImageFont
import json
ROOT=Path(__file__).resolve().parents[1].parent
OUT=ROOT/'artifacts/reports/ContactAudit'
CACHE=Path(__file__).resolve().parent/'work'
META=json.loads((OUT/'states.json').read_text(encoding='utf-8'))
FRAMES={f['id']:f for f in META['cases']}
LOOKS=('base','sage','pajamas')
FONT=ImageFont.load_default(size=18)

def image(frame):
    with Image.open(CACHE/(frame['id']+'.png')) as f:
        rgba=f.convert('RGBA')
    back=Image.new('RGB',rgba.size,'#273944')
    back.paste(rgba,(0,0),rgba.getchannel('A'))
    return back

def block(items,cols,size,filename,mode):
    w,h=size
    sheet=Image.new('RGB',(cols*(w+8)+8,((len(items)+cols-1)//cols)*(h+36)+6),'#121c24')
    d=ImageDraw.Draw(sheet)
    for i,key in enumerate(items):
        f=FRAMES[key]
        v=image(f)
        if mode=='hands':
            # Coordinate frame is the 2048 x 3072 export, after cropping at (224,520).
            x,y,a=f['pos']
            cx,cy=round(2*x-224),round(2*y-520+116)
            v=v.crop((cx-w//2,cy-h//2,cx+w//2,cy+h//2))
        else:
            v=v.resize((w,h),Image.Resampling.LANCZOS)
        l,t=i%cols*(w+8)+8,i//cols*(h+36)+6
        tag=key.replace('-','  ')
        if mode=='hands':
            angles=[round(f['geometry'][side]['axisChange']) for side in ('R','L')]
            tag+=f"     |   L / R    {angles[0]}° / {angles[1]}°"
        d.text((l,t+2),tag,font=FONT,fill='#fcdfb5')
        sheet.paste(v,(l,t+26))
    sheet.save(OUT/(filename+'.png'))


def report():
    assert len(FRAMES)==63
    corners=[v for v in FRAMES.values() if v['grip'] in (0,1)]
    pos=[f for f in corners if max(f['geometry'][s]['axisChange'] for s in ('L','R'))>90]
    summary={'total_frames':len(FRAMES),'corners':len(corners),'corner_over_90_count':len(pos),
             'corner_over_90_ids':[f['id'] for f in pos],
             'max_axis_change_deg':max(k['axisChange'] for v in FRAMES.values() for k in v['geometry'].values()),
             'max_wrist_error_export_px':2*max(a for v in FRAMES.values() for a in v['drift']['hand'].values()),
             'max_orientation_error_deg':max(a for v in FRAMES.values() for a in v['drift']['orientation'].values()),
             'network':META['network'],'errors':META['errors']}
    (OUT/'Summary.json').write_text(json.dumps(summary,indent=2)+'\n',encoding='utf-8')
    print(summary)
    for look in LOOKS:
        for grip in [0,1]:
            group=[look+'-center']+[f['id'] for f in sorted(corners,key=lambda w:w['id']) if f['look']==look and f['grip']==grip]
            block(group,3,(464,348),look+str(grip),'overview')
    block([l+'-'+p for l in LOOKS for p in ('rock','show','cuddle','play')],4,(396,297),'Motions','overview')
    block([l+'-'+p for l in LOOKS for p in ('center','show')],2,(708,370),'Hands','hands')
    for look in LOOKS:
        block([look+'-'+case+'-'+str(g) for case in ('hi-right-minus','hi-left-plus','lo-left-minus','lo-right-minus') for g in (0,1)],
              2,(708,370),look+'Joints','hands')
if __name__=='__main__':
    report()
