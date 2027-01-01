from pathlib import Path
import sys, hashlib, html
from urllib.parse import quote
from PIL import Image
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline import inputs, read

args = inputs('verify', approvals=True)
stage, root = args.stage, args.root
stage = stage / "retry-01"
sha=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
tested=read(stage/'plan.json')
assert len(list((stage/'sent').glob('*.txt')))==len(tested)==5
flags=set(args.approved)
assert flags <= {p['meta']['id'][:3] for p in tested}
def href(p):
    assert p.exists()
    return quote(p.relative_to(root).as_posix())
def check(folder,stem):
    source=read(folder/'manifests'/(stem+'.json'))
    upscale=read(folder/'manifests'/(stem+'-up-2x-tta.json'))
    assert upscale['parent']==source['id']==stem and upscale['upscale']==dict(scale=2,tta=True)
    assert source['selection']==upscale['selection'] and source['prompt']==upscale['prompt']
    for x,size in [(source,(1024,1536)),(upscale,(2048,3072))]:
        p=folder/x['file']
        assert sha(p)==x['imageSha256'] and p.stat().st_nlink==1
        with Image.open(p) as im:
            assert im.size==size and 'A' in im.getbands()
            a,b=im.getchannel('A').getextrema()
            assert a<=5 and b>=225
            if x==upscale:assert a==0 and b==255
    return source,upscale
def photo(q,pair,title):
    s,u=pair
    return f"""<figure><a href="{href(q/u['file'])}" target="_blank"><img src="{href(q/s['file'])}" alt="{title}"><span>{title}</span></a><figcaption><a href="{href(q/s['file'])}" target="_blank">Original</a><a href="{href(q/u['file'])}" target="_blank">2× TTA</a><a href="{href(q/'manifests'/(s['id']+'.json'))}" target="_blank">Manifesto</a></figcaption></figure>"""
price=Decimal(0); cards=[]; requests=set(); digests=set()
for item in tested:
    folder=root/item['field']
    m=item['meta']; id=m['id']; label=html.escape(item['option']); code=id[:3]
    prev=check(folder,m['comparison']['sourceId'])
    assert prev[0]['imageSha256']==m['comparison']['sourceImageSha256']
    fail=folder/'Failed'/(id+'.json')
    if fail.exists():
        out=f'<figure class="failed"><a href="{href(fail)}">Ver erro da API</a></figure>'
        status='Falha na API'
    else:
        result=check(folder,id)
        s=result[0]
        assert s['selection']==prev[0]['selection']==m['selection']
        assert s['prompt']==m['prompt'] and 'homewear' not in s['prompt']
        assert s['requestId']!=prev[0]['requestId'] and s['requestId'] not in requests
        requests.add(s['requestId'])
        for image in result:
            assert image['imageSha256'] not in digests
            digests.add(image['imageSha256'])
        price+=Decimal(str(s['costUsd']))
        out=photo(folder,result,'Depois')
        status='Roupa base' if code in flags else 'Outra roupa'
    cards.append(f"""<article><header><div><small>{code} · {item['field']}</small><h2>{label}</h2></div><em class="{'ok' if code in flags else 'warn'}">{status}</em></header><section>{photo(folder,prev,'Antes')}{out}</section></article>""")
print('Verified successes',len(requests),'unique PNGs',len(digests),'total USD',price)
if args.verify:sys.exit()
page=Path(__file__).with_name('layout.txt').read_text('utf8')
dest=root/'comparacao-01.html'
with dest.open('x',encoding='utf-8') as f:f.write(page.replace('__COUNT__',str(len(flags))).replace('__CARDS__',''.join(cards)))
