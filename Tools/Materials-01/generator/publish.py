"""Validate the exported maps, catalog them and embed the optional offline demo."""
from pathlib import Path
from bake import ROOT, CATALOG
import json, hashlib, base64, struct, zlib
from sys import argv

def check(raw):
    assert raw.startswith(b'\x89PNG\r\n\x1a\n')
    i=8
    blocks=[]
    while i<len(raw):
        n,name=struct.unpack_from('>I4s',raw,i)
        assert zlib.crc32(raw[i+4:i+8+n])==int.from_bytes(raw[i+n+8:i+n+12],'big')
        if name==b'IDAT': blocks.append(raw[i+8:i+n+8])
        i+=n+12
    assert name==b'IEND' and i==len(raw)
    w,h,bits,kind=struct.unpack_from('>IIBB',raw,16)
    assert len(zlib.decompress(b''.join(blocks)))==h*(1+w*(3 if kind==2 else 1)*(bits//8))
    return w,h,bits

catalog=[]
web=[]
for k in CATALOG:
    item=json.loads((ROOT/'artifacts'/(k+'.json')).read_text(encoding='utf-8'))
    assert {'normal','roughness','basecolor','metallic','ao','height'}<=set(item['maps'])
    for role,m in item['maps'].items():
        raw=(ROOT/m['path']).read_bytes()
        assert hashlib.sha256(raw).hexdigest()==m['sha256']
        assert check(raw)==(2048,2048,16 if role=='height' else 8)
    catalog.append(item)
    entry={'id':k,'name':item['name'],'width_mm':round(item['width_mm'],2),'emission':None}
    for role in ['basecolor','normal','orm','emission']:
        if role=='emission' and role not in item['maps']: continue
        data=(ROOT/'artifacts/web'/(k+'-'+role+'.png')).read_bytes()
        assert check(data)==(1024,1024,8)
        entry[role]='data:image/png;base64,'+base64.b64encode(data).decode()
    web.append(entry)
    print(k,len(item['maps']),'maps verified')
doc={'title':'Iris | Materials 01','paths':'Relative to this inventory','source':'Local procedural synthesis in generator/ with no image inputs.','materials':catalog}
(ROOT/'materials.json').write_text(json.dumps(doc,indent=2)+'\n',encoding='utf-8')
template=(ROOT/'generator/viewer.html').read_text(encoding='utf-8')
assert template.count('__PBR_DATA__')==1
(ROOT/'Viewer.html').write_text(template.replace('__PBR_DATA__',json.dumps(web,separators=(',',':'))),encoding='utf-8')
