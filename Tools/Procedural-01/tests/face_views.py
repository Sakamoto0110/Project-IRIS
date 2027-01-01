"""Render equal front camera views for the face fit. Run in Blender."""
from pathlib import Path
import sys,json,bpy
ROOT=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(ROOT/'generator'),str(ROOT)]
sys.dont_write_bytecode=True
import geometry
args=sys.argv[sys.argv.index('--')+1:]
base=Path(args[0]).resolve()
out=Path(args[1]).resolve()
out.mkdir(parents=True,exist_ok=True)
bpy.ops.wm.open_mainfile(filepath=str(base/'motion.blend'),use_scripts=False)
scene=bpy.context.scene
geometry.measurements(json.loads(scene['Character recipe']))
import build
scene.cycles.samples=6
for kind,n in [('face',1),('face',11),('beauty',35),('profile',1)][:1 if '--front' in args else 4]:
    scene.frame_set(n)
    build.aim(scene,scene.camera,kind,602)
    scene.render.filepath=str(out/(kind+'-'+str(n)+'.png'))
    bpy.ops.render.render(write_still=True)
