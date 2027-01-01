"""Compare source and delivered alpha without inferring the processing method."""
import hashlib
import io
import json
from PIL import Image, ImageChops, ImageDraw, ImageFont, ImageStat, ImageFilter

import validate_iris as v


def alpha_file(code,folder):
    data = (v.BASE/folder/(code+"-alpha.png")).read_bytes()
    with Image.open(io.BytesIO(data)) as im:
        if "A" not in im.getbands() and "transparency" not in im.info:
            raise ValueError(f"{code} {folder} lacks alpha")
        a = im.convert("RGBA").getchannel("A")
    m = v.matte_evidence(a,True)
    hist = a.histogram()
    m.update(sha256=hashlib.sha256(data).hexdigest(), size=a.size,
             max_alpha=a.getextrema()[1], near_opaque_fraction=sum(hist[240:])/(a.width*a.height),
             faint_pixels_1_to_4=sum(hist[1:5]), coverage=ImageStat.Stat(a).mean[0]/255)
    return a,m


def measure(code):
    a,source = alpha_file(code,"generated")
    b,target = alpha_file(code,"upscaled")
    if a.size!=(1024,1536) or b.size!=v.TARGET:
        raise ValueError("Expected 1024 x 1536 -> 2048 x 3072")
    box = b.resize(a.size,Image.Resampling.BOX)
    before = v.threshold(a,128)
    after = v.threshold(box,128)
    delta = ImageChops.difference(a,box)
    band = ImageChops.subtract(before.filter(ImageFilter.MaxFilter(5)),before.filter(ImageFilter.MinFilter(5)))
    return {"source":source,"target":target,
            "native_mask_iou":v.overlap(before,after),
            "native_mask_xor_pixels":v.area(ImageChops.difference(before,after)),
            "native_alpha_mae":ImageStat.Stat(delta).mean[0],
            "native_alpha_max_delta":delta.getextrema()[1],
            "native_edge_alpha_mae":ImageStat.Stat(delta,band).mean[0],
            "bbox_max_shift_target_px":max(abs(u*2-w) for u,w in zip(source["alpha128_box_px"],target["alpha128_box_px"])),
            "coverage_delta_pp":(target["coverage"]-source["coverage"])*100,
            "exact_bilinear_2x": ImageChops.difference(a.resize(b.size,Image.Resampling.BILINEAR),b).getbbox() is None}


# Hand windows were chosen from the full review panels. Coordinates use a 400 x 600 preview.
GESTURES = {2:((126,135),None),3:((143,136),None),4:(None,(250,121)),
            9:(None,(222,130)),10:((131,325),(229,236))}
FONT = ImageFont.load_default(size=19)


def crop_panel(indices,part):
    size = (252,304)
    margin = 12
    step = size[0]+margin
    canvas = Image.new("RGB",(step*4+margin,(size[1]+margin)*len(indices)+70),"#233044")
    draw = ImageDraw.Draw(canvas)
    labels = ("Arch left","Alpha left","Arch right","Alpha right")
    for col,label in enumerate(labels):
        draw.text((margin+col*step,12),label,font=FONT,fill="white")
    for row,i in enumerate(indices):
        code = f"P{i:02}"
        first,second = GESTURES.get(i,(None,None))
        windows = (first or (143,316),second or (256,316))
        for offset,role in enumerate(("arch","alpha")):
            with Image.open(v.BASE/"upscaled"/f"{code}-{role}.png") as source:
                for hand,center in enumerate(windows):
                    x,y = [round(c*5.12) for c in center]
                    view = source.crop((x-126,y-152,x+126,y+152)).convert("RGBA")
                    loc = (margin+(hand*2+offset)*step,50+row*(size[1]+margin))
                    canvas.paste(view,loc,view.getchannel("A"))
        y = 50+row*(size[1]+margin)
        draw.rectangle((margin,y,margin+55,y+26),fill="#233044")
        draw.text((margin+5,y+1),code,font=FONT,fill="white")
    canvas.save(v.REPORT/f"Hands{part}.png")


def edge_panel(indices,part):
    canvas = Image.new("RGB",(1210,1160),"#233044")
    draw = ImageDraw.Draw(canvas)
    for i,label in enumerate(("Hair, light","Hair, dark","Tail, light","Tail, dark","Shoe, light","Shoe, dark")):
        draw.text((70+i*190,10),label,font=FONT,fill="white")
    for row,index in enumerate(indices):
        code = f"P{index:02}"
        y = 45+row*185
        draw.text((8,y+74),code,font=FONT,fill="white")
        with Image.open(v.BASE/"upscaled"/f"{code}-alpha.png") as im:
            for j,(x0,y0) in enumerate(((763,442),(1515 if index!=10 else 1625,1070),(833,2870 if index!=10 else 2900))):
                view = im.crop((x0-90,y0-90,x0+90,y0+90)).convert("RGBA")
                for k,bg in enumerate(("#f0fafc","#161e29")):
                    loc=(70+(2*j+k)*190,y)
                    canvas.paste(bg,(*loc,loc[0]+180,loc[1]+180))
                    canvas.paste(view,loc,view.getchannel("A"))
    canvas.save(v.REPORT/f"Edges{part}.png")


def main():
    v.REPORT.mkdir(parents=True,exist_ok=True)
    details = {f"P{i:02}":measure(f"P{i:02}") for i in range(1,13)}
    (v.REPORT/"MatteComparison.json").write_text(json.dumps(details,indent=2)+"\n",encoding="utf-8")
    lines = [
        "# Alpha channel before and after 2x processing",
        "",
        "All rows compare the decoded PNG alpha channel in generated/ with its partner in upscaled/. "
        "The delivered alpha was averaged back to the original grid using Pillow BOX. IoU compares masks at alpha 128. "
        "Error is the mean absolute difference on the 0–255 scale. Edge error uses a two-pixel band around the source mask. "
        "Coverage is the mean opacity, with change shown in percentage points. Bounding box shift uses the largest absolute edge shift at 2x.",
        "",
        "| Pair | Source max | Target max | Mask IoU | Changed mask pixels | All error | Edge error | Coverage change (pp) | Box shift (px) |",
        "|---|---:|---:|---:|---:|---:|---:|---:|---:|"
    ]
    for k,d in details.items():
        lines.append(f"| {k} | {d['source']['max_alpha']} | {d['target']['max_alpha']} | "
                     f"{d['native_mask_iou']:.6f} | {d['native_mask_xor_pixels']} | {d['native_alpha_mae']:.3f} | "
                     f"{d['native_edge_alpha_mae']:.3f} | {d['coverage_delta_pp']:+.3f} | {d['bbox_max_shift_target_px']} |")
    lines.extend(["", "The comparison measures the combined processing path. It cannot isolate TTA, resampling or matte cleanup. "
                  "A maximum alpha of 254 still allows an effectively opaque character. A major change in fully opaque or fully clear counts "
                  "can reflect cleanup of tiny opacity deviations. The soft edge and the half-opacity geometry must be read separately.",
                  "", "The [machine-readable measurements](MatteComparison.json) include source and target hashes, "
                  "opacity fractions, frame contacts, maximum errors and equality with direct bilinear enlargement.",
                  "", "See [P01–P06](Edges1.png) and [P07–P12](Edges2.png) for native-size patches against light and dark backgrounds."])
    (v.REPORT/"MatteComparison.md").write_text("\n".join(lines)+"\n",encoding="utf-8")
    for j in range(3):
        crop_panel(range(1+j*4,5+j*4),j+1)
    for j in range(2):
        edge_panel(range(1+j*6,7+j*6),j+1)







def inspect_variations():
    """Show the three main differences on both original and delivered images."""
    cases = [
        ("P09  Expression and chin contact",(339,107,680,391), (362,302)),
        ("P10  Lower stance and footwear",(324,945,781,1499), (362,439)),
        ("P12  Collar, pocket and shirt hem",(306,292,716,790), (362,440)),
        ("P12  Leg width, cuffs and slippers",(326,1180,699,1499), (362,310)),
    ]
    canvas = Image.new("RGB",(1506,1720),"#1d2736")
    draw = ImageDraw.Draw(canvas)
    order = [("generated","arch"),("upscaled","arch"),("generated","alpha"),("upscaled","alpha")]
    top = 55
    for i,(folder,role) in enumerate(order):
        draw.text((12+i*374,14),f"{role.title()}   {'1x source' if folder=='generated' else '2x delivered'}",font=FONT,fill="white")
    for title,rect,size in cases:
        draw.text((12,top),title,font=FONT,fill="#ecbb7d")
        top += 30
        for i,(folder,role) in enumerate(order):
            path = v.BASE/folder/(title[:3]+f"-{role}.png")
            with Image.open(path) as raw:
                scale = raw.width//1024
                view = raw.crop(tuple(t*scale for t in rect)).convert("RGBA").resize(size,v.LANCZOS)
            canvas.paste(view,(12+i*374,top),view.getchannel("A"))
        top += size[1]+12
    canvas.crop((0,0,1506,top)).save(v.REPORT/"VariationCheck.png")


if __name__ == "__main__":
    main()
    inspect_variations()
