import csv, io, json, hashlib, html, shutil
from pathlib import Path
from urllib.parse import quote, unquote
from PIL import Image
from collections import Counter
import sys

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline import inputs, publish

args = inputs()
stage, root = args.stage, args.root
work = stage / "oval"
work.mkdir(exist_ok=True)
def read(p):return (root/p).read_text('utf-8-sig')
def manifest(p):return json.loads(read(unquote(p)))
def save(p,content):
    dest=root/p
    backup=work/('prior-'+p)
    if dest.exists() and not backup.exists():shutil.copyfile(dest,backup)
    publish(stage, root, p, content)
page='galeria-revisada.html'
result='resultados-revisados.csv'
src=read(page)
head,rest=src.split('const data=',1)
data,end=json.JSONDecoder().raw_decode(rest)
rows=data['groups'][0]['rows']
entry=rows[0]
assert entry['n']==1 and entry['name']=='Oval' and entry['state']=='failed'
old=manifest(entry['json'])
folder='Formato do rosto/'
name='001-faceShape-b275-oval-v2'
entry.pop('code')
entry.update(id=name,state='ready',raw=quote(folder+'originals/'+name+'.png'),big=quote(folder+'upscaled/'+name+'-up-2x-tta.png'),json=quote(folder+'manifests/'+name+'.json'),upJson=quote(folder+'manifests/'+name+'-up-2x-tta.json'),compare='oval.html')
new=manifest(entry['json'])
assert old['selection']==new['selection'] and not new['handEdited']
data['when']=new['created'][11:16]
for key,record,size in [('raw','json',(1024,1536)),('big','upJson',(2048,3072))]:
    p=root/unquote(entry[key])
    assert hashlib.sha256(p.read_bytes()).hexdigest()==manifest(entry[record])['imageSha256']
    with Image.open(p) as im:
        h=im.getchannel('A').histogram()
        print(im.mode, im.size, 'transparent pixels',h[0],'of',sum(h))
        assert im.mode=='RGBA' and im.size==size and h[0]>sum(h)*0.2 and sum(h[240:])>sum(h)*0.08
allrows=[e for group in data['groups'] for e in group['rows']]
assert len(allrows)==140 and all(e['state']=='ready' and e['checked'] and 'outfit' not in e['note'] for e in allrows)
assert len(set(e['raw'] for e in allrows))==140
csvrows=list(csv.DictReader(io.StringIO(read(result)),delimiter=';'))
row=csvrows[0]
assert row['Option ID']=='b275-oval' and row['Selected version']=='unavailable'
row.update({'Selected version':'revised','Selected original':unquote(entry['raw']),'Selected 2x':unquote(entry['big']),'Selected manifest':unquote(entry['json']),'Wardrobe review':'ok','Retry manifest':unquote(entry['json']),'Retry estimate USD':str(new['costUsd'])})
buf=io.StringIO(newline='')
writer=csv.DictWriter(buf,fieldnames=list(row),delimiter=';')
writer.writeheader()
writer.writerows(csvrows)
out=head+'const data='+json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/')+rest[end:]
out=out.replace('139 com roupa base','140 com roupa base')
assert '140 com roupa base' in out
cards=''
for item,offsetX,offsetY in [(entry,500,198),(rows[1],492,213),(rows[3],499,210)]:
    ref=manifest(item['json'])
    assert all(k=='faceShape' or v==new['selection']['values'][k] for k,v in ref['selection']['values'].items())
    title=html.escape(item['name'])
    cards+=f"""<article><div class="label"><span>0{item['n']}</span><h2>{title}</h2></div>
<a class="frame" href="{item['big']}" target="_blank" rel="noopener" style="--x:{(180-offsetX)/3.6:.4f}%;--y:{(211-offsetY)/3.6:.4f}%"><img src="{item['big']}" alt="Iris · {title}"></a>
<footer><a href="{item['raw']}">Original</a><a href="{item['big']}">2× TTA</a><a href="{item['json']}">Manifesto</a></footer></article>"""
compare="""<!doctype html><html lang="pt-BR"><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Iris · Estudo do rosto</title>
<style>
*{box-sizing:border-box}body{margin:auto;max-width:1560px;padding:4vw;background:#12101b;color:#f8f5ff;font:16px/1.5 system-ui}a{color:#e6c0ef;text-underline-offset:4px}header,.label,footer,nav{display:flex;align-items:center;gap:17px;flex-wrap:wrap}header{justify-content:space-between;margin:26px 0 18px}h1,h2,p{margin:0}h1{font-size:clamp(26px,3vw,38px);letter-spacing:-1px}h2{font-size:20px}p,span{color:#c1b9d2}main{display:grid;grid-template-columns:repeat(3,minmax(0,1fr));gap:16px;margin:22px 0}article{border:1px solid #3a344d;border-radius:16px;background:#201c2e;overflow:hidden}article:first-child{border-color:#c996d4}.label,footer{padding:14px 17px}span{font-size:13px;font-variant-numeric:tabular-nums}footer{font-size:14px}.frame{display:block;position:relative;background:#eae6ef;aspect-ratio:1;overflow:hidden}.frame img{width:284.4444%;position:absolute;left:var(--x);top:var(--y)}.dark .frame{background:#322d40}.guides .frame:after{content:"";position:absolute;inset:0;background:linear-gradient(transparent calc(58.61% - .5px),#4284c4 58.61%,transparent calc(58.61% + 1px)),linear-gradient(90deg,transparent calc(50% - .5px),#4284c480 50%,transparent calc(50% + 1px))}button{font:inherit;color:inherit;background:#262134;border:1px solid #504661;border-radius:9px;padding:7px 14px;cursor:pointer}button[aria-pressed=true]{background:#edd0f1;color:#211527}nav{gap:8px}@media(max-width:800px){main{grid-template-columns:1fr}article{width:min(100%,470px);margin:auto}}
</style><a href="galeria-revisada.html#faceShape">← Iris · Galeria revisada</a>
<header><h1>Formato do rosto</h1><nav><button data-name="guides" aria-pressed="false">Guias</button><button data-name="dark" aria-pressed="false">Fundo escuro</button></nav></header>
<p>Compare a curva das bochechas até o queixo. Clique no rosto para abrir a imagem inteira.</p>
<main>"""+cards+"""</main><p>Mesma escala de imagem, com a linha dos olhos alinhada à mão. Cada desenho veio de uma geração independente. A opção oval usa a descrição revisada.</p>
<script>for(const b of document.querySelectorAll('button'))b.onclick=()=>b.setAttribute('aria-pressed',String(document.body.classList.toggle(b.dataset.name)))</script></html>"""
save('oval.html',compare)
save(result,'\ufeff'+buf.getvalue())
save(page,out)
print(Counter(e['Selected version'] for e in csvrows))
