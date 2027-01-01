"""Read-only audit of the original Iris isolation run and its two wardrobe batches."""
import ast, csv, hashlib, json, sys
from collections import Counter
from concurrent.futures import ThreadPoolExecutor
from pathlib import Path
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline import inputs

args = inputs('final', table_digest=True)
stage, root = args.stage, args.root
sun = root.parents[1] / "Sunburst"
final = args.final
counts, problems, pending, edges = Counter(), [], [], []
images, known_paths, digests, requests = [], set(), {}, set()
source_batch = "iris-isolation-01"


def check(ok, reason):
    if not ok:
        raise ValueError(reason)


def direct(path):
    check(path.is_file() and not path.is_symlink() and path.resolve() == path and path.stat().st_nlink == 1,
          f"Missing or linked file: {path}")
    return path


def read(path):
    return json.loads(direct(path).read_text(encoding="utf-8-sig"))


def sha(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def subset(obj, fields, name):
    bad = [k for k, v in fields.items() if k not in obj or obj[k] != v]
    check(not bad, f"{name}: mismatch in {bad}")


def verify_png(job):
    path, digest, big = job
    try:
        direct(path)
        check(sha(path) == digest, "SHA-256 mismatch")
        size = (2048, 3072) if big else (1024, 1536)
        with Image.open(path) as im:
            check(im.format == "PNG" and im.size == size and "A" in im.getbands(), "invalid PNG or dimensions")
            im.verify()
        with Image.open(path) as im:
            a = im.getchannel("A")
            low, high = a.getextrema()
            check((low, high) == (0, 255) if big else low <= 5 and high >= 220, f"bad alpha range {low}-{high}")
            fraction = sum(a.histogram()[128:]) / (size[0] * size[1])
            check(.02 < fraction < .91, f"abnormal foreground coverage {fraction:.2%}")
            if big:
                w, h = size
                if any(a.crop(box).getextrema()[1] >= 32 for box in
                       ((0,0,w,1), (0,h-1,w,h), (0,0,1,h), (w-1,0,w,h))):
                    return None, path.stem
        return None, None
    except Exception as e:
        return f"{path.name}: {e}", None


def audit_item(folder, common, csvrow=None):
    item, retry = common["id"], csvrow is None
    label = common["batch"]["id"]
    fail = folder / "Failed" / (item + ".json")
    raw = folder / "manifests" / (item + ".json")
    large = folder / "manifests" / (item + "-up-2x-tta.json")
    source = folder / common["file"]
    enlarged = folder / "upscaled" / (item + "-up-2x-tta.png")
    if fail.exists():
        check(not any(p.exists() for p in (raw, large, source, enlarged)), f"Conflicting output and failure: {item}")
        err = read(fail)
        subset(err, common, item)
        check(fail.read_text("utf-8-sig").splitlines()[0].startswith('{"error"') and err.get("error"), f"Missing error: {item}")
        provider = err.get("providerError") or {}
        code = provider.get("code") or err.get("code") or "transport"
        check("status" in err and "requestId" in err and "providerError" in err, f"Incomplete error metadata: {item}")
        check(err["status"] is None or 400 <= err["status"] < 600, f"Unexpected failure status: {item}")
        if provider:
            check(provider["message"] == err["error"] and err.get("code", code) == code, f"Error metadata mismatch: {item}")
        if not retry:
            check(item == "001-faceShape-b275-oval" and code == "moderation_blocked" and err["status"] == 400, item)
            subset(csvrow, {"Status": "failed", "Error code": code, "Manifest": fail.relative_to(root).as_posix(),
                            "Original":"", "Upscaled":"", "Original SHA256":"", "Upscaled SHA256":""}, item)
        known_paths.add(fail)
        counts[label + " failed " + code] += 1
        return
    if retry and not raw.exists():
        check(not large.exists() and not enlarged.exists(), f"Upscale without source: {item}")
        pending.append(item)
        return
    a = read(raw)
    subset(a, {**common, "status": 200, "savedSize": "1024x1536"}, item)
    check(a.get("requestId") and a["requestId"] not in requests and a.get("usage") and a["costUsd"] > 0,
          f"Missing or repeated API metadata: {item}")
    requests.add(a["requestId"])
    if not retry:
        subset(csvrow, {"Status":"ready", "Original":source.relative_to(root).as_posix(), "Error code":"",
                        "Upscaled":enlarged.relative_to(root).as_posix(), "Manifest":raw.relative_to(root).as_posix(),
                        "Original SHA256":a["imageSha256"]}, item)
        check(float(csvrow["Studio estimate USD"]) == a["costUsd"], f"Price mismatch: {item}")
    known_paths.update([source, raw])
    images.append((source, a["imageSha256"], False))
    if retry and not large.exists():
        pending.append(item + " (upscale)")
        return
    b = read(large)
    subset(b, {**common, "id":enlarged.stem, "kind":"upscale", "parent":item,
               "file":"upscaled/" + enlarged.name, "status":200, "transport":"realesrgan",
               "sourceSize":"1024x1536", "size":"2048x3072", "savedSize":"2048x3072",
               "costUsd":0, "upscale":{"scale":2, "tta":True}}, enlarged.stem)
    check("usage" not in b and "requestId" not in b, f"Duplicate API accounting: {item}")
    if not retry:
        check(csvrow["Upscaled SHA256"] == b["imageSha256"], f"CSV upscale digest mismatch: {item}")
    known_paths.update([enlarged, large])
    images.append((enlarged, b["imageSha256"], True))
    counts[label + " pairs"] += 1


def run():
    # Pin the approved source table before inspecting the regenerated variants.
    table = direct(root / "results.csv")
    check(sha(table) == args.source_sha256.lower(), "Original results.csv changed")
    with table.open(encoding="utf-8-sig", newline="") as h:
        rows = list(csv.DictReader(h, delimiter=";"))
    refs = [(f, j, opt) for f in read(stage/"validated.json")["fields"] for j,opt in enumerate(f["entries"][1:],1)]
    check(len(rows) == len(refs) == 140, "Expected 140 initial selections")
    flagged = [int(row["Number"]) for row in rows if row["Review flag"] == "outfit"]
    check(len(flagged) == 49 and flagged[:5] == [2,7,8,10,13], "Incorrect retry cohort")
    check(set(flagged) == {int(k) for k,v in read(stage/"notes.json").items() if v=="outfit"}, "Review notes mismatch")
    # Parse the four approved literals without executing the plan or writing files.
    tree = ast.parse(direct(Path(__file__).resolve().parent/"retry-01/plan.py").read_text("utf-8-sig"))
    text = {x.targets[0].id: ast.literal_eval(x.value) for x in tree.body if isinstance(x,ast.Assign)
            and isinstance(x.targets[0],ast.Name) and x.targets[0].id in ("start","context","wardrobe","purpose")}
    for n, (row,(field, pos, opt)) in enumerate(zip(rows,refs),1):
        key, option = field["field"], opt["id"]
        folder, original = root/field["label"], f"{n:03}-{key}-{option}"
        subset(row, {"Number":str(n), "Field":field["label"], "Field ID":key,
                     "Option ID":option,"Option":opt["label"]},original)
        name = field["label"]+" · "+opt["label"]
        base = dict(id=original, file="originals/"+original+".png", kind="generate", catalogVersion="2.75",
                    model="gpt-image-2.6-sunburst", quality="xhigh", background="transparent", size="1024x1536",
                    batch=dict(id=source_batch,item=n,label=name), selection=opt["selection"], prompt=opt["preview"],
                    isolation=dict(field=key,option=option,position=pos,baseline=field["entries"][0]["id"]))
        try:
            audit_item(folder, base, row)
            if n not in flagged:
                continue
            order = flagged.index(n) + 1
            seq, num = (1,order) if order<=5 else (2,order-5)
            prompt = base["prompt"]
            for old,new in (("start","wardrobe"),("context","purpose")):
                check(prompt.count(text[old])==1, f"Ambiguous prompt substitution: {original}")
                prompt = prompt.replace(text[old],text[new])
            change = dict(sourceId=original,sourceImageSha256=row["Original SHA256"],sourceBatch=source_batch)
            expected = dict(base, id=original+"-r1",file="originals/"+original+"-r1.png",prompt=prompt,handEdited=True,
                            batch=dict(id=f"iris-isolation-wardrobe-{seq:02}",item=num,label=name),
                            comparison=dict(change,change="Only the wardrobe and mood instructions were revised. Independent text-to-image generation."))
            audit_item(folder,expected)
        except Exception as err:
            problems.append(f"{original}: {err}")
    for path, digest, _ in images:
        if digest in digests:
            problems.append(f"Duplicate digest: {path.name} and {digests[digest]}")
        digests[digest] = path.name
    with ThreadPoolExecutor(max_workers=4) as pool:
        for error,edge in pool.map(verify_png, images):
            if error: problems.append(error)
            if edge: edges.append(edge)
    check(sun.is_dir() and sun.resolve()==sun, "Sunburst directory missing or indirect")
    for f in sun.rglob("*.png"):
        digest = sha(f)
        if digest in digests:
            problems.append(f"Copy of {digests[digest]} in Sunburst: {f}")
    if final:
        actual = set(root.rglob("*.png"))
        actual.update(p for d in ("manifests","Failed") for p in root.glob(f"*/{d}/*.json"))
        problems.extend("Unexpected or missing file: "+str(p) for p in actual ^ known_paths)
        problems.extend("Unfinished write: "+str(p) for p in root.rglob("*.pending"))
        if pending or sum(counts.values())!=189:
            problems.append(f"Incomplete accounting, {len(pending)} retries pending")
    print(json.dumps(dict(mode="final" if final else "interim",counts=dict(counts),pngs=len(images),
                          distinct=len(digests),pending=len(pending),pending_sample=pending[:4],
                          edge_warnings=edges,errors=len(problems)), ensure_ascii=False))
    for error in problems: print(error,file=sys.stderr)
    return int(bool(problems))


if __name__=="__main__":
    sys.exit(run())
