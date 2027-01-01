"""Show comparable static controls across two local builds."""
from panels import *
initial=json.loads((CACHE/'before/states.json').read_text(encoding='utf-8'))
earlier={f['id']:f for f in initial['cases']}
selected=['base-lo-left-minus-0','base-lo-left-plus-1','pajamas-hi-right-minus-0','sage-hi-left-plus-1','pajamas-center']

def peak(f):
    return max(a["axisChange"] for a in f["geometry"].values())
def dist(f):
    return 2*max(f["drift"]["hand"].values())

def describe(rows):
    corners=[f for f in rows.values() if f['grip'] in (0,1)]
    low=[f for f in corners if f['pos'][1]==648]
    high=[f for f in corners if f['pos'][1]==488]
    return {
        'corner_samples':len(corners),
        'center_peak_deg':peak(rows['base-center']),
        'high_peak_range_deg':[min(map(peak,high)),max(map(peak,high))],
        'low_peak_range_deg':[min(map(peak,low)),max(map(peak,low))],
        'over_90':sum(peak(f)>90 for f in corners),
        'over_1_px':sum(dist(f)>1 for f in corners),
        'max_corner_wrist_offset_px':max(map(dist,corners)),
        'per_corner':[{'position':f['pos'],'viewer_left_axis_deg':f['geometry']['R']['axisChange'],
                       'viewer_right_axis_deg':f['geometry']['L']['axisChange'],
                       'max_wrist_offset_px':dist(f)} for f in corners if f["look"]=='base' and f["grip"]==0]
    }

def comparison():
    out={k:describe(v) for k,v in [('initial',earlier),('revised',FRAMES)]}
    (OUT/'Comparison.json').write_text(json.dumps(out,indent=2)+'\n',encoding='utf-8')
    print(out)
    canvas=Image.new('RGB',(1396,1706),'#121c24')
    d=ImageDraw.Draw(canvas)
    for i,key in enumerate(selected):
        for col,src in enumerate([earlier,FRAMES]):
            folder=CACHE/'before' if col==0 else CACHE
            f=src[key]
            x,y,a=f['pos']
            with Image.open(folder/(key+'.png')) as im:
                cx,cy=round(2*x-1024+im.width/2),round(2*y-520+120)
                view=im.crop((cx-342,cy-148,cx+342,cy+148))
                l,t=8+col*696,6+i*340
                canvas.paste('#273944',(l,t+32,l+684,t+328))
                canvas.paste(view,(l,t+32),view.getchannel('A'))
                version='Initial' if col==0 else 'Revised'
                d.text((l,t+3),f"{version}   /   {key}    /    {peak(f):.1f}°    /    {dist(f):.2f} px",
                       font=FONT,fill='#ffdfa8' if not col else 'white')
    canvas.save(OUT/'Compare.png')
    for l in LOOKS:
        thumb=Image.new('RGB',(1680,704),'#121c24')
        for i in range(2):
            with Image.open(OUT/f'{l}{i}.png') as im:
                thumb.paste(im.resize((840,704),Image.Resampling.LANCZOS),(i*840,0))
        thumb.save(CACHE/(l+'Small.png'))

if __name__=='__main__':
    comparison()
