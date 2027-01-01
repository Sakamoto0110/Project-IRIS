"""Topology and weight audit for the 3D skinned model."""
import sys, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
root=OUT if '--publish' in sys.argv else PROOFS
bpy.ops.wm.open_mainfile(filepath=str(root/'Iris-depth.blend'),load_ui=False,use_scripts=False)
scene=bpy.context.scene
report={}
for ob in scene.objects:
    if ob.type!='MESH':continue
    bm=bmesh.new()
    bm.from_mesh(ob.data)
    dup=[e for e in bm.edges if len(e.link_faces)>2]
    nonorient=[e for e in bm.edges if e.is_manifold and not e.is_contiguous]
    border=[e for e in bm.edges if e.is_boundary]
    isolated=[v for v in bm.verts if not v.link_faces]
    deg=[f for f in bm.faces if f.calc_area()<1.e-14]
    failed=[v for v in ob.data.vertices if abs(sum(g.weight for g in v.groups)-1.)>.0001]
    nmax=max(len(v.groups) for v in ob.data.vertices)
    info=dict(vertices=len(bm.verts),faces=len(bm.faces),seamBoundary=len(border),
             multiFaceEdges=len(dup),conflictingOrientation=len(nonorient),isolatedVertices=len(isolated),
             zeroAreaFaces=len(deg),unnormalizedWeights=len(failed),maxWeightsPerVertex=nmax)
    report[ob.name]=info
    print(ob.name,[info[k] for k in info])
    if dup or nonorient:
        for e in (dup+nonorient)[:12]:
            print([(v.index,tuple(round(x,1) for x in author(v.co))) for v in e.verts],len(e.link_faces))
    bm.free()
print('Style filters',[x for x in dir(bpy.types.FreestyleLineSet.bl_rna) if 'face' in x])
print('Settings',list(bpy.types.FreestyleLineSet.bl_rna.properties.keys()))
(root/'topology.json').write_text(json.dumps(report,indent=2))
