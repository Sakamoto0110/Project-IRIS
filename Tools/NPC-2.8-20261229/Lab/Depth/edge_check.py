"""Inspect evaluated topology for duplicate edges or tiny elements that confuse Freestyle."""
import sys,collections
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
base=OUT if '--publish' in sys.argv else PROOFS
bpy.ops.wm.open_mainfile(filepath=str(base/'Iris-depth.blend'),load_ui=False,use_scripts=False)
scene=bpy.context.scene
dg=bpy.context.evaluated_depsgraph_get()
for ob in scene.objects:
    if ob.type!='MESH':continue
    e=ob.evaluated_get(dg)
    me=e.data
    me.calc_loop_triangles()
    pairs=collections.defaultdict(list)
    coords=[tuple(round(v,6) for v in vert.co) for vert in me.vertices]
    coords_map={i:j for j,i in enumerate(dict.fromkeys(coords))}
    collapsed={i:coords_map[a] for i,a in enumerate(coords)}
    merged=len(me.vertices)-len(set(collapsed.values()))
    for k,t in enumerate(me.loop_triangles):
        v=[collapsed[i] for i in t.vertices]
        for j in range(3):
            a,b=v[j],v[(j+1)%3]
            pairs[(a,b)].append((k,t.polygon_index))
    dup=[(a,b,items) for (a,b),items in pairs.items() if len(items)>1]
    print(ob.name, 'duplicates',len(dup),'coincident',merged)
    for i,j,items in dup[:5]:
        print(i,j,items, author(me.vertices[i].co),author(me.vertices[j].co))
    for k in [(760,720),(759,799),(5471,5513),(5511,5551)]:
        if k in pairs: print('match',k,items if False else pairs[k],author(me.vertices[k[0]].co))
