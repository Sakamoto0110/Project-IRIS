"""Native file verification, glTF playback export and diagnostics."""
import argparse,sys,json,struct
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
import build

def read_glb(path):
    with open(path,'rb') as f:
        header,version,total,size,kind=struct.unpack('<4s4I',f.read(20))
        assert header==b'glTF' and version==2 and total==path.stat().st_size
        assert kind==0x4E4F534A
        return json.loads(f.read(size))

def export_glb(scene,rig,path):
    """Restore portable base colors when re-exporting a native cel file in memory."""
    swaps={}
    for mesh in [o.data for o in scene.objects if o.type=='MESH' and o.parent==rig]:
        for i,mat in enumerate(mesh.materials):
            if not mat or not mat.name.startswith('Iris / ') or mat.node_tree.nodes.get('Principled BSDF'):continue
            if mat not in swaps:
                key=mat.name.split(' / ')[-1]
                mat.name='Cel / '+key
                swaps[mat]=material(key)
            mesh.materials[i]=swaps[mat]
    for mesh in [o.data for o in scene.objects if o.type=='MESH' and o.parent==rig]:
        for i,mat in enumerate(mesh.materials):
            if mat in swaps:mesh.materials[i]=swaps[mat]
    scene.frame_set(1)
    bpy.ops.object.mode_set(mode='OBJECT')
    bpy.ops.object.select_all(action='DESELECT')
    rig.select_set(True)
    for obj in scene.objects:
        if obj.parent==rig and obj.type=='MESH':obj.select_set(True)
    bpy.context.view_layer.objects.active=rig
    options=dict(filepath=str(path),export_format='GLB',use_selection=True,
        export_texcoords=False,export_normals=True,export_materials='EXPORT',
        export_cameras=False,export_lights=False,export_extras=False,
        export_animations=True,export_animation_mode='SCENE',
        export_force_sampling=True,export_bake_animation=True,export_frame_range=True,
        export_frame_step=1,export_def_bones=True,export_optimize_animation_size=True,
        export_skins=True,export_morph=True,export_morph_normal=False,
        export_morph_animation=True,export_rest_position_armature=True,
        export_yup=True)
    result=bpy.ops.export_scene.gltf(**options)
    assert 'FINISHED' in result
    g=read_glb(path)
    print('GLB',path.name,'bytes',path.stat().st_size)
    print('GLB',len(g['meshes']),'meshes',len(g.get('skins',[])),'skins',len(g.get('nodes',[])),'nodes')
    for a in g.get('animations',[]):
        chans=a.get('channels',[])
        print('Clip',a.get('name'),'channels',len(chans),'shape channels',sum(1 for c in chans if c['target']['path']=='weights'))
    return g

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--publish',action='store_true')
    p.add_argument('--glb',action='store_true')
    p.add_argument('--debug',action='store_true')
    p.add_argument('--render',default='')
    p.add_argument('--height',type=int,default=650)
    p.add_argument('--engine',choices=['WB','CYCLES','EEVEE','INK'],default='WB')
    p.add_argument('--samples',type=int,default=16)
    opts=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    root=OUT if opts.publish else PROOFS
    bpy.ops.wm.open_mainfile(filepath=str(root/'Iris-depth.blend'),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    bpy.context.view_layer.objects.active=rig
    print('Reopened',rig.name,len(rig.pose.bones),'bones')
    if opts.debug:
        from diagnostic import report
        report(scene,rig,[obj for obj in scene.objects if obj.type=='MESH'],root/'checks.json',True)
    if opts.glb:export_glb(scene,rig,root/'Iris-depth.glb')
    if opts.render:
        if opts.engine=='INK':
            assert scene.render.use_freestyle and scene.render.engine=='CYCLES'
            scene.cycles.samples=opts.samples
        else:build.engine(scene,opts.engine,opts.samples)
        for view in opts.render.split(','):
            kind,frame=view.split(':')
            scene.frame_set(int(frame))
            build.render(scene,scene.camera,kind,(OUT/'renders' if opts.publish else root)/(('ink-' if opts.engine=='INK' else '')+kind+'-'+frame+'.png'),opts.height)

if __name__=='__main__':main()
