"""Run with blender -b --factory-startup --disable-autoexec --python-exit-code 1 --python tests/native.py."""
import sys
sys.dont_write_bytecode = True
import json
from pathlib import Path
from hashlib import sha256
import bpy

ROOT = Path(__file__).resolve().parents[1]
BASE = ROOT / 'artifacts' / (sys.argv[sys.argv.index('--')+1] if '--' in sys.argv else 'violeta')
BUILD = json.loads((BASE / 'build.json').read_text())
FRAMES = range(1,293)
FILES = ('pose.blend','motion.blend','actor.glb')


def fingerprints():
    return {name: sha256((BASE / name).read_bytes()).hexdigest() for name in FILES}


def inspect(name):
    native = name.endswith('.blend')
    animated = name != 'pose.blend'
    if native:
        bpy.ops.wm.open_mainfile(filepath=str(BASE/name), load_ui=True, use_scripts=False)
    else:
        bpy.ops.wm.read_factory_settings(use_empty=True)
        bpy.context.scene.render.fps=24
        result=bpy.ops.import_scene.gltf(filepath=str(BASE/name))
        assert result=={'FINISHED'}
    scene=bpy.context.scene
    scene.frame_set(1)
    [rig]=[o for o in scene.objects if o.type=='ARMATURE']
    pb=rig.pose.bones
    widgets={p.custom_shape for p in pb if p.custom_shape}
    body=[o for o in scene.objects if o.type=='MESH' and len(o.data.polygons) and o not in widgets]
    assert body and all(o.visible_get() and not o.hide_render for o in body)
    assert all(any(m.type=='ARMATURE' and m.object==rig for m in o.modifiers) for o in body)
    assert all(o.vertex_groups for o in body)
    keys={k.name:k for o in body if o.data.shape_keys for k in o.data.shape_keys.key_blocks[1:]}
    assert len(keys)==BUILD['morphWeights']
    assert sum(b.use_deform for b in rig.data.bones)==BUILD['deformingJoints']
    assert not bpy.data.libraries and not bpy.utils.blend_paths(absolute=True,packed=False,local=True)
    action=rig.animation_data and rig.animation_data.action
    assert bool(action)==animated
    result=dict(bones=len(pb),deform=sum(b.use_deform for b in rig.data.bones),
                visibleBoundMeshes=len(body),morphs=len(keys),externalFiles=0,
                action=action.name if action else None,markers=len(scene.timeline_markers))
    if native:
        assert len(pb)==BUILD['rigBones']
        assert rig.mode=='POSE' and rig.visible_get() and rig.data.bones.active.name=='IK.Hand.R'
        assert json.loads(bpy.data.texts['Recipe.json'].as_string())==json.loads(scene['Character recipe'])
        sliders=[p for p in pb if p.name.startswith('Slide.')]
        assert len(sliders)==23 and all(p.custom_shape for p in sliders)
        visible=rig.data.collections['08 · Front sliders'].is_visible
        assert visible != animated
        ik=[c for p in pb for c in p.constraints if c.type=='IK']
        assert len(ik)==4 and all(c.target==rig and c.pole_target==rig and c.chain_count==2 and c.is_valid for c in ik)
        assert all(pb[c.subtarget].custom_shape and pb[c.pole_subtarget].custom_shape for c in ik)
        result.update(frontSliders=len(sliders),slidersVisible=visible,activeControl=rig.data.bones.active.name,
                      inverseKinematics=len(ik),controlWidgets=sum(bool(p.custom_shape) for p in pb))
    if animated:
        result['actionRange']=list(action.frame_range)
        assert scene.render.fps==24 and abs(action.frame_range[1]-292)<.01
        if native:
            assert len(scene.timeline_markers)==len(BUILD['clip']['markers'])
        samples=[]
        for frame in FRAMES:
            scene.frame_set(frame)
            samples.append((rig.matrix_world@pb['hand.R'].head.copy(),keys['Blink.R'].value))
        result.update(wristTravelFromRestM=max((w-samples[0][0]).length for w,_ in samples),
                      blinkRange=[min(b for _,b in samples),max(b for _,b in samples)])
        assert result['wristTravelFromRestM']>.2 and result['blinkRange'][1]>.85
        return result,samples
    # Edits here are memory-only. Opening the next file drops the in-memory state.
    hand=pb['IK.Hand.R']
    wrist=pb['hand.R'].head.copy()
    angle=pb['index.2.R'].rotation_euler.x
    hand.location.y-=.015
    hand['Grip']=.98
    pb['FACE']['Smile']=.82
    pb['FACE']['Blink.L']=.95
    rig.update_tag()
    bpy.context.view_layer.update()
    travel=(pb['hand.R'].head-wrist).length
    bend=abs(pb['index.2.R'].rotation_euler.x-angle)
    assert travel>.005 and bend>.3 and keys['Smile'].value>.8 and keys['Blink.L'].value>.9
    result.update(ikWristDisplacementM=travel,fingerBendRad=bend,smile=keys['Smile'].value,blink=keys['Blink.L'].value)
    return result,None


before=fingerprints()
assert before['actor.glb']==BUILD['sha256']
pose,_=inspect(FILES[0])
motion,reference=inspect(FILES[1])
glb,imported=inspect(FILES[2])
assert before==fingerprints()
report=dict(blender=bpy.app.version_string,sha256=before,pose=pose,motion=motion,glb=glb,
            firstFrame=FRAMES.start,lastFrame=FRAMES.stop-1,sampleCount=len(FRAMES),maxWristDifferenceM=max((a-c).length for (a,b),(c,d) in zip(reference,imported)),
            maxBlinkDifference=max(abs(b-d) for (a,b),(c,d) in zip(reference,imported)))
print(json.dumps(report))
assert report['maxWristDifferenceM']<1e-4 and report['maxBlinkDifference']<1e-4
(ROOT/'evidence'/('native-'+BASE.name+'.json')).write_text(json.dumps(report,indent=2)+'\n',encoding='utf-8')
