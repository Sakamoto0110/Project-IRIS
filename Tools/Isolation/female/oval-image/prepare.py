import sys
from pathlib import Path
import json

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline import inputs, read

args = inputs()
stage, root = args.stage, args.root
stage = stage / "oval-image"
stage.mkdir(exist_ok=True)
folder=root/'Formato do rosto'
original=read(folder/'Failed/001-faceShape-b275-oval.json')
assert original['isolation']['option']=='b275-oval' and original['selection']==read(folder/'favorites.json')[1]['selection']
new_id=original['id']+'-v2'
assert not list(folder.glob('*/'+new_id+'*'))
prompt=(stage.parent/'oval/prompt.txt').read_text('utf-8-sig')
assert all(t in prompt for t in ('An adult cat-girl','upright oval','softly rounded chin','full-coverage cotton bra','white mid-rise cotton briefs','Neutral, nonsexual wardrobe reference','Fully transparent background'))
assert all(t not in prompt for t in ('homewear','beneath the outfit','{{'))
meta={k:original[k] for k in ['kind','catalogVersion','selection','model','quality','size','background','isolation']}
meta.update(id=new_id,file='originals/'+new_id+'.png',prompt=prompt,handEdited=False,
    batch={'id':'iris-isolation-oval-01','item':1,'label':original['batch']['label']},
    comparison={'sourceId':original['id'],'sourceBatch':original['batch']['id'],'sourceStatus':'failed','change':'Rebuilt with the updated Studio wardrobe description and oval face wording.'})
plan=[dict(field=folder.name,option='Oval',meta=meta)]
with (stage/'plan.json').open('x', encoding='utf8') as stream:
    json.dump(plan,stream,ensure_ascii=False,indent=2)
