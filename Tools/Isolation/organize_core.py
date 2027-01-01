"""Create one fresh cohort from the matching verifier's selection records."""

import csv
from datetime import datetime
import json

from offline import inputs, read


def organize(profile):
    args = inputs()
    stage, root = args.stage, args.root
    male = profile == 'male'
    pronoun = 'his' if male else 'her'
    title = '00 · Iris M · ' if male else '00 · Iris · '
    data=read(stage/'validated.json')
    pilot=data['pilot']
    assert pilot['profile']=={'presentation':profile,'wardrobePool':profile}
    if male: assert data['fields'][0]['field']=='build', 'Run male/prepare.py first'
    stamp=datetime.now().astimezone().isoformat(timespec='milliseconds')
    def save(path, obj):
        with path.open('x', encoding='utf-8', newline='\n') as f:
            json.dump(obj,f,ensure_ascii=False,indent=2)
            f.write('\n')
    assert root.is_dir() and not any(root.iterdir())
    rows=[]
    assert len({item['label'].casefold() for item in data['fields']})==len(data['fields'])
    for item in data['fields']:
        key, label = item['field'],item['label']
        assert (root/label).resolve().parent==root.resolve()
        entries=item['entries']
        assert entries[0]['isControl'] and entries[0]['selection']==pilot
        for i,entry in enumerate(entries):
            s=entry['selection']
            assert {k:v for k,v in s.items() if k!='values'}=={k:v for k,v in pilot.items() if k!='values'}
            assert s['values']=={**pilot['values'],key:entry['id']}
            assert entry['isControl']==(i==0)
            assert s['texts']=={}
            assert f'fluffy cat ears matching {pronoun} hair color' in entry['preview']
            assert f'a fluffy tail matching {pronoun} ears' in entry['preview']
            assert s['values']['hairLength']=='long' and s['values']['theme']=='none' and (key=='build' or s['values']['build']=='slender')
            rows.append([label,key,i,'control' if not i else 'variant',entry['id'],entry['label'],label+'/favorites.json'])
    save(root/'pilot.json',pilot)
    for item in data['fields']:
        path=root/item['label']
        path.mkdir()
        favorites=[]
        for i,entry in enumerate(item['entries']):
            name=(title if i==0 else f'{i:02d} · ')+entry['label']
            favorites.append(dict(name=name,selection=entry['selection'],at=stamp,prompt=None))
        save(path/'favorites.json',favorites)
    with (root/'selections.csv').open('x',encoding='utf-8-sig',newline='') as f:
        writer=csv.writer(f,delimiter=';')
        writer.writerow(['Studio field','Field ID','Position','Role','Option ID','Studio option','Selection file'])
        writer.writerows(rows)
    verified=set()
    checks=0
    assert read(root/'pilot.json')==pilot
    for item in data['fields']:
        saved=read(root/item['label']/'favorites.json')
        assert len(saved)==len(item['entries'])<=60
        for i,(fav,source) in enumerate(zip(saved,item['entries'])):
            assert fav['selection']==source['selection'] and fav['prompt'] is None
            assert fav['selection']['values']=={**pilot['values'],item['field']:source['id']}
            assert (fav['selection']==pilot)==(i==0)
            verified.add(json.dumps(fav['selection'],sort_keys=True))
            checks+=1
    assert len(verified)==(182 if male else 141) and checks==len(rows)
    assert len(list(root.glob('*/favorites.json')))==(22 if male else 20)
    print(f'Checked {checks} saved entries across {len(data["fields"])} fields, {len(verified)-1} independent variants plus a shared pilot.')
    print(f'Images: {len(list(root.rglob("*.png")))}')
