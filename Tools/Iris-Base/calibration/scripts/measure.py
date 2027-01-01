"""Measure the two selected adult Iris cohorts locally, using frontal PNG scanlines.

Run with Python 3.11+ and Pillow. Paths are relative to this script, not the shell.
All source material is read-only. Nothing here infers true depth or metric stature.
"""
from __future__ import annotations

import argparse
import csv
import hashlib
import io
import json
import re
import statistics as stats
from collections import Counter
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

CAL = Path(__file__).resolve().parents[1]
BASE = CAL.parent
TARGET = CAL / "artifacts" / "measurements.json"
SOURCES = {"female": ("isolation", "resultados-revisados.csv", 140, 98),
           "male": ("isolation-male", "results.csv", 182, 119)}
BODY = {"build", "height", "proportions", "chestShape", "bustSize", "hipWidth",
        "gluteSize", "waistShape", "thighThickness", "muscleDefinition",
        "shoulderWidth", "legProportion"}
WIDTHS = ("shoulders", "chest", "waist", "hips", "thigh", "arm")
LANDMARKS = ("chinY", "shoulderY", "chestY", "waistY", "hipY", "crotchY", "kneeY")
KEYS = WIDTHS + LANDMARKS
median = stats.median


def require(test, message):
    if not test:
        raise ValueError(str(message))


def read_table(sex):
    folder, csv_name, expected, _ = SOURCES[sex]
    root = BASE / folder
    pilot = json.loads((root / "pilot.json").read_text("utf-8-sig"))
    require(pilot["profile"] == {"presentation": sex, "wardrobePool": sex}, "Wrong pilot")
    with (root / csv_name).open(encoding="utf-8-sig", newline="") as stream:
        table = list(csv.DictReader(stream, delimiter=";"))
    require(len(table) == expected, f"Expected {expected} selected {sex} samples")
    for index, row in enumerate(table, 1):
        def safe_path(value):
            p = (root / value).resolve()
            require(p.is_relative_to(root) and p.is_file(), f"External or missing file: {p}")
            return p
        path = safe_path(row.get("Selected original") or row["Original"])
        meta = safe_path(row.get("Selected manifest") or row["Manifest"])
        m = json.loads(meta.read_text("utf-8-sig"))
        k, v = row["Field ID"], row["Option ID"]
        require(m["isolation"]["field"] == k and m["isolation"]["option"] == v and
                m["selection"] == {**pilot, "values": {**pilot["values"], k: v}} and
                meta.parent.parent / m["file"] == path and
                m["background"] == "transparent" and m["status"] == 200 and
                int(row["Number"]) == index, f"Selection or provenance mismatch: {meta}")
        yield dict(sex=sex, number=index, field=k, option=v,
                   bodyVariant=k in BODY and pilot["values"][k] != v,
                   png=path.relative_to(BASE).as_posix(), sha256=m["imageSha256"],
                   manifest=meta.relative_to(BASE).as_posix())


def runs(line, gap=3, minimum=10):
    """Span end indices are exclusive. Only bridge tiny ink-line interruptions."""
    spans = []
    for r in re.finditer(b"\1+", line):
        a, b = r.span()
        if spans and a - spans[-1][1] <= gap:
            spans[-1] = (spans[-1][0], b)
        else:
            spans.append((a, b))
    return [(a, b) for a, b in spans if b - a >= minimum]


def robust_band(rows, widest=True, preferred=None):
    """A small local median avoids choosing a single isolated row as a landmark."""
    if not rows:
        return None, None
    smooth = [(median([v for j, v in rows if abs(j-y) <= 8]), y) for y, _ in rows]
    width = (max if widest else min)(w for w, _ in smooth)
    near = [(y, w) for w, y in smooth if abs(w-width) <= 2]
    target = median(y for y, _ in near) if preferred is None else preferred
    return min(near, key=lambda yw: abs(yw[0]-target))


def secondary(buf,s,cx,floor):
    """Estimate fingertips, lower garment hem and external tail limits in A09."""
    def xy(x,y):return (int(round(cx+x/s)),int(round(floor+(y-1465)/s)))
    def ink(x,y):
        u,v=xy(x,y)
        if not (0<=u<1024 and 0<=v<1536):return False
        j=4*(v*1024+u)
        r,g,b,k=buf[j:j+4]
        return k>125 and r>175 and g>124 and r-b>27
    def cotton(x,y):
        u,v=xy(x,y)
        if not (0<=u<1024 and 0<=v<1536):return False
        j=4*(v*1024+u)
        r,g,b,k=buf[j:j+4]
        return k>125 and b>154 and r-b<19
    def red(x,y):
        u,v=xy(x,y)
        if not (0<=u<1024 and 0<=v<1536):return False
        j=4*(v*1024+u)
        r,g,b,k=buf[j:j+4]
        return k>125 and r>58 and r-g>32 and g<128
    fingers=[y for y in range(930,719,-3) if sum(ink(-x,y) for x in range(138,221,3))>=2]
    hem=[y for y in range(950,650,-3) if sum(cotton(x,y) for x in (-90,-75,-60,-45,45,60,75,90))>=6]
    tail=[(x,y) for x in range(200,430,6) for y in range(520,1100,6) if red(x,y)]
    xs,ys=zip(*tail) if tail else ([None],[None])
    return dict(fingertipY=fingers[0] if fingers else None,hemY=hem[0] if hem else None,
                tailExtent=max(xs),tailTopY=min(ys),tailBottomY=max(ys))


def sample(record):
    from PIL import Image
    data = (BASE / record["png"]).read_bytes()
    require(hashlib.sha256(data).hexdigest().lower() == record["sha256"].lower(), "Bad PNG digest")
    with Image.open(io.BytesIO(data)) as im:
        require(im.mode == "RGBA" and im.size == (1024,1536), record["png"])
        buf = im.tobytes()
    # Row classes apply only to the auburn, white-cotton pilot series.
    # Cloth is near-neutral, skin warm and light, dark red hair and tail are rejected.
    r, g, b, a = [buf[i::4] for i in range(4)]
    w = 1024
    rows = {}
    def scan(y):
        if y in rows:
            return rows[y]
        base = w*y
        body, cloth = bytearray(w), bytearray(w)
        for x in range(152, 872):
            j = base+x
            if a[j] < 128 or r[j] < 158 or g[j] < 123:
                continue
            if b[j] > 145 and r[j]-b[j] < 30:
                cloth[x] = body[x] = 1
            elif r[j] > 167 and g[j] > 126:
                body[x] = 1
        rows[y] = runs(body, gap=3, minimum=13), runs(cloth, gap=6, minimum=9)
        return rows[y]

    flags = []
    anchors = []
    for y in range(650, 785, 4):
        for l, u in scan(y)[1]:
            if 75 < u-l < 405 and l < 512 < u:
                anchors.append((u+l)/2)
        for l,u in scan(y)[0]:
            if 175 < u-l < 320 and l < 512 < u:
                anchors.append((u+l)/2)
    if len(anchors) < 3:
        flags.append("uncertain-axis")
    axis = round(median(anchors)) if anchors else 506
    soles = next((y for y in range(1535, 1380, -1)
                  if sum(t >= 128 for t in a[y*w+axis-176:y*w+axis+176]) > 9), None)
    require(soles is not None, "No visible feet: "+record["png"])
    crown_top = median(next((y for y in range(154) if a[y*w+x] >= 128 and a[(y+8)*w+x] >= 128 and a[(y+14)*w+x]>=128), 152)
                       for x in range(axis-32, axis+33, 4))
    if crown_top > 105 or crown_top < 6:
        flags.append("uncertain-crown")

    shoulder = []
    garment = []
    arms = []
    waist = []
    pelvic = []
    for y in range(259, 866, 4):
        segments, clothing = scan(y)
        across = [(l,u) for l,u in segments if l < axis+215 and u > axis-215 and u-l >= 23]
        if across and 279 <= y < 470:
            width = across[-1][1] - across[0][0]
            if 210 <= width < 478 and abs((across[0][0]+across[-1][1])/2-axis) < 22:
                shoulder.append((y,width))
        if 358 < y < 532 and clothing:
            main = [(l,u) for l,u in clothing if l < axis+138 and u > axis-138]
            if main:
                l, u = main[0][0], main[-1][1]
                if abs((l+u)/2-axis) < 25 and 118 < u-l < 325 and sum(x2-x1 for x1,x2 in main) > (u-l)*.76:
                    garment.append((y, u-l))
        if 495 <= y <= 644:
            center = [(l,u) for l,u in segments if l < axis < u and 99 < u-l < 295 and abs((l+u)/2-axis)<20]
            if center:
                waist.append((y,center[0][1]-center[0][0]))
        if 682 <= y <= 846:
            core = [(l,u) for l,u in segments if l < axis+79 and u > axis-79]
            if core:
                l,u=core[0][0],core[-1][1]
                if 168 < u-l < 395 and abs((l+u)/2-axis)<19:
                    pelvic.append((y,u-l))
    chest_y, chest = robust_band(garment)
    waist = [(y,n) for y,n in waist if y >= max(524,(chest_y or 462)+74)]
    waist_y, girth = robust_band(waist,False)
    peak_y, shoulders = robust_band(shoulder)
    shoulder_y = next((y for y,width in shoulder if width >= .81*shoulders),None) if shoulder else None
    for y in range(465,551,4):
        segments, clothing = scan(y)
        for side in (-1,1):
            candidates=[(l,u) for l,u in segments if 95 < side*((l+u)/2-axis)<205 and 25<u-l<102]
            if candidates:
                arms.append(candidates[0][1]-candidates[0][0])
            elif clothing and segments:
                # Arm touching the garment. The cloth boundary replaces the missing alpha gap.
                width = (clothing[0][0]-segments[0][0] if side==-1 else segments[-1][1]-clothing[-1][1])
                if 28 <= width <= 88:
                    arms.append(width)

    def legs(y):
        spans = scan(y)[0]
        left = [(l,u) for l,u in spans if l < axis-29 and axis-88<u<axis+21 and 42<u-l<182]
        right= [(l,u) for l,u in spans if u > axis+29 and axis-21<l<axis+88 and 42<u-l<182]
        if left and right:
            l, x = left[-1]
            z, u = right[0]
            if z >= x and abs((x+z)/2-axis) <= 28 and abs((u-z)-(x-l))<22:
                return (x-l+u-z)/2, z-x
        return None
    crotch = None
    for y in range(711,913,3):
        pair=legs(y)
        if pair and pair[1] >= 4 and all(legs(y+dy) for dy in (3,9,18)):
            crotch=y
            break
    thigh_values=[]
    if crotch is not None:
        for y in range(crotch+15,crotch+60,4):
            pair=legs(y)
            if pair:
                thigh_values.append(pair[0])
    if crotch is not None:
        pelvic = [(y,n) for y,n in pelvic if -42 <= y-crotch <= 38]
    if pelvic:
        typical = median(n for _,n in pelvic)
        pelvic = [(y,n) for y,n in pelvic if abs(n-typical) <= 16]
    hip_y, hips = robust_band(pelvic)
    knees=[]
    for y in range(1004,1148,4):
        pair=legs(y)
        if pair:
            knees.append((y,pair[0]))
    knee_y,_=robust_band(knees,False)

    # Locate the lower facial outline from a local dark stroke that slopes upward
    # on both sides. A lip stroke has no matching jaw across the wider interval.
    face_x = round(median([(l+u)/2 for y in range(242,304,5) for l,u in scan(y)[0]
                    if 35 < u-l < 132 and l < axis < u] or [axis]))
    jaw=[]
    for x in range(face_x-15,face_x+16,2):
        for y in range(max(220,min(251,(shoulder_y or 318)-100)),335):
            j=y*w+x
            if g[j] > 149 or a[j]<150: continue
            if g[j-3*w]<154 or g[j+4*w]<125: continue
            score=0
            supported=0
            for dx in (-31,-22,-14,14,22,31):
                peak=min(g[(y-d)*w+x+dx] for d in range(max(1,int(abs(dx)*.29)),int(abs(dx)*.94)+1))
                score+=max(0,155-peak)
                supported+=int(peak<143)
            if score>95 and supported>=4:
                jaw.append((score,y))
    chin=max(jaw)[1] if jaw else None
    if chin is None:
        flags.append("obscured-jaw")
    # The scalp is hidden by hair. Apply a documented small inward allowance and
    # report the crown as an inferred scale anchor rather than an absolute height.
    crown=round(crown_top+.085*((chin or 264)-crown_top),2)
    factor=1365/(soles-crown)
    raw=dict(chest=chest,waist=girth,hips=hips,
             arm=median(arms) if arms else None,thigh=median(thigh_values) if thigh_values else None,
             shoulders=shoulders, shoulderY=shoulder_y, chestY=chest_y,waistY=waist_y,
             hipY=hip_y,crotchY=crotch,kneeY=knee_y,chinY=chin)
    if waist and waist_y <= waist[0][0]+4:
        flags.append("waist-window-edge")
    if shoulders and hips and shoulders<hips*.93:
        flags.append("shoulder-occlusion")
    if shoulder_y and chin and not 26<=shoulder_y-chin<=100:
        flags.append("uncertain-neck-span")
    if len(arms)<10:flags.append("weak-arm-separation")
    if len(garment)<6:flags.append("weak-chest-boundary")
    if len(waist)<7:flags.append("weak-waist-boundary")
    if len(pelvic)<8:flags.append("weak-hip-boundary")
    if len(thigh_values)<5:flags.append("weak-thigh-separation")
    if len(knees)<10:flags.append("weak-knee-boundary")
    if (knee_y or 0) in (1004,1144):flags.append("knee-window-edge")
    if abs(axis-face_x)>19:flags.append("head-offset")
    for k,n in raw.items():
        if n is None:flags.append("missing-"+k)
    norm={k:None if n is None else round((100+(n-crown)*factor if k in LANDMARKS else n*factor),2)
          for k,n in raw.items()}
    return {**record, "pixels":raw,"a09":norm,"auxiliary":secondary(buf,round(factor,6),axis,soles),"centerX":axis,"scalpEstimateY":crown,
            "soleY":soles,"scale":round(factor,6),"flags":flags}


def verify_landmarks(sample):
    """Independent visual spot checks of the pilot and first selected female study."""
    # Boundaries read directly on the original 1024 x 1536 plates; the ranges
    # allow for thin outlines, folds and the transition from arm to shoulder.
    intervals={
        "001-build-slender":dict(chest=(224,234),hips=(249,266),waist=(174,189),
                                  shoulders=(338,359),chinY=(235,246),crotchY=(779,801)),
        "001-faceShape-b275-oval-v2":dict(chest=(205,220),hips=(273,289),waist=(140,155),
                                           shoulders=(282,304),chinY=(280,296),crotchY=(790,810))}
    for key,(lo,hi) in intervals.get(Path(sample["png"]).stem, {}).items():
        value=sample["pixels"][key]
        require(value is not None and lo <= value <= hi, ("Visual spot check",key,value,lo,hi))


def aggregate(rows, sex):
    controls=[r for r in rows if not r["bodyVariant"]]
    require(len(controls)==SOURCES[sex][3], (sex, "control count", len(controls)))
    center, robust_spread, support={},{},{}
    for key in KEYS:
        numbers=[r["a09"][key] for r in controls if r["a09"][key] is not None]
        require(len(numbers)>=len(controls)*.90,(key,len(numbers)))
        mid = median(numbers)
        mad = median(abs(v-mid) for v in numbers)
        center[key]=round(mid,2)
        robust_spread[key]=round(1.4826*mad,2)
        support[key]=len(numbers)
    for r in controls:
        # Non-body changes such as a braid across an arm can perturb individual
        # intervals. Preserve the source measurement and flag it for inspection.
        for key in KEYS:
            value=r["a09"][key]
            label="control-outlier-"+key
            if (value is not None and abs(value-center[key])>4.5*max(robust_spread[key],1)
                    and label not in r["flags"]):
                r["flags"].append(label)
    variants={}
    for r in rows:
        if not r["bodyVariant"]:
            continue
        delta={k:None if value is None else round(value-center[k],2) for k,value in r["a09"].items()}
        variants.setdefault(r["field"],{})[r["option"]]={"number":r["number"],"measured":r["a09"],
                "delta":delta,"flags":r["flags"]}
    extra={key:median(r["auxiliary"][key] for r in controls if r["auxiliary"][key] is not None)
           for key in controls[0]["auxiliary"]}
    return {"auxiliaryMedian":extra,"controlCount":len(controls),"median":center,"sigmaMAD":robust_spread,
            "support":support,"variants":variants}


def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument("--workers",type=int,default=4)
    options=ap.parse_args()
    rows, pilots=[], {}
    with ProcessPoolExecutor(max_workers=min(8,max(1,options.workers))) as workers:
        for sex in SOURCES:
            inputs=list(read_table(sex))
            observed=list(workers.map(sample, inputs, chunksize=3))
            for item in observed:
                verify_landmarks(item)
            rows.extend(observed)
            result=pilots[sex]=aggregate(observed,sex)
            print(sex,"measured",len(observed),"controls",result["controlCount"],flush=True)
            print(result["median"], result["support"],flush=True)
            print(Counter(v for r in observed for v in r["flags"]),flush=True)
    require(len({r["sha256"] for r in rows}) == len(rows),"Repeated source")
    payload={"schema":"iris.frontal-calibration/1","pilotMethod":"Per-measurement median of all readable non-body changes, including exact controls. Control observations more than 4.5 robust standard deviations from that median are marked for review and remain in the median. Source IDs are relative to the cohort. Supplied frontal drawings have independently varying line art.",
             "sources":"Paths are relative to Iris-Base. The selected original PNG bytes and field/option identities were checked against individual Studio manifests.",
             "units":"pixels: input PNG; a09: estimated scalp at 100, soles at 1465, downward-positive. Median values are in a09 units. sigmaMAD = 1.4826 times median absolute deviation in control set.",
             "measurements":"Full frontal widths. Shoulders include upper arms. Arm and thigh are single-limb widths pooled across sides. Waist and hips are silhouette extrema. Chest uses the cotton fabric boundary. The crotch is the first stable leg separation, knee the narrowest local leg band. Missing observations are null. A measured jawline can include beard or shading.",
             "limitations":["The scalp estimate uses central hair top plus 8.5% of visible head height. This suppresses animal ears but not all hairstyle effects. Missing chin uses row 264 only for scalp estimation.",
                            "Chest/waist/hip contours include cloth where it covers skin. The front cannot supply depth, hidden landmarks, physical height or body circumference.",
                            "Body options are single observations. Their deltas mix selection and drawing variability. Use control scatter and flags before accepting a geometric change."],
             "pilots":pilots,"samples":rows}
    TARGET.parent.mkdir(exist_ok=True,parents=True)
    TARGET.write_text(json.dumps(payload,ensure_ascii=False,indent=2,allow_nan=False)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
