"""Independent, deterministic A09 and pair measurements. Offline, Pillow only."""
from __future__ import annotations

import argparse
import hashlib
import io
import json
import math
import statistics
from pathlib import Path

from PIL import Image, ImageChops, ImageDraw, ImageFilter, ImageFont, ImageStat

BASE = Path(__file__).resolve().parent.parent
REPORT = BASE / "artifacts" / "reports" / "Independent"
A09 = {
    "sources": "433e519e802da791d0556e56f9ba88fef5170df103f929e7c3cb0f8fea0d7478",
    "upscaled": "94e3c2770855e18dadbe8f62a85503f8303ddabb69797c6e283e9a5b56d02ce7",
}
TARGET = (2048, 3072)
W, H = GRID = (384, 576)
BANDS = {"head": (0, .19), "upper": (.19, .56), "lower": (.56, 1)}
NEAREST = Image.Resampling.NEAREST
LANCZOS = Image.Resampling.LANCZOS


def area(mask):
    return mask.histogram()[255]


def threshold(channel, lo):
    return channel.point([255 if v >= lo else 0 for v in range(256)])


def component(mask, central=False):
    """Select a connected region. The arch furnishings lie outside the center."""
    visited = bytearray(mask.tobytes())
    best, count = [], 0
    for i, value in enumerate(visited):
        if not value:
            continue
        visited[i] = 0
        group = [i]
        touches = False
        for p in group:
            x = p % W
            touches |= .32 * W < x < .68 * W
            for q in (p - W, p + W, p - 1 if x else p, p + 1 if x < W-1 else p):
                if 0 <= q < W*H and visited[q]:
                    visited[q] = 0
                    group.append(q)
        if not central or touches:
            count += len(group)
            if len(group) > len(best):
                best = group
    pixels = bytearray(W * H)
    for p in best:
        pixels[p] = 255
    return Image.frombytes("L", GRID, bytes(pixels)), count - len(best)


def arch_silhouette(rgb, detail):
    # Dark outlines and chromatic interiors in a light, warm alcove.
    seeds = bytes(255 if (3*r + 6*g + b < (1170 if i > W*H*.85 else 1470) or max(r,g,b)-min(r,g,b) >= 61)
                  else 0 for i, (r, g, b) in enumerate(rgb.get_flattened_data()))
    seeds = Image.frombytes("L", GRID, seeds)
    dark = detail.convert("L").filter(ImageFilter.MinFilter(3)).resize(GRID, NEAREST)
    seeds = ImageChops.lighter(seeds, dark.point([255 if v < 101 else 0 for v in range(256)]))
    # A one-pixel bridge allows pale garment interiors to be flood filled.
    filled = Image.new("L", (W+2,H+2), 0)
    filled.paste(seeds.filter(ImageFilter.MaxFilter(3)), (1,1))
    ImageDraw.floodfill(filled, (0,0), 127)
    filled = filled.point([0 if v == 127 else 255 for v in range(256)])
    body, extra = component(filled.filter(ImageFilter.MinFilter(3)).crop((1,1,W+1,H+1)), True)
    # Re-open likely wall visible in arm gaps. Preserve skin and shoe highlights.
    wall = bytes(255 if H*.28 < i//W < H*.83 and 174 < r < 232
                 and 14 < r-g < 34 and 4 < g-b < 17 else 0
                 for i,(r,g,b) in enumerate(rgb.get_flattened_data()))
    gaps = Image.frombytes("L", GRID, wall).filter(ImageFilter.MinFilter(3)).filter(ImageFilter.MaxFilter(3))
    return ImageChops.subtract(body, gaps), extra


def matte_evidence(alpha, channel):
    hist = alpha.histogram()
    n = alpha.width * alpha.height
    box = threshold(alpha, 128).getbbox()
    outline = Image.new("L", alpha.size, 0)
    ImageDraw.Draw(outline).rectangle((0,0,alpha.width-1,alpha.height-1), outline=255)
    edge_hist = alpha.histogram(mask=outline)
    evidence = {
        "alpha_channel_or_tRNS": channel, "alpha_zero_fraction": hist[0] / n,
        "alpha_solid_fraction": hist[255] / n, "alpha_soft_fraction": sum(hist[1:255])/n,
        "alpha128_box_px": box, "alpha128_edge_pixels": sum(edge_hist[128:]),
        "alpha_edge_max": max(i for i,v in enumerate(edge_hist) if v),
    }
    return evidence


def median_rgb(rgb, mask):
    return ImageStat.Stat(rgb, mask).median if mask.getbbox() else None


def describe_head(rgb, body):
    """Locate the characteristic auburn patch without relying on the background."""
    hair = bytearray(W * H)
    for i, (r,g,b) in enumerate(rgb.get_flattened_data()):
        if i >= W*int(H*.31):
            break
        if W*.18 < i%W < W*.82 and 72 < r < 229 and r-g > 34 and r-b > 44 and -6 <= g-b <= 42:
            hair[i] = 255
    hair = ImageChops.darker(Image.frombytes("L",GRID,bytes(hair)), body)
    main, _ = component(hair, True)
    box = main.getbbox()
    if box is None:
        return {"localization": "uncertain"}, None
    x0,y0,x1,y1 = box
    w = x1-x0
    if not (W*.10 <= w <= W*.40 and .46*w < y1-y0 < 1.55*w and area(main) > .085*w*w):
        return {"localization": "uncertain", "candidate_box_grid": box}, None
    mid = (x1+x0)/2
    # The area includes ear tips, fringe and chin. Units are hair widths.
    rect = (round(mid-.64*w), round(y0-.24*w), round(mid+.64*w), round(y0+1.04*w))
    roi = rgb.crop(rect).resize((128,128), LANCZOS)
    fg = body.crop(rect).resize((128,128), NEAREST)
    layers = {name: bytearray(128*128) for name in ("auburn","skin","green","tuft","gray_ear")}
    eyes = [[], []]
    for i, ((r,g,b), vis) in enumerate(zip(roi.get_flattened_data(), fg.tobytes())):
        if not vis:
            continue
        x, y = i%128, i//128
        if 64 < r < 231 and r-g > 32 and r-b > 42 and -8 <= g-b <= 43:
            layers["auburn"][i] = 255
        if 30 <= x < 98 and 49 < y < 115:
            if r > 194 and r-b > 45 and 16 < g-b < 56 and r-g > 22:
                layers["skin"][i] = 255
            if 56 < y < 100 and g-r > 12 and g-b > 5 and g > 45:
                eyes[x >= 64].append((x,y))
                layers["green"][i] = 255
        if (x < 44 or x > 83) and 4 < y < 58:
            if min(r,g,b) >= 183 and max(r,g,b)-min(r,g,b) <= 43:
                layers["tuft"][i] = 255
            if 78 < g < 186 and abs(r-b) < 28 and -7 < b-g < 25:
                layers["gray_ear"][i] = 255
    proof = {"localization": "candidate", "hair_box_grid": box, "head_window_grid": rect,
             "eye_green_pixels_left_right": list(map(len,eyes))}
    if min(map(len,eyes)) >= 6:
        proof["green_eye_dx_hair_widths"] = (
            statistics.median(x for x,_ in eyes[1]) - statistics.median(x for x,_ in eyes[0])) / 100
    maps = {}
    for k, raw in layers.items():
        layer = Image.frombytes("L", roi.size, bytes(raw))
        proof[k+"_pixels"] = area(layer)
        proof[k+"_rgb"] = median_rgb(roi, layer)
        if k in ("auburn","skin"):
            maps[k] = layer
    return proof, maps


def profile(body, head):
    """Locate visible silhouette geometry. Clothing and crossed arms change spans."""
    x0,y0,x1,y1 = body.getbbox()
    height = y1-y0
    result = {"top": y0/H, "bottom": 1-y1/H, "left": x0/W, "right": 1-x1/W,
              "height": height/H}
    if "hair_box_grid" in head:
        l,t,r,b = head["hair_box_grid"]
        result.update(hair_width_over_height=(r-l)/height, hair_center_x=(l+r)/2/W,
                      hair_bottom_over_height=(b-y0)/height)
    for pct in (22, 34, 45, 62, 73, 88, 96):
        widths, centers = [], []
        for off in range(-2,3):
            y = round(y0+pct/100*height)+off
            xs = [x for x,v in enumerate(body.crop((0,y,W,y+1)).tobytes()) if v]
            if xs:
                widths.append(len(xs)/height)
                centers.append(statistics.mean(xs)/W)
        if widths:
            result[f"width_{pct}"] = statistics.median(widths)
            result[f"center_{pct}"] = statistics.median(centers)
    return result


def analyse(im, expected, size=TARGET):
    issues, review = [], []
    if im.size != size:
        issues.append("unexpected_dimensions")
    channel = "A" in im.getbands() or "transparency" in im.info
    rgba = im.convert("RGBA")
    alpha = rgba.getchannel("A")
    matte = matte_evidence(alpha,channel)
    if expected == "alpha":
        if not channel or matte["alpha_zero_fraction"] == 0:
            issues.append("no_fully_clear_background")
        if not matte["alpha128_box_px"] or matte["alpha_solid_fraction"] == 0:
            issues.append("no_solid_subject")
        if matte["alpha128_edge_pixels"]:
            review.append("opaque_pixels_on_frame")
        if matte["alpha_zero_fraction"] < .50 or matte["alpha_zero_fraction"] > .96:
            review.append("unusual_clear_area")
        if matte["alpha_soft_fraction"] > .04:
            review.append("extensive_partial_opacity")
    elif matte["alpha_solid_fraction"] < 1:
        issues.append("arch_has_transparency")
    # Infer the extraction method from visible content even for mislabeled files.
    visible_alpha = matte["alpha_zero_fraction"] > .02
    grid = rgba.resize(GRID, LANCZOS)
    rgb = Image.new("RGB",GRID,(128,128,128))
    rgb.paste(grid.convert("RGB"),(0,0),grid.getchannel("A"))
    if visible_alpha:
        mask = threshold(grid.getchannel("A"),128)
        body, extra = component(mask)
        if extra > 25:
            review.append("disconnected_matte")
    else:
        body, extra = arch_silhouette(rgb, rgba.resize((W*2,H*2),LANCZOS))
        if extra > 100:
            review.append("central_detached_dark_regions")
    metrics = {"role": expected, "size": im.size, "matte": matte,
               "segmentation": "alpha" if visible_alpha else "warm_arch_outline",
               "extra_pixels_grid": extra, "subject_area_fraction": area(body)/(W*H),
               "failures": issues, "review": review}
    head, parts = describe_head(rgb, body)
    metrics["head"] = head
    if not parts:
        review.append("unresolved_head")
    else:
        if min(head["eye_green_pixels_left_right"]) < 6:
            review.append("eyes_closed_obscured_or_changed")
        if head["tuft_pixels"] < 50 or head["gray_ear_pixels"] < 70:
            review.append("weak_ear_evidence")
    if body.getbbox():
        shape = profile(body, head)
        metrics["shape"] = shape
        if min(shape[k] for k in ("top","bottom","left","right")) < .012:
            review.append("tight_or_clipped")
        if not .81 <= shape["height"] <= .97:
            review.append("unusual_height")
        # Check for low-saturation warm wall-like patches trapped in the matte.
        if visible_alpha:
            warm = bytes(255 if 163 < r < 246 and 9 < r-g < 41 and 2 < g-b < 18 else 0
                         for r,g,b in rgb.get_flattened_data())
            suspect = ImageChops.darker(Image.frombytes("L",GRID,warm), body)
            metrics["warm_wall_like_subject_fraction"] = area(suspect)/area(body)
            if metrics["warm_wall_like_subject_fraction"] > .045:
                review.append("check_wall_like_fill_or_light_clothes")
    else:
        review.append("unresolved_silhouette")
    return metrics, body, rgb, parts






def overlap(a,b):
    union = area(ImageChops.lighter(a,b))
    return area(ImageChops.darker(a,b))/union if union else None


def compare(first, second, *, paired=False):
    """Independent local evidence. A pair also targets matching gesture and clothes."""
    am,a,ar,ah = first
    bm,b,br,bh = second
    flags = []
    out = {"review": flags}
    if ah and bh:
        for name in ("auburn","skin"):
            iou = overlap(ah[name], bh[name])
            out[name+"_layout_iou"] = iou
            if iou is None or iou < (.61 if name == "auburn" else .47):
                flags.append(name+"_layout")
        for name in ("auburn","skin","green","gray_ear"):
            ca,cb = am["head"][name+"_rgb"], bm["head"][name+"_rgb"]
            if ca and cb:
                distance = math.dist(ca,cb)
                out[name+"_rgb_distance"] = distance
                if distance > (52 if name=="green" else 35):
                    flags.append(name+"_palette")
        key = "green_eye_dx_hair_widths"
        if key in am["head"] and key in bm["head"]:
            out["eye_spacing_abs_delta"] = abs(am["head"][key] - bm["head"][key])
            if out["eye_spacing_abs_delta"] > .06:
                flags.append("eye_spacing")
    else:
        flags.append("unresolved_head")
    if "shape" not in am or "shape" not in bm:
        flags.append("unresolved_silhouette")
        return out
    sa,sb = am["shape"], bm["shape"]
    delta = out["absolute_shape_delta"] = {k: abs(sa[k]-sb[k]) for k in sorted(sa.keys() & sb.keys())}
    if delta["height"] > .04 or max(delta["top"],delta["bottom"]) > .035:
        flags.append("vertical_framing")
    if delta.get("hair_center_x",0) > .065:
        flags.append("head_position")
    if max(delta.get(k,0) for k in ("hair_width_over_height","hair_bottom_over_height")) > .024:
        flags.append("head_proportion")
    if max((v for k,v in delta.items() if k in ("width_62","width_73","width_88")), default=0) > .035:
        flags.append("lower_width_or_outfit")
    bands = out["canvas_bands"] = {}
    for name,(start,end) in BANDS.items():
        # Fixed A09 bands keep overlap sensitive to scale and pose changes.
        rect = (0,round((.04+.915*start)*H),W, round((.04+.915*end)*H))
        sa_mask,sb_mask = a.crop(rect), b.crop(rect)
        iou = overlap(sa_mask,sb_mask)
        shared = ImageChops.darker(sa_mask, sb_mask).filter(ImageFilter.MinFilter(5))
        diff = ImageChops.difference(ar.crop(rect),br.crop(rect))
        mae = statistics.mean(ImageStat.Stat(diff,shared).mean) if shared.getbbox() else None
        bands[name] = {"silhouette_iou": iou, "shared_interior_rgb_mae": mae}
        if paired and (iou is None or iou < .70):
            flags.append(name+"_alignment_or_pose")
        if paired and (mae is None or mae > 33):
            flags.append(name+"_appearance")
    if am["segmentation"] == bm["segmentation"] == "warm_arch_outline":
        margin = Image.new("L",GRID,255)
        ImageDraw.Draw(margin).rectangle((int(W*.20),0,int(W*.80),H),fill=0)
        diff = ImageChops.difference(ar,br)
        out["outer_strips_rgb_mae"] = statistics.mean(ImageStat.Stat(diff,margin).mean)
        if out["outer_strips_rgb_mae"] > 27:
            flags.append("backdrop_change")
    return out


def read_file(path, role="arch", control=None):
    data = path.read_bytes()
    digest = hashlib.sha256(data).hexdigest()
    if control and digest != A09[control]:
        raise ValueError(f"{control}/A09.png differs from the inspected control")
    with Image.open(io.BytesIO(data)) as im:
        if im.format != "PNG" or getattr(im,"n_frames",1) != 1:
            raise ValueError("Expected one PNG frame")
        result = analyse(im, role, (1024,1536) if control == "sources" else TARGET)
        m = result[0]
        m["sha256"] = digest
        m["path"] = path.relative_to(BASE).as_posix()
        rect = m["head"].get("head_window_grid",(125,0,259,134))
        window = tuple(round(v*im.width/W) if i%2==0 else round(v*im.height/H) for i,v in enumerate(rect))
        crop = im.convert("RGBA").crop(window).resize((400,400),LANCZOS)
        full = im.convert("RGBA").resize((400,600),LANCZOS)
    return result, (full,crop)


def panel(code, samples):
    """Create a report-only composite without changing the source images."""
    canvas = Image.new("RGB",(1630,1088),"#161e29")
    draw = ImageDraw.Draw(canvas)
    font = ImageFont.load_default(size=21)
    for k,((res,views),name) in enumerate(zip(samples,("A09",code+" arch",code+" alpha"))):
        left = 10 + 405*k
        draw.text((left,10),name,font=font,fill="white")
        for view,top in zip(views,(45,655)):
            canvas.paste(view,(left,top),view.getchannel("A"))
    draw.text((1225,10),"Arch / both / alpha",font=font,fill="white")
    one,two = samples[1][0][1],samples[2][0][1]
    masks = Image.merge("RGB", (one,ImageChops.darker(one,two),two))
    canvas.paste(masks.resize((400,600),NEAREST),(1225,45))
    draw.text((1225,665),"Red     arch only\nWhite shared silhouette\nBlue    alpha only\n\nMask disagreement can reflect\nsegmentation error, framing,\nclothing, pose or props.\n\nReview the actual images.\nNo automatic identity verdict.",
              fill="white",font=font,spacing=8)
    canvas.save(REPORT / (code+".png"))


def fmt(value):
    return "-" if value is None else f"{value:.3f}"


def report_text(doc):
    c = doc["reference"]["upscaled"]
    s = c["shape"]
    rows = [
        "# Independent Iris review",
        "",
        f"{doc['measured_pairs']} of {doc['requested_pairs']} requested pairs measured. "
        f"{doc['technical_failures']} files failed format, dimensions or opacity checks. "
        f"{doc['unavailable_files']} files were missing or unreadable.",
        "",
        "All pairs require visual review. The tables flag potential differences without declaring identity. "
        "Open the linked panels for the inputs, head crops and silhouette disagreement.",
        "",
        f"The pinned A09 control occupies {s['height']:.1%} of the image height. "
        f"Its estimated top and bottom margins are {s['top']:.1%} and {s['bottom']:.1%}. "
        f"Both controls and SHA-256 values are in [measurements.json](measurements.json).",
        "",
        "## Within each pair",
        "",
        "IoU ranges from 0 to 1. Higher means greater overlap. Upper and lower refer to fixed canvas bands. "
        "Color errors use 8-bit RGB and only shared interior pixels. A dash means unavailable.",
        "",
        "| Pair | Hair layout IoU | Skin layout IoU | Upper IoU | Lower IoU | Upper color error | Lower color error | Review cues |",
        "|---|---:|---:|---:|---:|---:|---:|---|",
    ]
    files = ["","## Each rendering against A09","",
             "Hair and skin overlap are measured in a localized head window. Green counts use its left and right halves. "
             "Frame margins and fully clear area are percentages. Extra pixels count detached regions on the analysis grid. "
             "Arch counts include only central detections.","",
             "| Image | Hair IoU | Skin IoU | Green L/R | Top / bottom | Clear | Extra px | Failures | Review cues |",
             "|---|---:|---:|---:|---:|---:|---:|---|---|"]
    for code,p in doc["pairs"].items():
        if "comparison" in p:
            t = p["comparison"]
            bands = t.get("canvas_bands",{})
            cols = [t.get("auburn_layout_iou"),t.get("skin_layout_iou")]
            cols += [bands.get(b,{}).get(key) for key in ("silhouette_iou","shared_interior_rgb_mae")
                     for b in ("upper","lower")]
            rows.append(f"| [{code}]({code}.png) | "+" | ".join(map(fmt,cols))+" | "+(", ".join(t["review"]) or "-")+" |")
        else:
            rows.append(f"| {code} | - | - | - | - | - | - | incomplete |")
        for role in ("arch","alpha"):
            m = p[role]
            if "error" in m:
                files.append(f"| {code} {role} | - | - | - | - | - | - | {m['error']} | - |")
                continue
            comp = m["against_A09"]
            eyes = "/".join(map(str,m["head"].get("eye_green_pixels_left_right",[]))) or "-"
            s = m.get("shape")
            frame = f"{s['top']:.1%} / {s['bottom']:.1%}" if s else "-"
            cues = ", ".join(sorted(set(m["review"]+comp["review"]))) or "-"
            files.append(f"| {code} {role} | {fmt(comp.get('auburn_layout_iou'))} | "
                         f"{fmt(comp.get('skin_layout_iou'))} | {eyes} | {frame} | "
                         f"{m['matte']['alpha_zero_fraction']:.1%} | {m['extra_pixels_grid']} | "
                         f"{', '.join(m['failures']) or '-'} | {cues} |")
    if (REPORT/"VisualVerdicts.md").is_file() and doc["requested_pairs"] == 12:
        rows.insert(2,"See the separately authored [visual verdicts](VisualVerdicts.md) for the original 12-pair review.\n")
    return "\n".join(rows+files+["",METHODS])


METHODS = """## Reading the evidence

* PNG dimensions and alpha histograms use the decoded originals. An arch must be opaque. A cutout needs both fully clear and solid pixels. The report also records the half-opacity bounding box, border contacts, partial opacity, detached components and possible wall colors inside the subject. A soft area above 4%, a clear area outside 50–96%, or over 25 detached grid pixels warrants review. Alpha alone cannot rule out a retained prop, shadow or matte fringe.
* The 384 x 576 grid approximates the subject using connected opacity at 128 or dark contours and saturated fills in the warm arch. It suppresses likely floor shadow and reopens some wall-colored gaps. Pale garments, gaps between limbs, tail tips and attached scenery are frequent sources of uncertainty. Changes in either outer fifth of two opaque frames are backdrop evidence only. More than 100 central detached dark pixels or mean outer RGB error above 27 prompts inspection.
* The dominant upper auburn patch anchors a 128 x 128 window. Hair, skin, gray ear, pale tuft and green eye candidates use channel thresholds. Position, palette and overlap are independent cues. Eye separation is measured in hair widths and requires at least six candidate pixels per side. Closed eyes, a tilted head, hands near the face, lighting and accessories can confound these cues. Check the fringe, face shape, ears, eye color and expression directly.
* Body width samples count foreground pixels divided by figure height. Horizontal centers use the mean foreground x coordinate divided by canvas width. Both use a five-row median at 22, 34, 45, 62, 73, 88 and 96 percent of each figure. Arms, tail and clothes affect widths. Figure height shifts over 4 percentage points, vertical margin shifts over 3.5 points and head proportion shifts over 2.4 points prompt inspection.
* Pair masks use fixed A09 canvas bands so translation and scaling affect overlap. The upper band covers 19–56% of reference height and the lower band 56–100%. Overlap below 0.70 or shared interior RGB mean absolute error above 33 prompts inspection. Compare gestures, garment details, weight distribution, shoe placement and tail by eye. Different outfits and poses across pair IDs are expected.
* These thresholds support triage. They have no calibrated confidence level. Local color regions are proxies for features. Neither identity, anatomical correctness, exact prompt compliance nor the upscaling process can be certified by these measurements. An empty cue list still requires review.
"""


def run(count):
    controls = {k:read_file(BASE/k/"A09.png", control=k) for k in A09}
    ref = controls["upscaled"]
    for dest in (BASE/"artifacts",BASE/"artifacts"/"reports",REPORT):
        if dest.resolve() != dest:
            raise ValueError("Report destination must remain local to the experiment")
    REPORT.mkdir(parents=True, exist_ok=True)
    doc = {"requested_pairs":count,"measured_pairs":0,"technical_failures":0,"unavailable_files":0,
           "reference":{k:v[0][0] for k,v in controls.items()},
           "control_comparison":compare(controls["sources"][0],ref[0],paired=True),"pairs":{}}
    for index in range(1,count+1):
        code = f"P{index:02}"
        p = doc["pairs"][code] = {}
        samples = [ref]
        for role in ("arch","alpha"):
            path = BASE/"upscaled"/f"{code}-{role}.png"
            try:
                item = read_file(path,role)
            except (OSError,ValueError,Image.DecompressionBombError) as exc:
                p[role] = {"error":type(exc).__name__}
                doc["unavailable_files"] += 1
                continue
            samples.append(item)
            m = p[role] = item[0][0]
            m["against_A09"] = compare(ref[0],item[0])
            doc["technical_failures"] += int(bool(m["failures"]))
        if len(samples)==3:
            p["comparison"] = compare(samples[1][0],samples[2][0],paired=True)
            doc["measured_pairs"] += 1
            panel(code,samples)
    (REPORT/"measurements.json").write_text(json.dumps(doc,indent=2,allow_nan=False)+"\n",encoding="utf-8")
    (REPORT/"Review.md").write_text(report_text(doc),encoding="utf-8")
    print(f"Measured {doc['measured_pairs']}/{count} pairs, {doc['technical_failures']} technical failures, "
          f"{doc['unavailable_files']} unavailable files. Visual review required.\n{REPORT}")
    return 2 if doc["unavailable_files"] or doc["technical_failures"] else 0


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--pairs",type=int,choices=range(1,13),default=12,help="Inspect P01 through this index.")
    raise SystemExit(run(parser.parse_args().pairs))
