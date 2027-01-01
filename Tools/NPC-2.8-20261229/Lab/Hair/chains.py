"""Guide bones for the volume, temples, bangs and free wisps.
Hair groups follow the numbered guides as a unit including highlight geometry.
"""
from geometry import *
GUIDES={}
def define():
    for i in range(11):
        a=1.32+(TAU-2.64)*i/10
        def xyz(r,y,d=0):return (508+r*m.sin(a+d),y,3-r*m.cos(a+d))
        GUIDES[1+i]=[xyz(91,161),xyz(104,224),xyz(76,287,-.095 if i<5 else .095)]
    for i,s in enumerate([-1,1]):
        def xy(x,y,z):return (508+s*x,y,z)
        GUIDES[12+i]=[xy(57,170,-41),xy(66,230,-34),xy(45,296,-30)]
        GUIDES[14+i]=[xy(79,157,-54),xy(95,219,-49),xy(77,284,-41)]
        GUIDES[16+i]=[xy(60,140,-78),xy(73,196,-81),xy(51,247,-67)]
        GUIDES[21+i]=[xy(79,159,-31),xy(110,208,-31),xy(117,254,-29)]
    GUIDES[18]=[(487,123,-86),(469,164,-92),(450,209,-76)]
    GUIDES[19]=[(522,120,-84),(511,164,-103),(494,209,-86)]
    GUIDES[20]=[(539,119,-82),(558,164,-89),(573,206,-74)]
define()

def build_bones(rig):
    bpy.context.view_layer.objects.active=rig
    bpy.ops.object.mode_set(mode='EDIT')
    arm=rig.data
    hair=arm.collections.new('09 · Hair dynamics')
    names=[]
    for label,points in sorted(GUIDES.items()):
        parent=arm.edit_bones['head']
        for i,suffix in enumerate(('A','B')):
            name='Hair.%02d.%s'%(label,suffix);names.append(name)
            bone=arm.edit_bones.new(name)
            bone.head=world(points[i]);bone.tail=world(points[i+1]);bone.use_deform=True
            bone.parent=parent;bone.use_connect=i==1
            bone.align_roll(V((0,-1,0)))
            parent=bone
    bpy.ops.object.mode_set(mode='POSE')
    for name in names:
        b=arm.bones[name]
        for group in tuple(b.collections):group.unassign(b)
        hair.assign(b);b.color.palette='THEME09'
        p=rig.pose.bones[name];p.rotation_mode='QUATERNION'
        p.lock_location=(True,)*3;p.lock_scale=(True,)*3
        p.ik_stretch=0
    hair.is_visible=False
    bpy.ops.object.mode_set(mode='OBJECT')
    rig['Hair chains']=len(GUIDES)
    return rig

def radial(a):
    return 1+round(unit((a-1.32)/(TAU-2.64))*10)
def bind(mesh,start,group):
    h0,h1,h2=[p[1] for p in GUIDES[group]]
    first='Hair.%02d.A'%group;second='Hair.%02d.B'%group
    for i in range(start,len(mesh.pts)):
        v=mesh.pts[i]
        # Clamp the root close to the cap. Smooth overlap at both joints.
        w=smooth(h0-12,h0+22,v.y)
        d=smooth(h1-17,h1+20,v.y)
        mesh.skin[i]=mix(mix('head',first,w),second,d)
