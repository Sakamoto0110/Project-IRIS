"""Render a saved pose from the standalone web editor with the original cel look.
Usage from Blender background mode
  --python render_snapshot.py -- --input path/to/Iris-pose-035.glb --views front,turn,side
Every published run uses a new directory under artifacts/Depth/exports.
"""
import sys,argparse,json,datetime,re
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from delivery import read_glb
import build, ink

def run(options):
    src=options.input.resolve()
    data=read_glb(src)
    if data.get('asset',{}).get('generator')!='Iris A09 · local pose studio':
        raise ValueError('Choose a GLB saved from this local Iris viewer.')
    if len(data.get('skins',[]))!=1 or len(data['skins'][0]['joints'])!=62 or data.get('animations'):
        raise ValueError('Expected the static 62-joint Iris export.')
    if data.get('images') or any(buf.get('uri') for buf in data.get('buffers',[])):
        raise ValueError('Only the embedded, texture-free Iris snapshot is supported.')
    views=list(dict.fromkeys(options.views.split(',')))
    if not all(k in ('front','turn','side','back','face','chest','medium','beauty','profile','backhair','shoe') for k in views):
        raise ValueError('Unknown view. Try front,turn,side,back.')
    stamp=datetime.datetime.now().strftime('%Y%m%d-%H%M%S-%f')
    label=re.sub(r'[^A-Za-z0-9_-]+','-',src.stem)[:56]
    target=PROOFS/'snapshot-preview' if options.proof else OUT/'exports'/(stamp+'-'+label)
    target.mkdir(parents=True,exist_ok=options.proof)
    scene=build.setup()
    if 'FINISHED' not in bpy.ops.import_scene.gltf(filepath=str(src),import_pack_images=False):
        raise RuntimeError('Blender did not import the pose.')
    scene.frame_set(1)
    arm=next(o for o in scene.objects if o.type=='ARMATURE')
    objects=[o for o in scene.objects if o.type=='MESH' and o.parent==arm]
    assert len(objects)==len(data['meshes'])==16
    cam=build.scene_tools(scene,build.collection('A09 export camera'))
    ink.setup(scene,samples=options.samples,thickness=max(.8,options.height/1536*1.08))
    for name in views:
        build.render(scene,cam,name,target/(name+'.png'),options.height)
    report={'file':src.name,'frame':data['asset']['extras']['frame'],'views':views,
      'engine':'Cycles, custom cel materials and Freestyle','height':options.height,'samples':options.samples,
      'bones':len(arm.data.bones),'meshes':len(objects),'blender':bpy.app.version_string}
    (target/'render.json').write_text(json.dumps(report,indent=2))
    print('Finished in',target)

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--input',type=Path,required=True)
    p.add_argument('--views',default='front,turn,side')
    p.add_argument('--height',type=int,default=1536)
    p.add_argument('--samples',type=int,default=32)
    p.add_argument('--proof',action='store_true')
    run(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
