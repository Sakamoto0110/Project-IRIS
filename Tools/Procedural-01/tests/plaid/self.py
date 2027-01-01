"""Verify the fitted skirt over poses and inspect the individual meshes."""
from pathlib import Path
import sys,json,math
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parent
project=root.parent.parent
sys.path.insert(0,str(project/'generator'))
import geometry as g
spec=json.loads((project/'recipes/violeta.json').read_text(encoding='utf8'))
g.measurements(spec)
import build,plaid,bpy,character,skeleton,motion
from mathutils import Matrix, Vector
from mathutils.bvhtree import BVHTree as BVH
scene=build.setup()
models=build.collection('Garments')
camera=build.scene_tools(scene,build.collection('Studio'))
build.engine(scene,'WB')
scene.render.film_transparent=False
scene.world.color=(.29,.31,.36)
character.palette(spec)
rig=skeleton.create(build.collection('Rig'))
surfaces=plaid.make()
objs=[o.build(models,rig) for o in surfaces]
motion.animate(scene,rig)
print('Tris:',[sum(len(p.vertices)-2 for p in ob.data.polygons) for ob in objs])
for o in surfaces:
    assert len(o.faces)==len(o.assign)
    assert all(abs(sum(v.values())-1)<.001 for v in o.skin)
for s in surfaces[1:3]:
    bands=sorted({round(s.pts[v].y) for p,m in zip(s.faces,s.assign) if m=='black' for v in p})
    print('Stripe boundaries',bands)
    assert len(bands)==4 and s.assign.count('black')==72
def render(name,center,h,width,yaw=0,pitch=0):
    scene.render.filepath=str(root/name)
    scene.render.resolution_x=width
    scene.render.resolution_y=h
    camera.data.ortho_scale=1.15*max(1,width/h)
    c=g.world(center)
    ray=Vector((math.sin(yaw)*math.cos(pitch),-math.cos(yaw)*math.cos(pitch),math.sin(pitch)))
    camera.location=c+ray*4.
    camera.rotation_euler=(-ray).to_track_quat('-Z','Y').to_euler()
    bpy.ops.render.render(write_still=True)

from collections import Counter
count=len(surfaces[0].faces)-len(plaid._PLEAT)*plaid._PANELS*2-1
polys=surfaces[0].faces[1:count]
for linear in [False,True]:
    objs[0].modifiers[0].use_deform_preserve_volume=not linear
    for frame in (1,148,172,219,224,231):
        scene.frame_set(frame)
        obj=objs[0].evaluated_get(bpy.context.evaluated_depsgraph_get())
        vertices=[v.co[:] for v in obj.data.vertices]
        tree=BVH.FromPolygons(vertices,polys)
        overlap=[(x,y) for x,y in tree.overlap(tree) if x<y and not set(polys[x]).intersection(polys[y])]
        rings=Counter((round(surfaces[0].pts[polys[x][0]].y),round(surfaces[0].pts[polys[y][0]].y)) for x,y in overlap)
        print('SELF:',linear,frame,len(overlap),rings.most_common(4))
    if not linear:
        scene.frame_set(231)
        render('deep.png',(504,990,0),1030,680,.48,.35)
