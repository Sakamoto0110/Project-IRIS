"""Offline inspection of local Iris exports. Requires Pillow 12.1 or later."""

import hashlib
import json
import re
import statistics
from pathlib import Path
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat

ROOT = Path(__file__).resolve().parents[2]
LOCAL = ROOT/"artifacts/comparisons/Local"
EXPORTS = ROOT/"artifacts/exports/Poses"
OUT = ROOT/"artifacts/reports/IndependentLocal"
SIZE = (2048,3072)
BG = "#26374c"
FONT = ImageFont.load_default(size=22)
SMALL = ImageFont.load_default(size=17)
RESIZE = Image.Resampling.LANCZOS


def display(canvas, source, pos, size, bg=BG):
    image = source.convert("RGBA").resize(size,RESIZE)
    x,y=pos
    canvas.paste(bg,(x,y,x+size[0],y+size[1]))
    canvas.paste(image,pos,image.getchannel("A"))


def sheets(index,poses):
    for section in range(4):
        sheet = Image.new("RGB",(1500,1580),"#162230")
        draw = ImageDraw.Draw(sheet)
        for x,txt in zip((12,345,678,1011),("Earlier generated cutout","Local over Stage","Local cutout","Local head detail")):
            draw.text((x,10),txt,font=FONT,fill="white")
        for n,p in enumerate(index["pairs"][section*3:section*3+3]):
            code = p["id"]
            y=43+n*510
            draw.text((12,y),f"{code}  /  {p['label']}",font=SMALL,fill="#ffcc7d")
            for col,f in enumerate((ROOT/"upscaled"/(code+"-alpha.png"),LOCAL/(code+"-arch.png"),LOCAL/(code+"-alpha.png"))):
                with Image.open(f) as im:
                    display(sheet,im,(12+col*333,y+22),(320,480))
                    if col==2:
                        display(sheet,im.crop((702,48,1342,688)),(1011,y+22),(480,480))
        sheet.save(OUT/f"Local{section+1}.png")
    for look in ("base","sage","pajamas"):
        items=[m["id"] for m in poses["poses"] if m["look"]==look]
        for section in range(3):
            group=items[section*6:section*6+6]
            sheet=Image.new("RGB",(5+415*min(3,len(group)),648*((len(group)+2)//3)),"#162230")
            draw=ImageDraw.Draw(sheet)
            for i,name in enumerate(group):
                x=10+415*(i%3)
                y=9+648*(i//3)
                draw.text((x,y),f"{look}  /  {name}",font=FONT,fill="white")
                with Image.open(EXPORTS/look/(name+".png")) as im:
                    display(sheet,im,(x,y+30),(400,600))
            sheet.save(OUT/f"{look}{section+1}.png")


def inputs():
    return [json.loads((root/"index.json").read_text(encoding="utf-8-sig")) for root in (LOCAL,EXPORTS)]



def connected(mask):
    """Full-resolution eight-connected components by row runs, without third-party libraries."""
    nodes = []
    def root(i):
        while nodes[i][0]!=i:
            nodes[i][0]=nodes[nodes[i][0]][0]
            i=nodes[i][0]
        return i
    rows=mask.tobytes()
    prev=[]
    for y in range(mask.height):
        active=[]
        for hit in re.finditer(b"\xff+",rows[y*mask.width:(y+1)*mask.width]):
            a,b=hit.span()
            touching={root(i) for l,r,i in prev if r>=a and l<=b}
            if not touching:
                i=len(nodes)
                nodes.append([i,b-a,a,y,b,y+1])
            else:
                i=touching.pop()
                x=nodes[i]
                x[1]+=b-a
                x[2]=min(x[2],a)
                x[4]=max(x[4],b)
                x[5]=y+1
                for j in touching:
                    q=nodes[j]
                    q[0]=i
                    x[1]+=q[1]
                    x[2]=min(x[2],q[2])
                    x[3]=min(x[3],q[3])
                    x[4]=max(x[4],q[4])
            active.append((a,b,i))
        prev=active
    groups=sorted([g[1:] for i,g in enumerate(nodes) if g[0]==i],reverse=True)
    return {"total":len(groups),"largest_px":groups[0][0] if groups else 0,
            "detached_px":sum(g[0] for g in groups[1:]),"largest_detached_area_box":groups[1:8]}


def read(path,expected):
    digest=hashlib.sha256(path.read_bytes()).hexdigest()
    if digest!=expected:
        raise ValueError(f"Hash disagrees with index for {path}")
    with Image.open(path) as im:
        if im.size!=SIZE or im.mode!="RGBA" or im.format!="PNG":
            raise ValueError(f"Unexpected file for {path}")
        return im.copy()


def matte(im):
    a=im.getchannel("A")
    h=a.histogram()
    n=im.width*im.height
    x,y,r,b=a.getbbox()
    spans=[x,y,im.width-r,im.height-b]
    out={"margins_ltrb":spans,"min_margin":min(spans),"fully_clear_percent":h[0]/n*100,
         "partial_percent":sum(h[1:255])/n*100,"fully_solid_px":h[255]}
    for level in [1,128]:
        mask=a.point([255 if i>=level else 0 for i in range(256)])
        out[f"components_at_{level}"]=connected(mask)
    return out


def compare(arch,alpha,stage):
    residual=ImageChops.difference(arch,Image.alpha_composite(stage,alpha))
    r,g,b,a=residual.split()
    maximum=ImageChops.lighter(ImageChops.lighter(r,g),b)
    h=maximum.histogram()
    hist=maximum.histogram(mask=alpha.getchannel("A").point([255]+[0]*255))
    opaque=maximum.histogram(mask=alpha.getchannel("A").point([0]*255+[255]))
    return {"arch_opacity_range":arch.getchannel("A").getextrema(),
            "changed_on_solid_foreground":sum(opaque[1:]),
            "changed_rgb_pixels":sum(h[1:]),"changed_over_1":sum(h[2:]),
            "changed_over_4":sum(h[5:]),"changed_on_transparent_background":sum(hist[1:]),
            "changed_alpha_pixels":sum(a.histogram()[1:]),
            "rgb_mae":statistics.mean(ImageStat.Stat(residual).mean[:3]),
            "max_rgb_abs_delta":maximum.getextrema()[1],"max_delta_histogram":{k:v for k,v in enumerate(h) if v}}


def metrics(index,poses):
    stage=read(ROOT/"upscaled/Stage.png",index["stageHash"])
    assert stage.getchannel("A").getextrema()==(255,255)
    assert {p["id"] for p in index["pairs"]}=={f"P{i:02}" for i in range(1,13)}
    expected=set((look,path.stem) for look in ("base","sage","pajamas") for path in (EXPORTS/look).glob("*.png"))
    assert expected=={(p["look"],p["id"]) for p in poses["poses"]} and len(expected)==42
    report={"size":SIZE,"stage_sha256":index["stageHash"],"stage_fully_opaque":True,
            "hashes_verified_against_indexes":True,"pairs":{},"exports":{}}
    for p in index["pairs"]:
        name=p["id"]
        alpha=read(LOCAL/(name+"-alpha.png"),p["alpha"]["sha256"])
        arch=read(LOCAL/(name+"-arch.png"),p["archHash"])
        rec={"label":p["label"],"alpha_sha256":p["alpha"]["sha256"],"arch_sha256":p["archHash"],
             "residual":compare(arch,alpha,stage),"matte":matte(alpha)}
        report["pairs"][name]=rec
        print(name,rec["residual"],flush=True)
    for p in poses["poses"]:
        name=p["look"]+"/"+p["id"]
        alpha=read(EXPORTS/(name+".png"),p["sha256"])
        report["exports"][name]={"sha256":p["sha256"],"matte":matte(alpha)}
    assert len(set(r["sha256"] for r in report["exports"].values()))==42
    for key in ("pairs","exports"):
        samples=report[key]
        print(key,"minimum margin",min((f["matte"]["min_margin"],code) for code,f in samples.items()))
        for level in [1,128]:
            print(level,sorted([(f["matte"][f"components_at_{level}"]["detached_px"],code)
                                 for code,f in samples.items()],reverse=True)[:10])
    (OUT/"measurements.json").write_text(json.dumps(report,indent=2)+"\n",encoding="utf-8")



def zoom():
    examples=[
        ("P01 / hair edge","P01",825,475),
        ("P01 / neck and shoulder","P01",875,666),
        ("P02 / elbow and sleeve","P02",592,973),
        ("P03 / fist","P03",465,578),
        ("P04 / wave","P04",1550,565),
        ("P04 / elbow and tail","P04",1465,1044),
        ("P09 / chin","P09",1070,614),
        ("P10 / hand at waist","P10",1180,1290),
        ("P12 / sleeve and tail","P12",1344,1491),
        ("Base / effort","base/effort",1312,1513),
        ("Base / why","base/why",962,779),
        ("Base / point","base/point",193,962),
        ("Base / shy","base/shy",991,1402),
        ("Base / proud","base/proud",1206,1262),
        ("Base / stretch","base/stretch",165,200),
        ("Sage / hold","sage/hold",802,778),
        ("Sage / cat","sage/cat",866,860),
        ("Sage / bravo","sage/bravo",1068,1559),
        ("Pajamas / hello","pajamas/hello",1224,738),
        ("Pajamas / stretch","pajamas/stretch",1237,815),
        ("Pajamas / point","pajamas/point",764,784),
        ("Pajamas / walk","pajamas/walk",1001,1598),
        ("Pajamas / proud","pajamas/proud",1012,1250),
        ("Pajamas / cat","pajamas/cat",866,874),
    ]
    for page in range(2):
        sheet=Image.new("RGB",(1455,1225),"#121e2b")
        draw=ImageDraw.Draw(sheet)
        for i,(label,key,x,y) in enumerate(examples[page*12:page*12+12]):
            u,v=10+362*(i%4),8+405*(i//4)
            draw.text((u,v),label,font=FONT,fill="white")
            path=LOCAL/(key+"-alpha.png") if key.startswith("P") else EXPORTS/(key+".png")
            with Image.open(path) as raw:
                box=raw.crop((x-175,y-175,x+175,y+175))
            display(sheet,box,(u,v+34),(350,350),bg="#0d1c29")
        sheet.save(OUT/f"Detail{page+1}.png")


def extra_check():
    cases=[("pajamas/hello",1190,1017),("pajamas/stretch",1190,1029),("pajamas/point",1395,1017),
           ("pajamas/hello",1244,839),("sage/hold",770,760),("sage/bravo",1041,1567),
           ("base/bravo",1041,1567),("base/cat",861,925),("base/why",1464,1082)]
    sheet=Image.new("RGB",(1275,1395),"#172232")
    draw=ImageDraw.Draw(sheet)
    for i,(key,x,y) in enumerate(cases):
        u,v=10+420*(i%3),10+465*(i//3)
        draw.text((u,v),key,font=FONT,fill="white")
        with Image.open(EXPORTS/(key+".png")) as im:
            view=im.crop((x-102,y-102,x+102,y+102))
        display(sheet,view,(u,v+35),(408,408),bg="#fffbea")
    sheet.save(OUT/"Joins.png")


if __name__=="__main__":
    data=inputs()
    OUT.mkdir(exist_ok=True,parents=True)
    metrics(*data)
    sheets(*data)
    zoom()
    extra_check()
