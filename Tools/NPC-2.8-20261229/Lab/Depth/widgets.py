"""Test the trim rig and draw a front-projected, renderable control map."""
import bpy, sys, json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
import dashboard,build

base=OUT if '--publish' in sys.argv else PROOFS
bpy.ops.wm.open_mainfile(filepath=str(base/'Iris-pose.blend'),load_ui=False,use_scripts=False)
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
pb=rig.pose.bones
face=next(o for o in scene.objects if o.name.startswith('02')).data.shape_keys.key_blocks
def snapshot():
    return {**{k.name:float(k.value) for k in face if k.name!='Basis'},
      **{k.name:tuple(float(z) for z in k.rotation_quaternion if True) if k.rotation_mode=='QUATERNION' else tuple(float(z) for z in k.rotation_euler)
          for k in pb if any(k.name.startswith(prefix+'.') for prefix in ('thumb','index','middle','ring','little'))}}
def same(a,b):return a==b
initial=snapshot()
checks=[]
for side in dashboard.COLS:
    for name in dashboard.ROWS[side]:
        ctrl=pb[dashboard.key(side,name)]
        ctrl.location.x=dashboard.SPAN*SCALE
        rig.update_tag();bpy.context.view_layer.update()
        actual=snapshot()
        changed=[k for k in initial if not same(initial[k],actual[k])]
        dx=(ctrl.head-ctrl.bone.head_local).x/SCALE
        checks.append({'widget':ctrl.name,'dx':dx,'changed':changed})
        ctrl.location.x=0
        rig.update_tag();bpy.context.view_layer.update()
        assert snapshot()==initial,ctrl.name
passed=all(x['changed'] and abs(x['dx']-dashboard.SPAN)<.01 for x in checks)
(base/'sliders.json').write_text(json.dumps({'passed':passed,'total':len(checks),'rows':checks},indent=2))
print('Sliders',len(checks),'passed',passed,'failures',[x for x in checks if not x['changed']])
assert passed
# Copy native control wires to a separate render-only diagram in memory.
if bpy.context.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
guide=build.collection('Control diagram')
group={}
for bone in pb:
    shape=bone.custom_shape
    if not shape:continue
    if not any(c.is_visible for c in bone.bone.collections):continue
    israil=bone.name.startswith('Panel.')
    isslider=bone.name.startswith('Slide.')
    t='gold' if bone.name.endswith('.R') else 'accent' if bone.name.endswith('.L') else 'white'
    key=(t,'rail' if israil else 'slide' if isslider else 'body')
    if key not in group:
        cu=bpy.data.curves.new('Diagram '+str(key),'CURVE')
        cu.dimensions='3D';cu.resolution_u=1;cu.bevel_depth=(.82 if israil else 1.45 if isslider else 1.12)*SCALE;cu.bevel_resolution=1
        cu.materials.append(material(t))
        obj=bpy.data.objects.new('Guide • '+str(key),cu);guide.objects.link(obj)
        group[key]=cu
    cu=group[key]
    for e in shape.data.edges:
        line=cu.splines.new('POLY');line.points.add(1)
        for ix,v in enumerate(e.vertices):
            p=bone.matrix@(shape.data.vertices[v].co+bone.custom_shape_translation)
            p.y=-.62 if israil else -.64
            line.points[ix].co=(*p,1)
build.engine(scene)
scene.display.shading.light='FLAT'
scene.display.shading.show_cavity=False
scene.display.shading.background_type='WORLD'
scene.render.film_transparent=False
scene.world.color=(.018,.029,.033)
build.render(scene,scene.camera,'front',base/'Controls.png',1920 if '--publish' in sys.argv else 1180)
