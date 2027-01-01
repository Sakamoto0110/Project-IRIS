import csv, io, sys, json, html
from pathlib import Path
from urllib.parse import quote, unquote
from decimal import Decimal

sys.path.insert(0, str(Path(__file__).resolve().parents[2]))
from offline import inputs, read, publish

args = inputs('preview')
stage, root = args.stage, args.root
work = stage / "retry-02"
templates = Path(__file__).resolve().parents[1]
layout=(templates/'layout.txt').read_text('utf-8-sig')
original=(root/'index.html').read_text('utf8')
pilot=read(stage/'retry-01/plan.json')
plans=read(work/'plan.json')
assert len(plans)==44 and len(pilot)==5
data=json.JSONDecoder().raw_decode(original.split('const data=',1)[1])[0]
rows={r['n']:r for g in data['groups'] for r in g['rows']}
assert len(rows)==140
priorFlags={n for n,r in rows.items() if r['note']=='outfit'}
assert priorFlags=={int(i['meta']['id'][:3]) for i in plans+pilot}
checked=read(work/'review.json')
def link(file):
    assert file.is_file(),file
    return quote(file.relative_to(root).as_posix())
def url(href,text):
    return f'<a href="{href}" target="_blank" rel="noopener">{text}</a>'
def image(ref,title):
    return f"""<figure><a href="{ref['big']}" target="_blank" rel="noopener"><img loading="lazy" decoding="async" src="{ref['raw']}" alt="{title}"><span>{title}</span></a><figcaption>{url(ref['raw'],'Original')}{url(ref['big'],'2× TTA')}{url(ref['json'],'Manifesto')}</figcaption></figure>"""
cards=[]
cost=Decimal(0);previous=Decimal(0);current=0;kept=0;fails=[];drift=[];later={}
for pos,p in enumerate(pilot+plans):
    test=pos>=5
    field=p['field']
    option=p['option']
    meta=p['meta']
    id=meta['id'];num=int(id[:3]);old=rows[num].copy()
    assert old['id']+'-r1'==id
    patch='comparacao-02.html' if test else 'comparacao-01.html'
    folder=root/field
    before=image(old,'Antes')
    mpath=folder/'manifests'/(id+'.json')
    bad=folder/'Failed'/(id+'.json')
    upath=folder/'manifests'/(id+'-up-2x-tta.json')
    result=rows[num]
    if mpath.is_file() and upath.is_file():
        new=read(mpath); up=read(upath)
        assert new['prompt']==meta['prompt'] and up['parent']==id
        assert new['selection']==up['selection']==meta['selection']
        assert new['batch']==meta['batch'] and new['imageSha256']!=meta['comparison']['sourceImageSha256']
        price=Decimal(str(new['costUsd']))
        if test:
            cost+=price
            current+=1
        else:previous+=price
        revised=dict(raw=link(folder/new['file']),big=link(folder/up['file']),json=link(mpath),upJson=link(upath),id=id)
        after=image(revised,'Depois')
        flag=checked.get(str(num),'ok' if not test else 'pending')
        if flag=='pending' and not args.preview: raise ValueError('still needs review: '+id)
        assert flag in ('ok','outfit','pending')
        badge={'ok':'Roupa base','outfit':'Outra roupa','pending':'Em revisão'}[flag]
        if flag=='ok':
            if test:kept+=1
            result.update(revised,note='',previous=old['big'])
        elif flag=='outfit':drift.append(num)
        later[num]=dict(status=flag,price=price,path=revised['json'],image=revised['big'])
    elif bad.is_file():
        fails.append(num)
        badge='Falha na API'
        after='<figure class="failed">'+url(link(bad),'Erro da API')+'</figure>'
        later[num]=dict(status='failed',price='',path=link(bad),image='')
    else:
        assert args.preview,id
        after='<figure class="failed">Em geração</figure>'
        badge='Pendente'
    result['compare']=patch+('#item-'+str(num) if test else '')
    if not test: continue
    field=html.escape(field)
    cards.append(f"""<article id="item-{num}" data-state="{'ok' if badge=='Roupa base' else 'other'}"><header><div><small>{num:03} · {field}</small><h2>{html.escape(option)}</h2></div><em class="{'ok' if badge=='Roupa base' else 'warn'}">{badge}</em></header><section>{before}{after}</section></article>""")
print('New',current,kept,'outfit matches, failed',fails,'drift',drift,'estimate',cost,'pilot',previous)
assert len(cards)==44
assert sum(r['state']=='ready' and not r['note'] for r in rows.values())==95+kept
page=(templates/'retry-01/layout.txt').read_text('utf-8-sig').split('<main>',1)[0]
page=page.replace('Teste de roupa 01','Teste de roupa 02').replace('</style>','''
:target{outline:2px solid #ffbdd1;outline-offset:2px}article{scroll-margin-top:16px}img{aspect-ratio:2 / 3;object-fit:contain}
nav{display:flex;flex-wrap:wrap;gap:16px;font-size:14px}header{gap:12px}h1{font-size:23px}
a:hover{color:white}.crop figure>a{aspect-ratio:1;overflow:hidden}.crop figure>a img{display:block;position:absolute;width:205%;max-width:none;left:-52.5%;top:-3%}
button{border:1px solid #665373;color:#f7ebfa;background:#33283f;font:inherit;padding:6px 12px;border-radius:8px;cursor:pointer;font-size:14px}
button[aria-pressed=true]{background:#ffd1dc;color:#211c30}.tools{margin:16px 0}figcaption{min-height:45px}
small{font-variant-numeric:tabular-nums}
</style>''')
page+=f"""<main><header><h1><b>IRIS</b>Teste de roupa 02</h1><nav><a href="galeria-revisada.html">Galeria revisada</a><a href="comparacao-01.html">Teste com 5</a><a href="index.html">Primeiro lote</a></nav></header>
<p>{kept} de 44 com o conjunto branco. Cada par usa as mesmas seleções. A descrição da roupa e do clima mudou entre gerações independentes.</p>
<nav class="tools"><button id="face" aria-pressed="false">Ampliar rosto</button><button id="review" aria-pressed="false">Só pendências</button></nav>
<div class="grid">{''.join(cards)}</div><p id="none" hidden>Sem pendências neste lote.</p></main>"""
page+="""<script>
const face=document.getElementById('face'),review=document.getElementById('review');
function toggle(button){const active=button.getAttribute('aria-pressed')==='false';button.setAttribute('aria-pressed',String(active));return active}
face.onclick=()=>{document.body.classList.toggle('crop',toggle(face))};
review.onclick=()=>{const only=toggle(review);document.querySelectorAll('article').forEach(item=>item.hidden=only&&item.dataset.state==='ok');document.getElementById('none').hidden=!!document.querySelector('article:not([hidden])')};
</script></html>"""
layout=layout.replace('Variações isoladas','Seleção revisada').replace('140 seleções · <a href="results.csv">Resultados CSV</a>',f'{95+kept} com roupa base · <a href="comparacao-02.html">Antes e depois</a> · <a href="resultados-revisados.csv">CSV</a> · <a href="index.html">Primeiro lote</a>')
layout=layout.replace("r.json&&link(r.json,r.raw?'Manifesto':'Erro')","r.json&&link(r.json,r.raw?'Manifesto':'Erro'),r.compare&&link(r.compare,'Comparar')")
gallery=layout.replace('__DATA__',json.dumps(data,ensure_ascii=False,separators=(',',':')).replace('</','<\\/'))
csvout=io.StringIO(newline='')
w=csv.writer(csvout,delimiter=';')
w.writerow(['Number','Field ID','Field','Option ID','Option','Selected version','Selected original','Selected 2x','Selected manifest','Wardrobe review','First manifest','Retry manifest','Retry estimate USD','Before and after'])
for r in csv.DictReader((root/'results.csv').open(encoding='utf-8-sig'),delimiter=';'):
    n=int(r['Number']);pick=rows[n];v=later.get(n,{})
    source='unavailable' if 'big' not in pick else ('revised' if 'previous' in pick else 'initial')
    w.writerow([n,r['Field ID'],r['Field'],r['Option ID'],r['Option'],source,unquote(pick.get('raw','')),unquote(pick.get('big','')),unquote(pick['json']),v.get('status','ok' if source=='initial' else 'unavailable'),r['Manifest'],unquote(v.get('path','')),v.get('price',''),pick.get('compare','')])
if args.preview:
    page = page.replace('<title>', f'<base href="{root.as_uri()}/"><title>')
    (work/'preview.html').write_text(page,encoding='utf8')
else:
    assert len(later)==49 and len(checked)==current
    publish(stage,root,'resultados-revisados.csv','\ufeff'+csvout.getvalue())
    publish(stage,root,'comparacao-02.html',page)
    publish(stage,root,'galeria-revisada.html',gallery)
