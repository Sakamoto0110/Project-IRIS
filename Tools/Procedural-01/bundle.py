"""Small animation payloads with a reproducible index. Standard library only."""
import argparse, hashlib, json, tempfile, zipfile
from pathlib import Path
import recipe
from generate import inspect_glb

FORMAT='iris-actor/1'
def sha(data):
    return hashlib.sha256(data).hexdigest()

def compact(d):
    return (json.dumps(d,sort_keys=True,ensure_ascii=False,separators=(',',':'))+'\n').encode()

def facts(data):
    doc=inspect_glb(data)
    clip=doc['animations'][0]
    return {'name':clip['name'],'samples':292,'fps':24,'joints':62,'morphWeights':21,
            'meshes':len(doc['meshes']),'motion':'baked','hair':'head-bound',
            'externalFiles':[],'size':len(data),'sha256':sha(data)}

def verify(archive):
    """Check an exact file allowlist and content before using any archive member."""
    with zipfile.ZipFile(archive) as z:
        entries=z.infolist()
        if len(entries)!=2 or any(e.file_size>64*1024**2 or e.flag_bits&1 for e in entries):
            raise ValueError('Unexpected count, size or flags')
        meta=entries[0]
        if meta.file_size>200000: raise ValueError('Manifest too large')
        m=json.loads(z.read(meta))
        ident=recipe.check_id(m['id'])
        prefix='assets/npcs/'+ident+'/'
        if z.namelist()!=[prefix+'actor.json',prefix+'actor.glb'] or m['model']!=prefix+'actor.glb':
            raise ValueError('Invalid package paths')
        if m['schema']!=FORMAT or m['asset']!=facts(z.read(entries[1])):
            raise ValueError('Package metadata or GLB mismatch')
        return m

def pack(directory):
    d=Path(directory).resolve()
    spec=recipe.load(d/'recipe.json')
    ident=spec['id']
    if ident!=d.name: raise ValueError('Actor name does not match directory')
    data=(d/'actor.glb').read_bytes()
    build=json.loads((d/'build.json').read_text(encoding='utf-8'))
    if sha(data)!=build['sha256']: raise ValueError('The model changed after generation')
    base='assets/npcs/'+ident+'/'
    manifest={'id':ident,'schema':FORMAT,'model':base+'actor.glb','asset':facts(data),
              'markers':build['clip']['markers'],'recipeSHA256':sha(compact(spec))}
    dest=d/(ident+'.zip')
    # Build and verify a temporary file before exposing it to the library.
    with tempfile.NamedTemporaryFile(dir=d,suffix='.tmp',delete=False) as t: tmp=Path(t.name)
    try:
        with zipfile.ZipFile(tmp,'w') as z:
            for name,content in [('actor.json',compact(manifest)),('actor.glb',data)]:
                entry=zipfile.ZipInfo(base+name,(1980,1,1,0,0,0))
                entry.create_system=3
                entry.external_attr=0o100644<<16
                z.writestr(entry,content,compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
        if verify(tmp)!=manifest: raise ValueError('Package verification failed')
        if dest.exists():
            if sha(dest.read_bytes())!=sha(tmp.read_bytes()):raise FileExistsError(dest)
        else: tmp.rename(dest)
    finally:
        tmp.unlink(missing_ok=True)
    return dest

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('mode',choices=('pack','verify'))
    parser.add_argument('paths',type=Path,nargs='+')
    args=parser.parse_args()
    for path in args.paths:
        p=pack(path) if args.mode=='pack' else path
        print(p,verify(p)['model'],p.stat().st_size)
