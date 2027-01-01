"""Build the field gallery using the study's profile and local records."""

from collections import Counter
import csv
from datetime import datetime
from decimal import Decimal
import io
import json
from urllib.parse import quote

from offline import inputs, publish, read


def build(templates):
    args = inputs('status', 'final')
    work, root = args.stage, args.root
    male = templates.name == 'male'
    batch = 'iris-male-isolation-01' if male else 'iris-isolation-01'
    expected = 182 if male else 140
    data=read(work/'validated.json')
    notes=read(work/'notes.json') if (work/'notes.json').exists() else {}
    records=[]
    groups=[]
    n=0
    ids=set()
    cost=Decimal(0)
    for field in data['fields']:
        key,label=field['field'],field['label']
        folder=root/label
        assert folder.resolve().parent == root
        group=dict(key=key,label=label,baseline=field['entries'][0]['label'],rows=[])
        fav=read(folder/'favorites.json')
        for i,item in enumerate(field['entries']):
            if not i and not (male and key == 'build'):continue
            n+=1
            id=f"{n:03}-{key}-{item['id']}"
            source=folder/'manifests'/(id+'.json')
            big=folder/'manifests'/(id+'-up-2x-tta.json')
            err=folder/'Failed'/(id+'.json')
            row=dict(n=n,id=id,checked=n<=notes.get('through',0),name=item['label'],state='running' if (work/'sent'/(id+'.txt')).exists() else 'waiting',note=notes.get(str(n),''))
            def link(path):
                assert path.is_file(),path
                return quote(path.relative_to(root).as_posix())
            rawPath=upPath=manifest=code=price=rawSha=upSha=''
            if source.is_file():
                assert not err.exists()
                info=read(source)
                assert info['id']==id and info['batch']['item']==n and info['batch']['id']==batch
                assert info['selection']==item['selection']==fav[i]['selection'] and info['prompt']==item['preview']
                assert info['file']=='originals/'+id+'.png' and info['savedSize']=='1024x1536'
                assert info['model']=='gpt-image-2.6-sunburst' and info['background']=='transparent' and info['quality']=='xhigh'
                assert info['requestId'] not in ids
                ids.add(info['requestId'])
                raw=folder/info['file']
                rawSha=info['imageSha256']
                row.update(state='upscaling',raw=link(raw),json=link(source))
                rawPath=raw.relative_to(root).as_posix()
                manifest=source.relative_to(root).as_posix()
                price=Decimal(str(info['costUsd']))
                cost+=price
                if big.exists():
                    up=read(big)
                    assert up['parent']==id and up['upscale']=={'scale':2,'tta':True} and up['savedSize']=='2048x3072'
                    assert up['selection']==info['selection'] and up['file']=='upscaled/'+id+'-up-2x-tta.png'
                    upSha=up['imageSha256']
                    row.update(state='ready',big=link(folder/up['file']),upJson=link(big))
                    upPath=(folder/up['file']).relative_to(root).as_posix()
            elif err.is_file():
                prob=read(err)
                assert prob['selection']==item['selection'] and prob['prompt']==item['preview']
                code=prob['code']
                manifest=err.relative_to(root).as_posix()
                row.update(state='failed',json=link(err),code=code)
            records.append([n,key,label,item['id'],item['label'],row['state'],rawPath,upPath,manifest,code,price,row['note'],rawSha,upSha])
            group['rows'].append(row)
        groups.append(group)
    counts=Counter(r[5] for r in records)
    print(datetime.now().strftime('%H:%M:%S'),dict(counts),'estimated USD',cost)
    assert n==expected
    if args.final:
        assert counts['ready']+counts['failed']==expected, 'Some studies are still pending'
    if args.status: return
    settings=dict(when=datetime.now().strftime('%H:%M'),groups=groups)
    html=(templates/'layout.txt').read_text('utf-8-sig').replace('__DATA__',json.dumps(settings,ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
    publish(work,root,'index.html',html)
    if args.final:
        buf=io.StringIO(newline='')
        w=csv.writer(buf,delimiter=';')
        w.writerow(['Number','Field ID','Field','Option ID','Option','Status','Original','Upscaled','Manifest','Error code','Studio estimate USD','Review flag','Original SHA256','Upscaled SHA256'])
        w.writerows(records)
        publish(work,root,'results.csv','\ufeff'+buf.getvalue())
