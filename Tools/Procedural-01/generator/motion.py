"""Authored poses, independent grip, facial performance and a depth walk."""
from layout import *
from mathutils import Matrix, Quaternion, Euler
SKIRT = False

def orientation(vec,normal):
    y=axis_screen(vec); z=axis_screen(normal)
    x=y.cross(z).normalized()
    z=x.cross(y).normalized()
    return Matrix((x,y,z)).transposed()

def axis_screen(v):
    x,h,d=v
    return V((x,d,-h)).normalized()

def pose_data(name):
    pose={'target':{},'orient':{},'rot':{},'prop':{},'gaze':(0,0),'base':(0,0,0)}
    for s,side in SIDES:
        wr=ARM[side][-1]
        pose['target']['IK.Hand.'+side]=(wr[0]+s*10,wr[1]-6,wr[2]-3)
        pose['prop']['IK.Hand.'+side]={'Grip':.23,'Fan':-.08,'Thumb':-.18,'Index':-.036}
    def arm(side,wrist,pole,direction,palm,grip=.17,fan=.0,**curl):
        k='IK.Hand.'+side
        pose['target'][k]=wrist
        pose['target']['Pole.Elbow.'+side]=pole
        pose['orient'][k]=orientation(direction,palm)
        pose['prop'][k]={'Grip':grip,'Fan':fan,**curl}
    def face(gaze=(0,0),blinks=(0,0),brow=(0,0),**props):
        pose['gaze']=gaze
        pose['prop']['FACE']={'Blink.R':blinks[0],'Blink.L':blinks[1],'Brow.R':brow[0],'Brow.L':brow[1],**props}
    def foot(side,point,angle=0):
        pose['target']['IK.Foot.'+side]=point
        pose['rot']['IK.Foot.'+side]=(angle,0,0)
    def turn(bone,x=0,y=0,z=0):pose['rot'][bone]=(x,y,z)
    # Rotations are world-axis deltas from rest, inherited by child bones.
    if name=='Ready':
        for s,side in SIDES:
            wr=ARM[side][-1]
            pose['target']['IK.Hand.'+side]=(wr[0]+s*16,wr[1]-7,-23)
    if name=='Blink':
        face(blinks=(1,1),Smile=.15);turn('head',x=1.8)
    if name in ('Wave start','Wave','Wink','Fist','One','Point'):
        turn('head',x=1.4,y=-6,z=-5)
        turn('ear.R',y=-7);turn('ear.L',y=-8)
        turn('tail.03',y=14);turn('tail.06',y=-21)
        arm('L',(664,745,-31),(788,591,123),(-.02,.997,.12),(-.93,0,.25),.2,-.02)
        grip=1 if name=='Fist' else .03
        fan=.69 if name in ('Wave','Wink') else .05
        wrist=(205,259,-105)
        hand_direction=(-.31,-1,.03)
        hand_normal=(.07,-.02,-1)
        pole=(202,685,-26)
        edits={}
        if name=='Wave start':
            wrist=(200,448,-170);hand_direction=(-.56,-.65,-.41);grip=.15
        elif name=='Wink':hand_direction=(.12,-1,.05)
        elif name=='One':
            grip=.96;edits={'Index':-.96,'Thumb':-.25}
            hand_normal=(.8,.05,-.6);hand_direction=(-.01,-1,.04)
        elif name=='Point':
            grip=.94;edits={'Index':-.93,'Thumb':-.26}
            wrist=(424,449,-344);pole=(92,676,-16)
            hand_direction=(.64,-.74,-.67);hand_normal=(.65,.73,-.32)
            turn('head',x=2,y=-1,z=4)
        arm('R',wrist,pole,hand_direction,hand_normal,grip,fan,**edits)
        face(gaze=(-.1,.09),brow=(.1,.32),Smile=.74,Open=.47 if name=='Wave' else .02)
        if name=='Wink':face(gaze=(.12,.03),blinks=(1,0),brow=(.1,.54),Smile=.94,Open=.81)
        if name=='Fist':face(brow=(-.21,-.34),Tense=.49,Smile=.25)
        if name=='One':face(gaze=(-.54,.32),brow=(.52,.25),Open=.2,Smile=.4)
        if name=='Point':
            turn('tail.01',z=26)
            face(gaze=(.05,-.24),brow=(.61,.59),Open=.48,Round=.67)
    if name in ('Hands','Peace','Center'):
        turn('head',x=-2,y=5,z=6)
        turn('ear.L',y=15);turn('ear.R',y=-10)
        turn('tail.01',z=23);turn('tail.02',y=-17);turn('tail.05',y=33)
        for s,side in SIDES:
            grip=0;fan=.69;edits={}
            pt=(506+s*221,338,-183);pole=(506+s*362,707,6)
            direction=(s*.18,-1,0);normal=(0,0,-1)
            if name=='Peace' and side=='L':
                grip=.98;fan=1;edits={'Index':-.98,'Middle':-.98}
            if name=='Peace' and side=='R':
                grip=.96;fan=.5;edits={'Index':-.94,'Thumb':-.30}
                normal=(.47,.03,-.91);direction=(-.14,-.97,-.12)
            if name=='Center':
                pt=(506+s*99,514,-221);pole=(506+s*330,642,25)
                direction=(-s*.59,-.78,-.3);normal=(-s*.95,.15,-.28);grip=.26
            arm(side,pt,pole,direction,normal,grip,fan,**edits)
        face(gaze=(.21,.03),brow=(.22,.35),Smile=.78,Open=.51 if name!='Center' else .12)
    if name in ('Settle','Recover'):
        for s,side in SIDES:
            wr=ARM[side][-1]
            wrist=(wr[0]+s*37,684,-135) if name=='Settle' else (wr[0]+s*20,740,-43)
            arm(side,wrist,(506+s*220,631,140),(s*.07,.98,-.10),(-s*.91,0,.37),.19,-.06)
    if name in ('Step R','Step L','Pass L','Pass R'):
        sign=-1 if name.endswith('R') else 1
        passing=name.startswith('Pass')
        pose['base']=(sign*11 if not passing else sign*18,14 if passing else 37,0)
        turn('pelvis',z=-sign*3)
        turn('spine',x=1,z=sign*5)
        turn('chest',x=2,z=sign*5)
        turn('head',x=-1,y=-sign*2,z=-sign*10)
        turn('tail.01',z=20);turn('tail.02',z=-sign*6);turn('tail.05',y=sign*19)
        face(gaze=(-.13,.03),Smile=.36)
        for s,side in SIDES:
            swing=sign*s
            footrest=LEG[side][2]
            if passing:
                if swing==1:foot(side,(footrest[0]+sign*7,1336,2))
                else:foot(side,(footrest[0]+sign*9,1269,35),20)
            else:foot(side,(footrest[0]+sign*9,1334.5 if swing>0 else 1290.5,12-159*swing),-4 if swing>0 else 22)
            x=ARM[side][-1][0]+s*23+sign*11
            if passing:
                wr=(x+s*8,749,-59);direction=(.01,1,-.03)
            else:
                wr=(x,715,107 if swing==1 else -185);direction=(0,1,.30 if swing>0 else -.38)
            arm(side,wr,(506+s*170,553,205),direction,(-s,0,.33),.22,-.09)
    if name in ('Dip','Bend'):
        w=.52 if name=='Dip' else 1
        pose['base']=(3*w,155*w,126*w)
        turn('spine',x=14*w);turn('chest',x=10*w);turn('head',x=-14*w,y=6*w)
        turn('ear.R',y=-14*w);turn('ear.L',y=14*w)
        turn('tail.02',y=-33*w);turn('tail.05',y=22*w)
        face(gaze=(.12,-.54),brow=(.45,.29),Open=.36,Round=.7)
        for s,side in SIDES:
            arm(side,(506+s*(188-7*w),728+80*w,-81-107*w),(506+s*346,657,-21),
                (-s*.16,.94,-.26),(-s*.76,.13,-.4),.13,.16)
    if name=='Listening':
        turn('head',x=-3,y=7,z=32);turn('chest',z=7)
        turn('ear.L',y=22);turn('ear.R',y=8)
        turn('tail.02',y=12);turn('tail.05',y=14)
        face(gaze=(.68,.04),brow=(-.33,.62),Open=.16)
        arm('L',(695,414,-144),(920,742,92),(-.4,-.95,-.1),(-.98,.18,-.2),.16,.15)
    if name=='Sleepy':
        turn('head',x=10,y=-5);turn('neck',x=6)
        turn('ear.R',y=-18);turn('ear.L',y=18)
        turn('tail.04',y=26);turn('tail.07',y=22)
        face(gaze=(0,-.37),blinks=(.61,.61),brow=(-.11,-.06),Frown=.32,Open=.18)
    for s,side in SIDES:
        key='IK.Hand.'+side
        if key not in pose['orient']:turn(key,y=-s*4.9,z=s*24)
    # Make room for the skirt when a hand hangs beside the hip.
    if SKIRT:
        for sign,side in SIDES:
            key='IK.Hand.'+side
            x,y,z=pose['target'][key]
            if y>680 and -100<z<124:
                pose['target'][key]=(506+sign*max(206,abs(x-506)),min(y,740),z)
    return pose

SEQUENCE=[
 (1,'Neutral'),(9,'Neutral'),(11,'Blink'),(14,'Neutral'),
 (24,'Wave start'),(35,'Wave'),(43,'Wink'),(51,'Wave'),
 (63,'Fist'),(73,'One'),(86,'Point'),(100,'Hands'),(111,'Peace'),
 (119,'Center'),(130,'Settle'),(134,'Ready'),(148,'Step R'),(160,'Pass R'),
 (172,'Step L'),(184,'Pass L'),(196,'Step R'),(205,'Recover'),(209,'Neutral'),
 (219,'Dip'),(231,'Bend'),(242,'Dip'),(253,'Neutral'),
 (267,'Listening'),(280,'Sleepy'),(292,'Neutral')
]

def place(pb,p):
    v=world(p)-pb.bone.head_local
    pb.location=pb.bone.matrix_local.to_3x3().inverted()@v

def configure(rig,name,previous=None):
    pb=rig.pose.bones
    pose=pose_data(name)
    roots=['pelvis']+[b.name for b in pb if b.name.startswith(('IK.','Pole.'))]
    orient=['head','neck','chest','spine','pelvis','ear.R','ear.L']
    orient+=[b.name for b in pb if b.name.startswith(('IK.','tail.'))]
    for k in roots:pb[k].location=(0,0,0)
    for k in orient:pb[k].rotation_quaternion=(1,0,0,0)
    for k in ['FACE','IK.Hand.R','IK.Hand.L']:
        for prop in pb[k].keys():
            if isinstance(pb[k][prop],float) and prop not in ('IK','Lock angle'):pb[k][prop]=0.
    place(pb['pelvis'],V(BODY['base'])+V(pose['base']))
    for k,p in pose['target'].items():place(pb[k],p)
    for k,matrix in pose['orient'].items():
        pb[k].rotation_quaternion=(pb[k].bone.matrix_local.to_3x3().inverted()@matrix).to_quaternion()
    for k,rot in pose['rot'].items():
        rest=pb[k].bone.matrix_local.to_3x3()
        world_rotation=Euler(tuple(m.radians(v) for v in rot),'XYZ').to_matrix()
        pb[k].rotation_quaternion=(rest.inverted()@world_rotation@rest).to_quaternion()
    if previous is not None:
        for k in orient:
            q=pb[k].rotation_quaternion
            if k in previous and previous[k].dot(q)<0:q.negate()
            previous[k]=q.copy()
    pb['Gaze'].location=(pose['gaze'][0]*34*SCALE,pose['gaze'][1]*23*SCALE,0)
    for name,values in pose['prop'].items():
        for k,v in values.items():pb[name][k]=float(v)
    return roots,orient

def animate(scene,rig):
    scene.frame_start=1;scene.frame_end=SEQUENCE[-1][0]
    scene.render.fps=24
    previous={}
    pb=rig.pose.bones
    for frame,pose in SEQUENCE:
        roots,orient=configure(rig,pose,previous)
        scene.timeline_markers.new(f'{frame:03}  {pose}',frame=frame)
        for k in roots+['Gaze']:pb[k].keyframe_insert('location',frame=frame,group=k)
        for k in orient:pb[k].keyframe_insert('rotation_quaternion',frame=frame,group=k)
        for k in ['FACE','IK.Hand.R','IK.Hand.L']:
            for prop in pb[k].keys():
                if isinstance(pb[k][prop],float) and prop not in ('IK','Lock angle'):
                    pb[k].keyframe_insert(f'["{prop}"]',frame=frame,group=k)
    rig.animation_data.action.name='Iris • gesture, reach, walk and crouch'
    # Grounded foot channels share zero end velocities at contact keys.
    action=rig.animation_data.action
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for fc in bag.fcurves:
                    if 'IK.Foot.' not in fc.data_path:continue
                    for key in fc.keyframe_points:
                        key.handle_left_type='FREE';key.handle_right_type='FREE'
                        key.handle_left[1]=key.co[1];key.handle_right[1]=key.co[1]
                    fc.update()
    scene.frame_set(1)
    bpy.context.view_layer.update()
