"""Reimport the binary interchange file in a fresh scene and compare to native playback."""
import sys,json,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
import build
from delivery import read_glb
import numpy as np

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--publish',action='store_true')
    p.add_argument('--debug',action='store_true')
    p.add_argument('--height',type=int,default=680)
    opts=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    base=OUT if opts.publish else PROOFS
    filename=base/'Iris-depth.glb'
    info=read_glb(filename)
    scene=build.setup()
    scene.render.fps=24
    assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(filename),import_pack_images=False)
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    print(len(rig.data.bones),'imported joints')
    for obj in scene.objects:
        if obj.type=='MESH':
            print(obj.name,len(obj.data.vertices),len(obj.vertex_groups),'groups')
            if obj.data.shape_keys:
                print('Keys',list(obj.data.shape_keys.key_blocks.keys()))
    print('Actions:',[(a.name,tuple(a.frame_range)) for a in bpy.data.actions])
    scene.frame_set(0)
    print('Bones:',list(rig.data.bones.keys())[:24])
    for f in [0,1,34,42,62,85,110,147,230]:
        scene.frame_set(f)
        print('Frame',f,'wrist',tuple(round(x,2) for x in author(rig.matrix_world@rig.pose.bones['hand.R'].head)))
        for obj in scene.objects:
            if obj.type=='MESH' and obj.data.shape_keys and 'Open' in obj.data.shape_keys.key_blocks:
                keys=obj.data.shape_keys.key_blocks
                print('Open',round(keys['Open'].value,3),'R blink',round(keys['Blink.R'].value,3))
    if opts.debug:
        cam=build.scene_tools(scene,build.collection('Interchange test'))
        build.engine(scene)
        for frame,kind in [(35,'front'),(43,'beauty'),(63,'hello'),(86,'turn'),(148,'side'),(231,'turn')]:
            scene.frame_set(frame)
            build.render(scene,cam,kind,PROOFS/f'interchange-{kind}-{frame}.png',opts.height)
    return scene

if __name__=='__main__':main()
