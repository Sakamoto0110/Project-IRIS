from pathlib import Path
import sys, math
root=Path(__file__).resolve().parent
sys.dont_write_bytecode=True
sys.path.insert(0,str(root.parents[1]/'generator'))
import geometry as g, bpy, build, blazer, skeleton
g.palette.update({'teal':'c9c9cf','gold':'7a4ba3','navy':'4a4a52','purple':'7a4ba3','shirt':'ffffff','white':'ffffff','black':'222222'})
scene=build.setup()
camera=build.scene_tools(scene,build.collection('Test'))
build.engine(scene)
scene.display.shading.show_backface_culling = True
col=build.collection('Suit')
rig=skeleton.create(col)
surfs=blazer.make()
for surf in surfs:
    assert len(surf.assign)==len(surf.faces)
    assert all(a in g.palette for a in surf.assign)
    assert all(abs(sum(w.values())-1)<1e-5 for w in surf.skin)
print('top vertices',sum(len(s.pts) for s in surfs))
if (root.parents[1]/'generator'/'plaid.py').exists():
    import plaid
    surfs.extend(plaid.make())
obs=[s.build(col,rig) for s in surfs]
skeleton.finish(scene,rig,obs,None)
def render(name,frame,yaw,width,height,row,pitch=0):
    angle=math.radians(yaw)
    scene.frame_set(frame)
    camera.location=g.V((5*math.sin(angle),-5*math.cos(angle),row+pitch))
    camera.rotation_euler=(-camera.location+g.V((0,0,row))).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=width
    scene.render.resolution_x=800
    scene.render.resolution_y=height
    scene.render.filepath=str(root/(name+'.png'))
    bpy.ops.render.render(write_still=True)
render('detail',1,0,.53,780,1.29)
render('wave',35,16,.68,790,1.32)
render('step',148,43,.64,790,1.17)
render('bend',231,0,.67,790,1.07)
render('back',267,161,.68,790,1.24)
