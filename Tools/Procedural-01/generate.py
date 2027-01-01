"""Generate one actor locally and publish a directory only after validation."""
import argparse, base64, hashlib, json, os, shutil, struct, subprocess, sys, tempfile
from pathlib import Path
import recipe
from recipe import ROOT,ART

def blender():
    explicit=os.environ.get('IRIS_BLENDER')
    if explicit:
        if Path(explicit).is_file(): return explicit
        raise ValueError('IRIS_BLENDER must point to blender.exe')
    program=Path(os.environ.get('ProgramFiles', 'C:/Program Files'))/'Blender Foundation'
    paths=sorted(program.glob('Blender 5.*/blender.exe'),reverse=True)
    if paths: return str(paths[0])
    other=shutil.which('blender')
    if other: return other
    raise RuntimeError('Blender 5.3 not found. Set IRIS_BLENDER to its executable.')

def inspect_glb(data):
    def need(test,label):
        if not test: raise ValueError('Unexpected GLB: '+label)
    magic,ver,size,n,typ=struct.unpack_from('<4s4I',data)
    need((magic,ver,size,typ)==(b'glTF',2,len(data),0x4e4f534a),'header')
    doc=json.loads(data[20:20+n])
    blen,kind=struct.unpack_from('<II',data,20+n)
    need(blen+28+n==size and kind==0x004e4942,'binary payload')
    need(len(doc['buffers'])==1 and 0<=blen-doc['buffers'][0]['byteLength']<4,'buffer')
    need(not any('uri' in entry for entry in doc['buffers']+doc.get('images',[])),'external dependency')
    need(len(doc['skins'])==1 and len(doc['skins'][0]['joints'])==62,'skeleton')
    need(len(doc['animations'])==1,'clip')
    need(sum(len(m.get('weights',[])) for m in doc['meshes'])==21,'expression weights')
    for m in doc['meshes']:
        for part in m['primitives']:
            need({'POSITION','NORMAL','JOINTS_0','WEIGHTS_0'}<=part['attributes'].keys(),'skinning')
    clip=doc['animations'][0]
    need({'rotation','translation','scale','weights'}<={v['target']['path'] for v in clip['channels']},'tracks')
    need(max(doc['accessors'][s['input']]['count'] for s in clip['samplers'])==292,'samples')
    return doc

def viewer(out):
    cfg=recipe.load(out/'recipe.json')
    name=cfg['id']
    source=ROOT/'generator/viewer'
    read=lambda f:(source/f).read_text(encoding='utf-8')
    html=read('viewer.html').replace('Iris ·',name.title()+' ·').replace('Iris <span>A09',name.title()+' <span>3D')
    html=html.replace('A referência mostra apenas a frente. A profundidade e as costas são estimativas.', 'Personagem procedural. O cabelo acompanha a cabeça.')
    values=json.loads((out/'controls.json').read_text(encoding='utf-8'))
    script=read('viewer-app.js').replace('Iris-A09/1','iris-'+name+'/1').replace("'Iris-","'"+name+'-').replace('Iris-pose.blend','pose.blend').replace('lados da Iris','lados da personagem')
    script=script.replace('[0,.88,0]',f"[0,{cfg['heightCm']*.0051:.6f},0]")
    if cfg.get('reference'):
        script=script.replace('current=35','current=1').replace('yaw:-20,tilt:3','yaw:0,tilt:0')
        html=html.replace('Violeta-Api','Violeta API').replace('class="on" data-view="turn"','data-view="turn"').replace('<button data-view="front"','<button class="on" data-view="front"')
        html=html.replace('Personagem procedural. O cabelo acompanha a cabeça.', 'Uniforme com textura Sunburst 2× TTA. O cabelo acompanha a cabeça.')
    render=read('viewer-render.js').replace('Iris-motion.mp4 or use Iris-pose.blend','pose.blend')
    render=render.replace('w/1.17)*c.zoom',f"w/1.17)*c.zoom*{170.625/cfg['heightCm']:.7f}")
    for token,body in [('/* __STYLE__ */',read('viewer.css')),('__NATIVE__',json.dumps(values['controls'])),
                       ('__GRIPS__',json.dumps(values['grips'])),('/* __CORE__ */',read('viewer-core.js')),
                       ('/* __VIEW__ */',render+'\n'+script),('__BINARY__',base64.b64encode((out/'actor.glb').read_bytes()).decode('ascii'))]:
        if html.count(token)!=1: raise ValueError('Viewer token '+token)
        html=html.replace(token,body)
    (out/'pose.html').write_text(html,encoding='utf-8')

def generate(spec, root=ART, progress=print, quick=False, portrait=False, origin=None):
    spec=recipe.validate(spec)
    root=Path(root).resolve()
    root.mkdir(exist_ok=True,parents=True)
    final=root/spec['id']
    if final.exists():raise FileExistsError('Choose a new actor ID')
    exe=blender()
    work=Path(tempfile.mkdtemp(prefix='.'+spec['id']+'-',dir=root))
    try:
        recipe.save(work/'recipe.json',spec)
        if spec['outfit']=='blazer':
            import catalog
            if origin is None:
                original,trace=catalog.actor()
                if spec.get('reference'):
                    original.update(reference='violeta-sunburst')
                    rows=json.loads(catalog.COPY.read_text(encoding='utf-8'))['rows']
                    trace['selected']['vars.tail']=rows['vars.tail']['items']['fluffy']
                    trace['plaid']={'ground':'charcoal','threads':'lavender','ribbon':'purple'}
                if {**spec,'id':original['id']}==original: origin=trace
            if origin is None:
                origin={'source':'custom studio recipe','items':['blazer','thighstripe','loafers'],
                        'sock':'white','stripes':'black','count':2,'colors':'custom'}
            if spec.get('reference'):
                origin={**origin,'reference':spec['reference'],'rendering':'Rigged 3D uniform with material regions mapped from the Sunburst illustration.'}
            recipe.save(work/'catalog.json',origin)
        cmd=[exe,'-b','--factory-startup','-t','5','--python-exit-code','1','--python',
             str(ROOT/'generator/compile_actor.py'),'--',str(work)]
        if quick:cmd.append('--quick')
        if portrait:cmd.append('--portrait')
        progress('Construindo a malha e o esqueleto')
        with (work/'blender.log').open('w',encoding='utf-8') as log:
            with subprocess.Popen(cmd,cwd=work,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,
                                  text=True,encoding='utf-8',errors='replace') as process:
                for line in process.stdout:
                    log.write(line)
                    if 'IRIS_STAGE ' in line:
                        phase=line.partition('IRIS_STAGE ')[2].strip()
                        progress({'export':'Exportando a animação','render':'Renderizando a prévia',
                                  'native':'Salvando controles do Blender','finished':'Validando o modelo'}.get(phase,phase))
                if process.wait(): raise RuntimeError('Blender failed. See '+str(work/'blender.log'))
        for f in ['preview.png','motion.blend','pose.blend','build.json','controls.json']:
            if (work/f).stat().st_size<100:raise ValueError('Incomplete output: '+f)
        data=(work/'actor.glb').read_bytes()
        inspect_glb(data)
        if spec.get('reference'):
            from sunburst_source import verify_texture
            recipe.save(work/'reference.json',verify_texture(data))
        viewer(work)
        meta=json.loads((work/'build.json').read_text(encoding='utf-8'))
        meta['sha256']=hashlib.sha256(data).hexdigest()
        recipe.save(work/'build.json',meta)
        work.rename(final)
        return final
    except Exception:
        print('Unpublished diagnostic directory:',work,file=sys.stderr)
        raise

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('recipes',type=Path,nargs='+')
    parser.add_argument('--out',type=Path,default=ART)
    parser.add_argument('--quick',action='store_true')
    parser.add_argument('--portrait',action='store_true')
    opts=parser.parse_args()
    for path in opts.recipes:
        print(generate(recipe.load(path),opts.out,quick=opts.quick,portrait=opts.portrait))
