"""Open the saved Blender files and exercise native controls without resaving."""
import json, sys, math
from pathlib import Path
import bpy
sys.dont_write_bytecode=True
scripts=Path(__file__).resolve().parent
sys.path[:0]=[str(scripts),str(scripts.parents[2]/'Procedural-01/generator')]
from presets import variant

def family(sex):
    """Assemble all single-field body fits without writing variant models."""
    import pilot_body
    doc=json.loads((scripts.parent/'artifacts/measurements.json').read_text('utf8'))
    cohort=doc['pilots'][sex]
    expected=None
    total=0
    for field,entries in cohort['variants'].items():
        for key in entries:
            fit=variant(cohort,field+':'+key)
            pilot_body.set_layout(sex,fit,cohort['auxiliaryMedian'])
            meshes=pilot_body.assemble(sex,fit)
            counts=[(len(o.pts),len(o.faces)) for o in meshes]
            if expected is None:expected=counts
            assert expected==counts,(sex,field,key)
            assert all(math.isfinite(x) for obj in meshes for p in obj.pts for x in p)
            assert all(abs(sum(weights.values())-1)<.001 for obj in meshes for weights in obj.skin)
            total+=1
    return dict(assemblies=total,bodyVertices=sum(n for n,_ in expected),
                checks='Finite body coordinates, consistent topology counts, normalized skin weights. No pose or collision guarantee.')

def check(path):
    bpy.ops.wm.open_mainfile(filepath=str(path),load_ui=False)
    scene=bpy.context.scene
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    assert rig.animation_data.action is None
    data=json.loads(scene['Calibration'])
    meshes=[o for o in scene.objects if o.type=='MESH' and o.parent==rig]
    assert len(meshes)==14 and sum(b.use_deform for b in rig.data.bones)==62
    assert not any(lib for lib in bpy.data.libraries)
    for obj in meshes:
        assert len(obj.data.vertices)>0
        for v in obj.data.vertices:
            assert abs(sum(gr.weight for gr in v.groups)-1)<.001
    def vertices(obj):
        graph=bpy.context.evaluated_depsgraph_get()
        return obj.evaluated_get(graph).data.vertices
    def span(obj):
        points=vertices(obj)
        return [tuple(v.co) for v in points]
    feet=[o for o in meshes if o.name.startswith('11 ')]
    floor=[round(min(v.co.z for v in vertices(o))*1000,3) for o in feet]
    assert len(feet)==2 and max(map(abs,floor))<2,floor
    pelvis=rig.pose.bones['pelvis']
    drivers={}
    for name in ('Shoulders','Chest','Waist','Hips','Thighs','Arms','Depth'):
        driven=[o for o in meshes if o.data.shape_keys and 'Fit '+name in o.data.shape_keys.key_blocks]
        assert len(driven)>=2,name
        assert pelvis[name]==0.
        rest={o.name:span(o) for o in driven}
        for value in (-1.,1.,0.):
            pelvis[name]=value
            rig.update_tag()
            bpy.context.view_layer.update()
            for obj in driven:
                key=obj.data.shape_keys.key_blocks['Fit '+name]
                assert abs(key.value-value)<1.e-5,(name,obj.name,key.value,value)
                after=span(obj)
                diff=max(abs(x-y) for a,b in zip(rest[obj.name],after) for x,y in zip(a,b))
                assert math.isfinite(diff)
                assert (diff>.00001 if value else diff<1.e-5),(name,obj.name,diff)
        drivers[name]=[o.name for o in driven]
    action=next(a for a in bpy.data.actions if a.use_fake_user and 'gesture' in a.name)
    assert round(action.frame_range[1])==292
    rig.animation_data.action=action
    def wrist(frame):
        scene.frame_set(frame)
        return rig.pose.bones['hand.R'].head.copy()
    reach=(wrist(35)-wrist(1)).length
    assert reach>.2
    assert (wrist(292)-wrist(1)).length<.002
    for frame in (1,35,73,100,148,160,172,184,231,267,292):
        scene.frame_set(frame)
        assert all(math.isfinite(x) for b in rig.pose.bones for row in b.matrix for x in row)
    return {'pilot':data['sex'],'blender':bpy.app.version_string,'skinnedMeshes':len(meshes),
            'neutralFootMinimumMm':floor,'slidersExercisedAt':[-1,1,0],'linkedMeshes':drivers,
            'waveWristTravelM':round(reach,5),'clipFrames':292,'framesSampled':11}

files=sys.argv[sys.argv.index('--')+1:]
result=[check(Path(folder)/'pose.blend') for folder in files]
for entry in result:entry['bodyOptions']=family(entry['pilot'])
print('IRIS_NATIVE '+json.dumps(result))
