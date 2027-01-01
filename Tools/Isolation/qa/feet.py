import bpy, sys, math, json, bmesh
from pathlib import Path
from mathutils import Vector as V
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parents[2]
sys.path[:0]=[str(root/'Procedural-01/generator'),str(root/'Iris-Base/calibration/scripts')]
import geometry as g
g.measurements(dict(heightCm=170.625,build=1,faceWidth=1,earSize=1))
import build,layout,pilot_feet
scene=build.setup()
models=build.collection("QA")
cam=build.scene_tools(scene,build.collection("Rig"))
for sex in ('female','male'):
    objects=[]
    for s,side in layout.SIDES:
        x=506+s*60
        layout.LEG[side][2:]=[(x,1380,9),(x+s*8,1440,-85),(x+s*13,1452,-133)]
        f=pilot_feet.make(s,side,sex)
        o=f.build(models)
        objects.append(o)
        bm=bmesh.new();bm.from_mesh(o.data)
        assert all(e.is_manifold for e in bm.edges)
        assert all(abs(sum(skin.values())-1)<.0001 for skin in f.skin)
        assert min(face.calc_area() for face in bm.faces)>1e-9
        assert max(p.y for p in f.pts)==1465
        print("CHECK",sex,side,len(f.pts),sum(len(p)-2 for p in f.faces),min(p.z for p in f.pts),max(p.z for p in f.pts), flush=True)
        leg=g.Surface("Leg."+side,"skin")
        sf=1.08 if sex=='male' else 1
        leg.loft([(h,x,d,w*sf,r*sf) for h,d,w,r in [(1280,12,23,26),(1340,11,19,22),(1360,10,18.5,21),(1373,9,20,23),(1380,9,21,24),(1389,8,20,23),(1395,7,18,21)]],N=24)
        objects.append(leg.build(models))
        bm.free()
    build.engine(scene,kind='WB',samples=4)
    scene.render.resolution_x=550
    scene.render.resolution_y=400
    for name,ang,pitch in [('front',0,0),('side',90,9),('turn',22,29),('top',0,82)]:
        target=g.world((506,1400,-48))
        a,p=math.radians(ang),math.radians(pitch)
        cam.location=target+V((math.sin(a)*math.cos(p),-math.cos(a)*math.cos(p),math.sin(p)))*2.5
        cam.rotation_euler=(target-cam.location).to_track_quat('-Z','Y').to_euler()
        cam.data.ortho_scale=.37
        scene.render.filepath=str(Path(__file__).parent/(sex+'-'+name+'.png'))
        bpy.ops.render.render(write_still=True)
    for obj in objects:bpy.data.objects.remove(obj,do_unlink=True)
