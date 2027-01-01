"""Compare selected fixed windows in the archived and current locally rendered sets."""
from local_review import ROOT, OUT, Image, ImageDraw, FONT, SMALL, display, json
import statistics

def inspect():
    cases = [
        ("P01 hair","comparisons/Local/P01-alpha",807,500,241),
        ("P01 shoulder","comparisons/Local/P01-alpha",1151,674,136),
        ("P03 wrist","comparisons/Local/P03-alpha",462,655,242),
        ("P04 elbow","comparisons/Local/P04-alpha",1478,1051,350),
        ("P10 grip","comparisons/Local/P10-alpha",1176,1238,385),
        ("Pajamas hello","exports/Poses/pajamas/hello",1244,839,247),
        ("Base why","exports/Poses/base/why",1494,1112,322),
        ("Base cat","exports/Poses/base/cat",861,925,249),
        ("Sage hold","exports/Poses/sage/hold",770,760,247),
        ("Pajamas cat","exports/Poses/pajamas/cat",866,927,237),
    ]
    board=Image.new("RGB",(1254,1660),"#1b2838")
    draw=ImageDraw.Draw(board)
    for i,(label,key,x,y,w) in enumerate(cases):
        left=9+625*(i//5)
        top=8+(i%5)*330
        draw.text((left,top),label+"  /  before",font=SMALL,fill="#f3d5a3")
        draw.text((left+308,top),label+"  /  current",font=SMALL,fill="white")
        for col,base in enumerate((ROOT/"evidence/pre-polish",ROOT)):
            with Image.open(base/"artifacts"/(key+".png")) as src:
                im=src.crop((x-w//2,y-w//2,x-w//2+w,y-w//2+w))
            display(board,im,(left+col*308,top+24),(300,300),bg="#11212f")
    board.save(OUT/"Polish.png")
    now=json.loads((OUT/"measurements.json").read_text())
    then=json.loads((ROOT/"evidence/pre-polish/artifacts/reports/IndependentLocal/measurements.json").read_text())
    results={}
    for name,doc in [("before",then),("current",now)]:
        results[name]={}
        for key in ("pairs","exports"):
            records=doc[key]
            summary=results[name][key]={"count":len(records)}
            for a in (1,128):
                counts=[r["matte"][f"components_at_{a}"]["detached_px"] for r in records.values()]
                summary[f"alpha_{a}"]={"images_with_detached_pixels":sum(c>0 for c in counts),
                                     "max_detached_per_image":max(counts),"total_detached_pixels":sum(counts)}
            if key=="pairs":
                checks=[r["residual"] for r in records.values()]
                summary.update(delta_pixels=sum(c["changed_rgb_pixels"] for c in checks),
                               rgb_mae=statistics.mean(c["rgb_mae"] for c in checks),
                               max_delta=max(c["max_rgb_abs_delta"] for c in checks))
    print(json.dumps(results,indent=2))
    (OUT/"Polish.json").write_text(json.dumps(results,indent=2)+"\n",encoding="utf-8")
    for key in ["base","sage","pajamas","Local"]:
        if key=="Local":
            overview=Image.new("RGB",(1460,1752),"#14202f")
            for i in range(4):
                with Image.open(OUT/f"Local{i+1}.png") as im:
                    overview.paste(im.resize((726,766)),((i%2)*730,(i//2)*770))
            overview=overview.crop((0,0,1460,1540))
        else:
            overview=Image.new("RGB",(1450,1405),"#14202f")
            for i in range(3):
                with Image.open(OUT/f"{key}{i+1}.png") as im:
                    scaled=im.resize((round(im.width*.575),round(im.height*.575)))
                overview.paste(scaled,((i%2)*725,(i//2)*750))
            overview=overview.crop((0,0,1450,1123))
        overview.save(key+"_check.png")


if __name__=="__main__":
    inspect()
