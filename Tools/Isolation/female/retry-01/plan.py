import csv, json, hashlib
import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline import inputs, read

args = inputs()
stage, root = args.stage, args.root
stage = stage / "retry-01"
stage.mkdir(exist_ok=True)
items=[r for r in csv.DictReader((root/'results.csv').open(encoding='utf-8-sig'),delimiter=';') if r['Status']=='ready' and r['Review flag']=='outfit'][:5]
assert [int(a['Number']) for a in items]==[2,7,8,10,13]
plan=[]
start='She wears a soft white cotton bra as a base layer, no outer shirt, soft white cotton briefs beneath the outfit, no trousers or skirt and bare feet.'
context='The mood is elegant and graceful, not sensual. Relaxed, comfortable homewear in soft opaque fabric: cozy and not sensual, no cleavage, no emphasis on the body.'
wardrobe='Her complete outfit consists of exactly two garments: a plain white full-coverage cotton bra with slim shoulder straps and matching white mid-rise cotton briefs. Both garments are matte, opaque, unpatterned cotton. She stands barefoot.'
purpose='Neutral, nonsexual wardrobe reference for an adult character. Keep the mood elegant and graceful, with no cleavage or emphasis on the body.'
for row in items:
    original=read(root/row['Manifest'])
    parent=original['id']
    assert original['kind']=='generate' and original['batch']['id']=='iris-isolation-01'
    assert original['imageSha256']==hashlib.sha256((root/row['Original']).read_bytes()).hexdigest()
    assert original['model']=='gpt-image-2.6-sunburst' and original['quality']=='xhigh' and original['background']=='transparent'
    prompt=original['prompt']
    assert prompt.count(start)==prompt.count(context)==1 and 'An adult cat-girl' in prompt
    revised=prompt.replace(start,wardrobe).replace(context,purpose)
    assert all(w not in revised for w in ['homewear','base layer','beneath the outfit','cozy'])
    meta={k:original[k] for k in ['kind','catalogVersion','selection','model','quality','size','background','isolation']}
    meta.update(id=parent+'-r1', file='originals/'+parent+'-r1.png',prompt=revised,handEdited=True,
        batch={'id':'iris-isolation-wardrobe-01','item':len(plan)+1,'label':original['batch']['label']},
        comparison={'sourceId':parent,'sourceImageSha256':original['imageSha256'],'sourceBatch':original['batch']['id'],'change':'Only the wardrobe and mood instructions were revised. Independent text-to-image generation.'})
    assert meta['selection']==original['selection']
    plan.append(dict(field=row['Field'],option=row['Option'],meta=meta))
assert len(set(t['meta']['prompt'] for t in plan))==5
with (stage/'plan.json').open('x', encoding='utf8') as stream:
    json.dump(plan,stream,ensure_ascii=False,indent=2)
print('Validated five previously successful images with outfit drift only.')
