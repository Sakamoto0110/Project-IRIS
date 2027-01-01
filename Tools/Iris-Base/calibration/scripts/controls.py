"""Editable local shape controls shared by the pilot body and its fitted clothes."""
from math import exp
import bpy
import geometry as g
import skeleton, motion, startup
from layout import ARM

SLIDERS={
    'Shoulders':'Shoulder line and upper arms, +/- 6 percent near the joint',
    'Chest':'Rib cage and fitted top, +/- 9 percent',
    'Waist':'Waist and garment fit, +/- 12 percent',
    'Hips':'Pelvic width, +/- 8 percent at the widest section',
    'Thighs':'Thigh volume, +/- 9 percent with inner seam protection',
    'Arms':'Upper arm volume, +/- 12 percent',
    'Depth':'Inferred torso depth, +/- 12 percent',
}

def delta(key,surface,p,f):
    x,y,z=p
    dx=x-g.CX
    def band(at,r):
        return exp(-((y-at)/r)**2) if abs(y-at)<r*3 else 0.
    arm=surface.name.startswith('10 ')
    sy,cy,wy,h,t=[f[k] for k in ('shoulderY','chestY','waistY','hipY','crotchY')]
    side=1 if dx>0 else -1
    if key=='Shoulders':
        w=.06*band(sy+22,74)*g.smooth(29,65,abs(dx))
        return dx*w,0
    if key=='Arms' and arm:
        center=ARM[surface.name[-1]][0][0]
        w=.12*band(sy+97,67)
        return (x-center)*w,(z-9)*w
    if arm:return 0,0
    if key=='Chest':
        w=.09*band(cy,59)
        return dx*w,(z-4)*w*.73
    if key=='Waist':
        w=.12*band(wy,71)
        return dx*w,(z-4)*w*.82
    if key=='Hips':
        w=.08*band(h-18,76)
        return dx*w,(z-3)*w*.7
    if key=='Depth':
        return 0,(z-4)*.12*g.smooth(sy,cy,y)*g.smooth(t+10,h-40,y)
    if key=='Thighs':
        w=.09*band(t+71,99)*g.smooth(t-12,t+33,y)
        return (dx-side*f['hips']/4)*w*g.smooth(2,23,abs(dx)),z*w
    return 0,0

def save(out,rig,scene,record,surfaces,objects):
    if bpy.context.mode!='OBJECT':bpy.ops.object.mode_set(mode='OBJECT')
    scene.frame_set(1)
    action=rig.animation_data.action
    action.use_fake_user=True
    rig.animation_data.action=None
    scene.timeline_markers.clear()
    motion.configure(rig,'Neutral')
    pb=rig.pose.bones['pelvis']
    for name,desc in SLIDERS.items():
        skeleton.bind_property(pb,name,0,-1,1,desc)
        for surface,obj in zip(surfaces,objects):
            if not surface.name.startswith(('06 ','07 ','09 ','10 ')):continue
            moved={}
            for i,p in enumerate(surface.pts):
                dx,dz=delta(name,surface,p,record['fit'])
                if max(abs(dx),abs(dz))>.001:
                    moved[i]=g.world((p.x+dx,p.y,p.z+dz))
            if not moved:continue
            if not obj.data.shape_keys:obj.shape_key_add(name='Basis',from_mix=False)
            key=obj.shape_key_add(name='Fit '+name,from_mix=False)
            key.slider_min=-1.
            for i,point in moved.items():key.data[i].co=point
            skeleton.driver(key,'value',rig,'v',{'v':('pelvis',name)})
    rig.update_tag()
    scene.cycles.samples=16
    startup.GUIDE=('IRIS / '+record['sex'].upper()+' / BODY CALIBRATION\n'
        'This rig opens in an unkeyed pose. Select pelvis, Bone Properties > Custom Properties.\n'
        'All seven shape sliders start at zero. The body and clothes share their drivers.\n'
        'Ranges are artistic adjustments. They do not imply measured circumferences.\n'
        'The clip is stored in the Action Editor as '+action.name+'.\n'
        'Front silhouette fitted in A09 units. Depth and rear shape were estimated.\n'
        'Use F12 for a cel render. No add-ons or external images are required.\n\n'
        +startup.GUIDE.split('network access is required.')[1].split('The 2D A09')[0])
    startup.prepare(scene,rig)
    bpy.context.preferences.filepaths.save_version=0
    bpy.ops.wm.save_as_mainfile(filepath=str(out/'pose.blend'),compress=True)
