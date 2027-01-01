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
scene.frame_set(1)
objs[0].hide_render=True
render('stockings.png',(504,1125,-24),916,432,.34,.01)
objs[0].hide_render=False
def offsets(frame):
    scene.frame_set(frame)
    graph=bpy.context.evaluated_depsgraph_get()
    return [o.evaluated_get(graph) for o in objs]
for j,(frame,yaw) in enumerate([(1,0),(1,1.10),(148,.75),(172,-.88),(231,1.36)]):
    for ob in offsets(frame):
        duplicate=bpy.data.objects.new(ob.name+' pose',ob.data.copy())
        models.objects.link(duplicate)
        pos=Vector(((j-2)*.56,0,0))
        pos.z+=g.world((504,1045,0)).z
        duplicate.matrix_world=Matrix.Translation(pos)@Matrix.Rotation(yaw,4,'Z')@Matrix.Translation(-g.world((504,1045,0)))
for o in objs:o.hide_render=True
render('poses.png',(504,1045,0),768,1914)
fig=surfaces[0]
count=len(fig.faces)-len(plaid._PLEAT)*plaid._PANELS*2-1
def collisions(frame):
    snapshots=offsets(frame)
    vertices=[v.co[:] for v in snapshots[0].data.vertices]
    bvh=BVH.FromPolygons(vertices,fig.faces[1:count])
    return [len(bvh.overlap(BVH.FromPolygons([v.co[:] for v in sock.data.vertices],surface.faces))) for sock,surface in zip(snapshots[1:3],surfaces[1:3])]
result={}
for linear in [False,True]:
    for o in objs:o.modifiers[0].use_deform_preserve_volume=not linear
    label='linear' if linear else 'preserve'
    result[label]={str(n):collisions(n) for n in range(1,293)}
    print('Collisions',label,[(k,v) for k,v in result[label].items() if sum(v)>0])
(root/'checks.json').write_text(json.dumps(result,indent=2))
