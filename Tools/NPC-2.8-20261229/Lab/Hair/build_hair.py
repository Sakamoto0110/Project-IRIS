"""Make an isolated alternate cut from the frozen Iris pose/animation sources."""
import sys
from pathlib import Path
HERE=Path(__file__).resolve().parent
sys.path.insert(0,str(HERE.parent/'Depth'))
sys.path.insert(0,str(HERE))
import geometry,build,delivery
import bob

ALT=HERE.parents[1]/'artifacts'/'Depth-Hair'
ALT.mkdir(exist_ok=True)
# Do not touch the source rig, reference materials or frozen proof outputs.
sys.modules['hair']=bob
import skeleton,chains
geometry.PROOFS=build.PROOFS=skeleton.PROOFS=HERE/'proofs'
create=skeleton.create
def rig_with_hair(col):
    return chains.build_bones(create(col))
skeleton.create=rig_with_hair
build.OUT=ALT
build.PROOFS=HERE/'proofs'
import os, json, importlib.util, startup, bpy
spec=importlib.util.spec_from_file_location('iris_live',ALT/'IrisHair.py')
native=importlib.util.module_from_spec(spec)
spec.loader.exec_module(native)
finish=skeleton.finish
prepare=startup.prepare
opts=build.parse()
target=ALT if opts.publish else build.PROOFS
def bake(scene,rig,meshes,options):
    finish(scene,rig,meshes,options)
    status=native.bake(scene,rig)
    print('Hair bake',str(status)[:180],flush=True)
    if opts.save:
        (target/'bake.json').write_text(json.dumps(status,indent=2))
        text=bpy.data.texts.load(str(ALT/'IrisHair.py'),internal=True)
        text.name='IrisHair.py';text.use_module=False;text.use_fake_user=True

def setup(scene,rig):
    demo=bool(rig.animation_data and rig.animation_data.action)
    if not demo:
        for b in rig.pose.bones:
            if b.name.startswith('Hair.'):b.rotation_quaternion=(1,0,0,0)
        rig.update_tag()
    prepare(scene,rig)
    notes=bpy.data.texts.get('START HERE • Iris')
    if notes:
        msg=notes.as_string();notes.clear()
        notes.write('HAIR / IRIS A09\n'+('The clip includes baked hair. Use the pose file for interactive controls.\n' if demo else 'For optional live dynamics, run the embedded IrisHair.py via Alt+P in the Scripting tab.\n')+'Show 09 · Hair dynamics for manual controls.\n\n'+msg)
    for screen in bpy.data.screens:
        for area in screen.areas:
            if area.type=='TEXT_EDITOR' and not demo:
                area.spaces.active.text=bpy.data.texts['IrisHair.py']
    bpy.context.view_layer.update()
skeleton.finish=bake
startup.prepare=setup
label=os.environ.get('IRIS_BENCH_VARIANT')
if label:
    assert label in ['baseline','light','medium','dense','extreme','crowd'] and not opts.save and not opts.publish and opts.glb
    folder=HERE/'density'
    folder.mkdir(exist_ok=True)
    export=delivery.export_glb
    def variant(scene,rig,path):return export(scene,rig,folder/(label+'.glb'))
    delivery.export_glb=variant
if opts.publish:
    bpy.context.preferences.filepaths.save_version=0
    (ALT/'renders').mkdir(exist_ok=True)
build.run(opts)
