"""Check the male pilot and order fields for the gallery and dispatcher."""
import json
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline import inputs, read

stage = inputs(stage_only=True).stage
data=read(stage/'validated.json')
assert len(data['fields'])==22
order='build height proportions chestShape gluteSize hipWidth waistShape thighThickness muscleDefinition shoulderWidth legProportion faceShape eyeShape browShape faceMark facialHair hairShape hairTexture bangs hairStyling sidelocks ahoge'.split()
data['fields'].sort(key=lambda f: order.index(f['field']))
assert [f['field'] for f in data['fields']]==order
assert data['pilot']['profile']==dict(presentation='male',wardrobePool='male')
assert 'bustSize' not in data['pilot']['values'] and data['pilot']['values']['build']=='slender'
for f in data['fields']:
    for e in f['entries']:
        prompt=e['preview']
        assert all(s in prompt for s in ('An adult cat-man','two garments','white ribbed cotton tank top','white mid-thigh cotton boxer briefs','Neutral, nonsexual wardrobe reference'))
        assert all(s not in prompt for s in ('homewear','cat-girl','{{','beneath the outfit'))

draft = stage / "validated.json.pending"
with draft.open("x", encoding="utf-8") as stream:
    json.dump(data, stream, ensure_ascii=False)
draft.replace(stage / "validated.json")
