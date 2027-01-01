"""Blender entry point. Start one factory process per character."""
import argparse
import json
from pathlib import Path
import sys
import time
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
sys.path[:0]=[str(HERE),str(HERE.parent)]
import recipe
import geometry
import bpy

def run(spec,directory,previews):
    started=time.monotonic()
    geometry.measurements(spec)
    import build, character, delivery, ink, motion, skeleton, startup
    name=spec['id'].title()
    scene=build.setup()
    models=build.collection(name+' • Geometry')
    camera=build.scene_tools(scene,build.collection('Studio • lights and camera'))
    scene['Character recipe']=json.dumps(spec,sort_keys=True)
    scene['Template']='Iris biped 1'
    if spec.get('reference'):
        import blazer, plaid
        blazer.REFERENCE=plaid.REFERENCE=True
    surfaces=character.assemble(spec)
    motion.SKIRT = spec['outfit']=='blazer'
    rig=skeleton.create(build.collection(name+' • Skeleton'))
    rig.name=name+' | 3D controls'
    rig.data.name=name+' body • metric'
    objects=[s.build(models,rig) for s in surfaces]
    if spec.get('reference'):
        import projection
        projection.apply(scene,objects)
    skeleton.finish(scene,rig,objects,None)
    rig['Study']='Procedural adult character / '+name
    rig['Lengths']=f"Authoring unit = {geometry.SCALE*1000:.5f} mm"
    action=rig.animation_data.action
    action.name=name+' • gesture, reach, walk and crouch'
    assert len([b for b in rig.data.bones if b.use_deform])==62
    print('IRIS_STAGE export',flush=True)
    build.aim(scene,camera,'front',1536)
    scene.frame_set(1)
    doc=delivery.export_glb(scene,rig,directory/'actor.glb')
    assert len(doc['skins'])==1 and len(doc['skins'][0]['joints'])==62
    assert sum(len(mesh.get('weights',[])) for mesh in doc['meshes'])==21
    assert len(doc['animations'])==1
    stats={'vertices':sum(len(o.data.vertices) for o in objects),
           'triangles':sum(len(p.vertices)-2 for o in objects for p in o.data.polygons),
           'rigBones':len(rig.pose.bones),'deformingJoints':62,'morphWeights':21,
           'clip':{'frames':292,'fps':24,'markers':motion.SEQUENCE},
           'calibration':json.loads(rig['Pole fit'])}
    print('IRIS_STAGE render',flush=True)
    ink.setup(scene,12,1.08)
    if spec.get('reference'):
        projection.cel()
    for filename,pose,frame,px in previews:
        scene.frame_set(frame)
        build.aim(scene,camera,pose,px)
        scene.render.line_thickness=2.08 if pose=='face' and geometry.palette.get('skin face') else 1.
        if pose=='front':
            camera.data.ortho_scale*=1.035
        if pose=='beauty':
            camera.data.ortho_scale*=1.30
        scene.render.filepath=str(directory/filename)
        bpy.ops.render.render(write_still=True)
    scene.render.line_thickness=1.
    startup.GUIDE=(name.upper()+' · PARAMETRIC ACTOR\n'
        'The complete recipe is stored in the scene and the Recipe.json text block.\n'
        'The floor-to-skull measurement excludes hairstyle and ears. +Z is up.\n'
        'Use pose.blend for free posing and motion.blend for the 292-frame clip.\n'
        +startup.GUIDE.split('292-frame demo.\n')[1].split('The 2D A09')[0].replace("Iris'","the character's"))
    text=bpy.data.texts.new('Recipe.json')
    text.write(json.dumps(spec,indent=2))
    text.use_fake_user=True
    build.aim(scene,camera,'front',1536)
    camera.data.ortho_scale*=1.035
    scene.cycles.samples=16
    startup.prepare(scene,rig)
    print('IRIS_STAGE native',flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(directory/'motion.blend'),compress=True)
    bpy.ops.object.mode_set(mode='OBJECT')
    action.use_fake_user=True
    rig.animation_data.action=None
    scene.timeline_markers.clear()
    motion.configure(rig,'Neutral')
    rig.update_tag()
    startup.prepare(scene,rig)
    bpy.ops.wm.save_as_mainfile(filepath=str(directory/'pose.blend'),compress=True)
    import calibrate
    calibrate.capture(scene,rig,directory)
    stats['elapsed']=round(time.monotonic()-started,2)
    recipe.save(directory/'build.json',stats)
    print('IRIS_STAGE finished',flush=True)

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('directory',type=Path)
    parser.add_argument('--quick',action='store_true')
    parser.add_argument('--portrait',action='store_true')
    args=parser.parse_args(sys.argv[sys.argv.index('--')+1:])
    spec=recipe.load(args.directory/'recipe.json')
    frame=(35,1,111,267)[spec['seed']%4]
    if spec.get('reference'): frame=1
    views=[('preview.png','front',frame,700 if args.quick else 1200)]
    if args.portrait:
        views.append(('portrait.png','beauty',35,700))
        if spec.get('reference'):
            views.append(('face.png','face',1,602))
    run(spec,args.directory,views)
