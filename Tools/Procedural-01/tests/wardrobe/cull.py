from pathlib import Path
import sys
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parents[1]/'generator'))
import build, geometry as g, wardrobe, bpy, math
scene=build.setup()
camera=build.scene_tools(scene,build.collection('Testing studio'))
build.engine(scene)
scene.display.shading.show_backface_culling = True
for i,name in enumerate(('flight','atelier','varsity')):
    surfaces=wardrobe.make(name)
    for m in surfaces:
        assert len(m.faces)==len(m.assign)
        assert all(abs(1-sum(w.values()))<1e-6 for w in m.skin)
        assert all(a in g.palette for a in m.assign)
    print(name,len(surfaces),sum(len(x.pts) for x in surfaces))
    col=build.collection(name)
    objects=[s.build(col) for s in surfaces]
    for obj in objects:obj.location.x+=(i-1)*.55
def render(name,angle,zoom,alt):
    camera.location=g.V((5*math.sin(angle),-5*math.cos(angle),alt))
    camera.rotation_euler=(-camera.location+g.V((0,0,alt))).to_track_quat('-Z','Y').to_euler()
    camera.data.ortho_scale=zoom
    scene.render.resolution_x=1480
    scene.render.resolution_y=850 if zoom<1.8 else 1250
    scene.render.filepath=str(root/(name+'.png'))
    bpy.ops.render.render(write_still=True)
render('cullFront',0,1.57,1.17)
render('cullBack',math.pi,1.58,1.17)
render('side',1.3,1.75,1.14)
