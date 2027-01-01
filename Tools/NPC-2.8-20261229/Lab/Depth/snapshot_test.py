"""Read the pose exported by the offline viewer in a fresh Blender scene."""
import sys,json
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
from delivery import read_glb
import build
source=PROOFS/'snapshot.glb'
doc=read_glb(source)
assert not doc.get('animations')
assert len(doc['skins'][0]['joints'])==62
scene=build.setup()
assert 'FINISHED' in bpy.ops.import_scene.gltf(filepath=str(source))
scene.frame_set(1)
rig=next(o for o in scene.objects if o.type=='ARMATURE')
target=rig.matrix_world@rig.pose.bones['hand.R'].head
morph=next(o for o in scene.objects if o.name.startswith('02')).data.shape_keys.key_blocks
stats={'frame':doc['asset']['extras']['frame'],'jointCount':len(rig.data.bones),'meshCount':sum(o.type=='MESH' and o.parent==rig for o in scene.objects),
    'positionCmGLTF':[target.x*100,target.z*100,-target.y*100],
    'blinkR':morph['Blink.R'].value,'smile':morph['Smile'].value,'blender':bpy.app.version_string}
print('Meshes',[(o.name,len(o.data.vertices),o.parent.name if o.parent else None) for o in scene.objects if o.type=='MESH'])
print('Snapshot',stats)
stats['passed']=bool(stats['jointCount']==62 and stats['meshCount']==16 and abs(stats['positionCmGLTF'][0]+44.3)<.5 and stats['blinkR']>.99 and abs(stats['smile']-.72)<.001)
((OUT if '--publish' in sys.argv else PROOFS)/'viewer-snapshot.json').write_text(json.dumps(stats,indent=2))
assert stats['passed'],stats
build.engine(scene)
cam=build.scene_tools(scene,build.collection('Test view'))
build.render(scene,cam,'front',PROOFS/'snapshot-reimport.png',792)
