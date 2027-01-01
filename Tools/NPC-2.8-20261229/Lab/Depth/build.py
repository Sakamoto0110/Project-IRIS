"""Build and inspect the procedural Iris depth study, no external assets required."""
import sys, os, argparse, json, time
from pathlib import Path
sys.path.insert(0, str(Path(__file__).resolve().parent))
from geometry import *
from mathutils import Euler

def parse():
    p=argparse.ArgumentParser()
    p.add_argument('--part',choices=['face','hair','body','all','rig'],default='rig')
    p.add_argument('--render',default='')
    p.add_argument('--engine',choices=['WB','CYCLES','EEVEE'],default='WB')
    p.add_argument('--height',type=int,default=880)
    p.add_argument('--samples',type=int,default=12)
    p.add_argument('--publish',action='store_true')
    p.add_argument('--save',action='store_true')
    p.add_argument('--ink',action='store_true')
    p.add_argument('--glb',action='store_true')
    p.add_argument('--keys',default='')
    p.add_argument('--debug',action='store_true')
    return p.parse_args(sys.argv[sys.argv.index('--')+1:])

def collection(name):
    col=bpy.data.collections.new(name)
    bpy.context.scene.collection.children.link(col)
    return col

def setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    bpy.context.preferences.filepaths.save_version=0
    scene=bpy.context.scene
    scene.unit_settings.system='METRIC'
    scene.render.image_settings.file_format='PNG'
    scene.render.image_settings.color_mode='RGBA'
    scene.render.film_transparent=True
    scene.render.resolution_percentage=100
    scene.view_settings.view_transform='Standard'
    scene.view_settings.look='None'
    scene.view_settings.exposure=0
    scene.world=bpy.data.worlds.new('Soft dome')
    scene.world.use_nodes=True
    scene.world.node_tree.nodes['Background'].inputs[0].default_value=(.91,.94,1,1)
    scene.world.node_tree.nodes['Background'].inputs[1].default_value=.41
    scene.world.color=(.055,.059,.072)
    return scene

def engine(scene,kind='WB',samples=12):
    scene.render.use_freestyle=False
    scene.view_settings.exposure=0 if kind=='WB' else -.43
    if kind=='WB':
        scene.render.engine='BLENDER_WORKBENCH'
        sh=scene.display.shading
        sh.light='STUDIO'
        sh.studio_light='paint.sl'
        sh.color_type='MATERIAL'
        sh.show_cavity=True
        sh.cavity_type='WORLD'
        sh.curvature_ridge_factor=.35
        sh.curvature_valley_factor=.45
        sh.cavity_ridge_factor=.15
        sh.cavity_valley_factor=.65
        sh.show_object_outline=False
        sh.show_shadows=False
        sh.show_specular_highlight=False
        scene.display.render_aa='8'
    elif kind=='CYCLES':
        scene.render.engine='CYCLES'
        scene.cycles.samples=samples
        scene.cycles.max_bounces=3
        scene.cycles.use_denoising=True
        scene.cycles.device='CPU'
        scene.render.threads_mode='FIXED'
        scene.render.threads=4
    else:
        scene.render.engine='BLENDER_EEVEE'
        scene.eevee.taa_render_samples=samples

def scene_tools(scene,col):
    cam=bpy.data.cameras.new('Portrait • orthographic')
    cam.type='ORTHO'
    camera=bpy.data.objects.new('A09 registration',cam)
    col.objects.link(camera)
    scene.camera=camera
    def area(name,pt,energy,size,color):
        lamp=bpy.data.lights.new(name,'AREA')
        lamp.energy=energy
        lamp.shape='DISK'
        lamp.size=size
        lamp.color=color
        obj=bpy.data.objects.new(name,lamp)
        col.objects.link(obj)
        obj.location=pt
        obj.rotation_euler=(V((0,0,1.2))-obj.location).to_track_quat('-Z','Y').to_euler()
    area('Overhead softbox',(-2.4,-3.4,3.8),175,3.1,(1,.915,.85))
    area('Eye fill',(2.7,-2,2.0),88,3,(.83,.92,1))
    area('Edge',(1.1,2.1,3.6),212,2.5,(1,.805,.74))
    col.hide_select=True
    return camera

def aim(scene,cam,kind='front',height=880):
    # name, authoring center, vertical span, width ratio, azimuth, elevation
    views={
      'front':((512,768,0),1536,2/3,0,0),
      'hello':((209,199,-110),200,1,0,0),
      'knuckle':((209,199,-110),200,1,-36,1),
      'thumb':((209,199,-110),200,1,49,-10),
      'collar':((508,346,-15),220,1,5,16),
      'squat':((506,863,142),458,1,38,4),
      'back':((512,768,0),1536,2/3,180,0),
      'side':((512,768,0),1536,2/3,90,0),
      'turn':((512,768,0),1536,2/3,35,1.5),
      'profile':((508,187,0),301,1,86,0),
      'face':((508,187,0),301,1,0,0),
      'beauty':((508,202,0),333,1,31,4),
      'backhair':((508,187,0),335,1,155,7),
      'low':((508,189,0),310,1,-29,-8),
      'chest':((508,382,0),720,.86,0,0),
      'medium':((508,420,0),860,1,28,4),
      'palms':((506,723,-5),375,1.18,0,0),
      'hand':((350,805,-5),168,1,26,4),
      'wristr':((350,805,-5),168,1,0,0),
      'shoe':((500,1380,-37),228,1.2,26,20)
    }
    ctr,span,ratio,yaw,pitch=views[kind]
    yaw,pitch=m.radians(yaw),m.radians(pitch)
    direction=V((m.sin(yaw)*m.cos(pitch),-m.cos(yaw)*m.cos(pitch),m.sin(pitch)))
    cam.location=world(ctr)+direction*5.5
    cam.rotation_euler=(-direction).to_track_quat('-Z','Y').to_euler()
    cam.data.ortho_scale=span*SCALE*max(1,ratio)
    scene.render.resolution_x=round(height*ratio)
    scene.render.resolution_y=height

def render(scene,camera,kind,path,height):
    aim(scene,camera,kind,height)
    scene.render.filepath=str(path)
    print('Rendering',path,flush=True)
    bpy.ops.render.render(write_still=True)

def build_meshes(part):
    from face import face_skin,expressions,ears
    surfaces=[]
    if part!='body':
        surfaces.extend([face_skin(),expressions(),*ears()])
        if part!='face':
            from hair import bob
            surfaces.extend(bob())
    if part in ['body','all','rig']:
        from figure import figure
        surfaces.extend(figure())
    return surfaces

def run(opts):
    start=time.perf_counter()
    scene=setup()
    models=collection('Iris • Geometry')
    tools=collection('Studio • lights and camera')
    camera=scene_tools(scene,tools)
    rig=None
    if opts.part=='rig':
        import skeleton
        rig=skeleton.create(collection('Iris • Skeleton'))
    meshes=build_meshes(opts.part)
    objects=[s.build(models,rig) for s in meshes]
    print('Geometry in %.2fs'% (time.perf_counter()-start),
      sum(len(s.pts) for s in meshes),'vertices',sum(len(s.faces) for s in meshes),'polygons',len(meshes),'meshes',flush=True)
    if rig:
        skeleton.finish(scene,rig,objects,opts)
        if opts.debug:
            import diagnostic
            diagnostic.report(scene,rig,objects,PROOFS/'checks.json')
    if opts.keys:
        for pair in opts.keys.split(','):
            key,value=pair.split('=')
            for obj in objects:
                if obj.data.shape_keys and key in obj.data.shape_keys.key_blocks:
                    obj.data.shape_keys.key_blocks[key].value=float(value)
    engine(scene,opts.engine,opts.samples)
    frames=opts.render.split(',') if opts.render else []
    for view in frames:
        spec=view.split(':')
        kind=spec[0]
        if len(spec)>1: scene.frame_set(int(spec[1]))
        dest=OUT/'renders' if opts.publish else PROOFS
        render(scene,camera,kind,dest/(view.replace(':','-')+'.png'),opts.height)
    aim(scene,camera,'front',1536)
    if rig:
        scene.frame_set(1)
    # Keep portable Principled colors for GLB. Install the Blender-specific
    # cel material and Freestyle pass only after writing interchange geometry.
    if opts.glb:
        from delivery import export_glb
        export_glb(scene,rig,(OUT if opts.publish else PROOFS)/'Iris-depth.glb')
    if opts.ink:
        from ink import setup as setup_ink
        setup_ink(scene,max(24,opts.samples),1.1)
    if opts.save:
        if rig:
            from startup import prepare
            prepare(scene,rig)
        bpy.ops.wm.save_as_mainfile(filepath=str((OUT if opts.publish else PROOFS)/'Iris-depth.blend'),compress=True)
    if opts.save and rig:
        from motion import configure
        rig.animation_data.action.use_fake_user=True
        rig.animation_data.action=None
        scene.timeline_markers.clear()
        configure(rig,'Neutral')
        rig.update_tag()
        prepare(scene,rig)
        bpy.ops.wm.save_as_mainfile(filepath=str((OUT if opts.publish else PROOFS)/'Iris-pose.blend'),compress=True)
    print('Done %.2fs'%(time.perf_counter()-start))

if __name__=='__main__':
    run(parse())
