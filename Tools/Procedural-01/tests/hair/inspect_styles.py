import sys,math
from pathlib import Path
sys.dont_write_bytecode=True
root=Path(__file__).resolve().parent
sys.path.insert(0,str(root.parent.parent/'generator'))
import build, face, hairstyles, bpy
from geometry import *
from mathutils import Matrix
scene=build.setup()
models=build.collection('Models')
camera=build.scene_tools(scene,build.collection('Studio'))
build.engine(scene,'WB')
scene.render.resolution_x=1280
scene.render.resolution_y=1240
scene.render.filepath=str(root/'styles.png')
scene.render.film_transparent=False
scene.world.color=(.43,.46,.52)
camera.location=(0,-6,1.62)
camera.rotation_euler=(m.pi/2,0,0)
camera.data.ortho_scale=1.69
head=[face.face_skin(),face.expressions(),*face.ears()]
for row,style in enumerate(['bob','pixie','ponytail','braids']):
    hair=hairstyles.make(style,82)
    print('STYLE',style,sum(len(s.pts) for s in hair),sum(sum(len(f)-2 for f in s.faces) for s in hair))
    for s in hair:
        assert all(tuple(w)==('head',) for w in s.skin)
        assert all(math.isfinite(k) for v in s.pts for k in v)
        assert set(s.assign).issubset(palette)
    for s in head+hair:
        ob=s.build(models)
        for col,yaw in enumerate([0,42,-83,166]):
            if not col: clone=ob
            else:
                clone=ob.copy()
                models.objects.link(clone)
            pivot=world((508,185,0))
            clone.matrix_world=Matrix.Translation(V((-.62+col*.39,0,2.22-.4*row)))@Matrix.Rotation(math.radians(yaw),4,'Z')@Matrix.Translation(-pivot)
bpy.ops.render.render(write_still=True)
