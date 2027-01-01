import sys,json
from pathlib import Path
sys.dont_write_bytecode=True
base=Path(__file__).resolve().parents[2]
repo=base/'Procedural-01'
sys.path[:0]=[str(repo/'generator'),str(repo),str(base/'Iris-Base/calibration/scripts')]
import geometry as g, bpy
spec=json.loads((repo/'recipes/iris.json').read_text())
g.measurements(spec)
import character,pilot_head,build,ink
character.palette(spec)
scene=build.setup()
col=build.collection('models')
cam=build.scene_tools(scene,build.collection('lights'))
sex=sys.argv[-1]
if sex not in ("male","female"): raise ValueError("Pass -- male or -- female")
for surface in pilot_head.make(spec,sex):
    print(surface.name,len(surface.pts),sum(len(p)-2 for p in surface.faces),len(surface.shapes),flush=True)
    assert all(abs(sum(w.values())-1)<1e-5 for w in surface.skin)
    surface.build(col)
import figure
for surface in (figure.neck(),figure.top(),figure.sleeve(-1,'R'),figure.sleeve(1,'L')): surface.build(col)
ink.setup(scene,2,.86)
for view in ('face','chest','medium','backhair'):
    build.render(scene,cam,view,Path(__file__).parent/(sex+'-'+view+'.png'),534)
