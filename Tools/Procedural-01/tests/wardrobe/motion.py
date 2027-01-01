from pathlib import Path
import sys
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[1]/'generator'))
import geometry as g
g.measurements({'heightCm':171.,'build':1.08,'faceWidth':.93,'earSize':1.})
import build, wardrobe, bpy, math, skeleton, os
scene=build.setup()
camera=build.scene_tools(scene,build.collection('Testing studio'))
build.engine(scene)
scene.display.shading.show_backface_culling=True
for i,name in enumerate(('flight','atelier','varsity')):
    surfaces=wardrobe.make(name)
    col=build.collection(name)
    rig=skeleton.create(col)
    objects=[s.build(col,rig) for s in surfaces]
    skeleton.finish(scene,rig,objects,None)
    rig.location.x=(i-1)*.70
    rig.show_in_front=False
    rig.hide_render=True
camera.location=g.V((.4,-5,1.16))
camera.rotation_euler=(-camera.location+g.V((0,0,1.1))).to_track_quat('-Z','Y').to_euler()
camera.data.ortho_scale=2.13
scene.render.resolution_x=1460
scene.render.resolution_y=760
for frame in [35,148,231,267]:
    scene.frame_set(frame)
    scene.render.filepath=str(root/f'frame{frame}.png')
    bpy.ops.render.render(write_still=True)
