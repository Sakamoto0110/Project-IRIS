from pathlib import Path
import hashlib, json, sys, csv
from PIL import Image
from urllib.parse import unquote
from collections import Counter
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline import inputs, read

args = inputs('final')
stage, root = args.stage, args.root
cache, final = stage, args.final
gallery=json.JSONDecoder().raw_decode((root/'index.html').read_text('utf8').split('const data=',1)[1])[0]
pilot=read(root/'pilot.json')
assert pilot['profile']=={'presentation':'male','wardrobePool':'male'}
p=pilot['values']
assert (p['species'],p['hairLength'],p['build'],p['ears'],p['tail'])==('catgirl','long','slender','match','fluffy')
source=read(cache/'validated.json')
checked=cache/'verified.json'
seen=read(checked) if checked.exists() and not final else {}
counts=Counter()
hashes=set()
requests=set()
prompts=set()
cost=Decimal(0)
assert len(gallery['groups'])==len(source['fields'])==22
paths=[]
for group,control in zip(gallery['groups'],source['fields']):
    field=group['key']
    assert field==control['field'] and group['label']==control['label']
    favs=read(root/group['label']/'favorites.json')
    offsets=0 if field=='build' else 1
    assert len(favs)==len(control['entries'])==len(group['rows'])+offsets
    for item,fav in zip(control['entries'],favs):
        assert item['selection']==fav['selection']
        s=fav['selection']
        assert s=={**pilot,'values':{**p,field:item['id']}}
        assert 'adult cat-man' in item['preview'] and 'two garments' in item['preview']
        assert all(k in item['preview'] for k in ['matching his hair color','fluffy tail matching his ears','opaque cotton'])
        prompts.add(item['preview'])
    for row,item in zip(group['rows'],control['entries'][offsets:]):
        state=row['state']
        counts[state]+=1
        if state in ('waiting','running'):continue
        source_info=read(root/unquote(row['json']))
        assert source_info['selection']==item['selection'] and source_info['id']==row['id']
        assert source_info['prompt']==item['preview'] and source_info['handEdited']==False
        assert (source_info['isolation']['control']==(row['n']==1))
        if state=='failed':
            assert source_info['error']
            continue
        request=source_info['requestId']
        assert request and request not in requests
        requests.add(request)
        cost+=Decimal(str(source_info['costUsd']))
        for key,manifest,size in [('raw','json',(1024,1536)),('big','upJson',(2048,3072))]:
            if key not in row:continue
            file=root/unquote(row[key])
            info=read(root/unquote(row[manifest]))
            assert info['selection']==item['selection'] and info['prompt']==item['preview']
            assert info['imageSha256'] not in hashes
            hashes.add(info['imageSha256'])
            paths.append(file)
            if key=='big':
                assert info['upscale']==dict(scale=2,tta=True) and info['parent']==source_info['id']
            if str(file) in seen and seen[str(file)]==info['imageSha256']:continue
            digest=hashlib.sha256(file.read_bytes()).hexdigest()
            assert digest==info['imageSha256']
            with Image.open(file) as img:
                assert img.mode=='RGBA' and img.size==size and img.format=='PNG'
                img.verify()
            seen[str(file)]=digest
assert len(prompts)==182 and sum(counts.values())==182
if final:
    assert counts['ready']+counts['failed']==182
    assert set(root.rglob('*.png'))==set(paths)
    assert not list(root.rglob('*.pending'))
    assert len(list((cache/'sent').glob('*.txt')))==182
    checks=[json.loads(line) for line in (cache/'enhance/progress.jsonl').read_text('utf8').splitlines()]
    assert checks[-1]['state']=='complete' and checks[-1]['verified']==counts['ready'] and checks[-1]['failed']==0
    assert all(e['details']['alphaMin']<=5 and e['details']['alphaMax']>=220 for e in checks if e['state']=='saved')
    report=list(csv.DictReader((root/'results.csv').open(encoding='utf-8-sig'),delimiter=';'))
    assert len(report)==182
    for row in report:
        assert (root/row['Manifest']).is_file()
        for label in ['Original','Upscaled']:
            if row[label]:assert seen[str(root/row[label])]==row[label+' SHA256']
checked.write_text(json.dumps(seen),encoding='utf8')
print(counts, 'unique requests',len(requests),'verified PNGs',len(paths),'total cost USD',cost)
