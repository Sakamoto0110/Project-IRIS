from pathlib import Path
import sys,json
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from motion import place

base=OUT if '--publish' in sys.argv else PROOFS
bpy.ops.wm.open_mainfile(filepath=str(base/'Iris-pose.blend'),load_ui=True,use_scripts=False)
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
pb=rig.pose.bones
info={'mode':bpy.context.mode,'active':rig.data.bones.active.name,'timelineMarkers':len(scene.timeline_markers),
    'animationDetached':rig.animation_data is None or rig.animation_data.action is None,
    'customWidgets':sum(bool(p.custom_shape) for p in pb),
    'boundActions':len(bpy.data.actions),
    'textHelp':len(bpy.data.texts['START HERE • Iris'].as_string())>200,
    'linkedLibraries':len(bpy.data.libraries),
    'externalImages':[i.name for i in bpy.data.images if i.source=='FILE' and not i.packed_file and i.filepath],
    'visibleBoneCollections':[c.name for c in rig.data.collections if c.is_visible],
    'views':[]}
for a in bpy.context.screen.areas:
    sp=a.spaces.active
    if a.type=='PROPERTIES':info['properties']=sp.context
    if a.type=='VIEW_3D':info['views'].append({'shading':sp.shading.color_type,'mode':sp.region_3d.view_perspective,'distance':sp.region_3d.view_distance})
p=pb['IK.Hand.R']
place(p,(241,322,-102))
p['Grip']=1.
p['Index']=-1.
pb['FACE']['Blink.L']=1.
rig.update_tag();bpy.context.view_layer.update()
for i in (1,54,280):
    scene.frame_set(i)
    p0=pb['hand.R'].head
    info[str(i)]={'wristErrorPx':(author(p0)-V((241,322,-102))).length,
        'indexBend':pb['index.1.R'].rotation_euler.x,
        'ringBend':pb['ring.1.R'].rotation_euler.x,
        'blink':next(o for o in scene.objects if o.name.startswith('02')).data.shape_keys.key_blocks['Blink.L'].value}
info['passed']=info['animationDetached'] and not info['linkedLibraries'] and not info['externalImages'] and all(
    info[str(i)]['wristErrorPx']<.1 and info[str(i)]['blink']==1 and abs(info[str(i)]['indexBend'])<.01 and info[str(i)]['ringBend']>1 for i in (1,54,280))
(base/'free-control.json').write_text(json.dumps(info,indent=2))
print(info)
assert info['passed']
