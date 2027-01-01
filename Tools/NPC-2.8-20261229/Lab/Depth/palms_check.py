import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
import build,ink
from mathutils import Euler
bpy.ops.wm.open_mainfile(filepath=str(PROOFS/'Iris-pose.blend'),load_ui=False,use_scripts=False)
scene=bpy.context.scene
rig=next(o for o in scene.objects if o.type=='ARMATURE')
ctrl=rig.pose.bones['IK.Hand.R']
ink.setup(scene,8,.9)
for i,(grip,thumb,roll) in enumerate([(.18,0,0),(.27,-.37,-15),(.29,-.16,14),(.23,-.30,22),(.25,-.24,36),(.29,.08,-27)]):
    ctrl['Grip']=grip
    ctrl['Thumb']=thumb
    ctrl.rotation_quaternion=Euler((0,m.radians(roll),0),'XYZ').to_quaternion()
    rig.update_tag();bpy.context.view_layer.update()
    build.render(scene,scene.camera,'wristr',PROOFS/('grip-%d.png'%i),312)
