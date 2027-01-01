"""Native Blender pose rig for the 3D Iris study. No scripted dependencies on open."""
from layout import *
from mathutils import Matrix,Quaternion,Euler
import dashboard
import json

def axis(v):
    x,h,d=v
    return V((x,d,-h)).normalized()

def bind_property(bone,key,default,low,high,doc):
    bone[key]=float(default)
    bone.id_properties_ui(key).update(default=float(default),min=float(low),max=float(high),
       soft_min=float(low),soft_max=float(high),description=doc)

def driver(owner,path,rig,expression,mapping,index=None):
    f=owner.driver_add(path,index) if index is not None else owner.driver_add(path)
    d=f.driver;d.type='SCRIPTED'
    for name,(target,prop) in mapping.items():
        v=d.variables.new();v.name=name
        if prop.startswith('LOC_'):
            v.type='TRANSFORMS';src=v.targets[0];src.id=rig;src.bone_target=target
            src.transform_space='LOCAL_SPACE';src.transform_type=prop
        else:
            v.type='SINGLE_PROP'
            src=v.targets[0];src.id=rig;src.data_path=f'pose.bones["{target}"]["{prop}"]'
    d.expression=expression
    return f

def control_shape(name,size,kind):
    key='Widget / '+name
    mesh=bpy.data.meshes.new(key)
    wire=bpy.data.objects.new(key,mesh)
    vertices=[];edges=[]
    def line(points,closed=False):
        n=len(vertices)
        vertices.extend(V(p)*size*SCALE for p in points)
        edges.extend([(j,j+1) for j in range(n,n+len(points)-1)])
        if closed:edges.append((n+len(points)-1,n))
    def ring(x,y,z,count=28):
        line([(m.cos(j*TAU/count)*x,m.sin(j*TAU/count)*y,m.sin(j*TAU/count)*z) for j in range(count)],True)
    if kind=='target':
        ring(1,1,0);ring(1,0,1)
        line([(0,m.cos(j*TAU/24),m.sin(j*TAU/24)) for j in range(24)],True)
    elif kind=='pole':
        line([(0,1,0),(1,0,0),(0,-1,0),(-1,0,0)],True)
        line([(0,1,0),(0,0,1),(0,-1,0),(0,0,-1)],True)
        ring(.23,.23,0,10)
    elif kind=='root':
        ring(1,1,.14)
        for i in range(4):
            a=i*PI/2
            line([(u*m.cos(a)-v*m.sin(a),u*m.sin(a)+v*m.cos(a),0) for u,v in [(.93,-.11),(1.18,0),(.93,.11)]])
    elif kind=='waist':
        ring(1,.10,.73);ring(.965,.09,.7)
    elif kind=='cross':
        ring(1,1,0,20);line([(-.6,0,0),(.6,0,0)]);line([(0,-.6,0),(0,.6,0)])
    elif kind=='face':
        ring(1,1,0)
        for s in (-1,1):line([(s*.33,.1,0),(s*.33,.38,0)])
        line([(-.45,-.18,0),(-.18,-.40,0),(.18,-.40,0),(.45,-.18,0)])
    else:
        ring(1,1,0,18)
    mesh.from_pydata(vertices,edges,[]);mesh.update()
    return wire

def create(collection):
    data=bpy.data.armatures.new('Iris body • metric')
    rig=bpy.data.objects.new('Iris | 3D controls',data)
    collection.objects.link(rig)
    bpy.context.view_layer.objects.active=rig
    rig.select_set(True);rig.show_in_front=True
    data.display_type='OCTAHEDRAL';data.show_names=False
    layers={k:data.collections.new(k) for k in ['01 · Body','02 · IK goals','03 · Face','04 · Tail and ears','05 · FK limbs','06 · Finger bends','07 · Mechanical',dashboard.PANEL]}
    assigned={};widgets={}
    bpy.ops.object.mode_set(mode='EDIT')
    def bone(name,head,tip,parent=None,col=0,kind=None,size=24,roll=(0,0,-1),skin=True,connect=False):
        e=data.edit_bones.new(name)
        e.head=world(head);e.tail=world(tip);e.use_deform=skin
        if parent:
            e.parent=data.edit_bones[parent]
            if connect:
                assert (e.parent.tail-e.head).length<1.e-5,name
                e.use_connect=True
        if roll is not None and abs((e.tail-e.head).normalized().dot(axis(roll)))<.999:
            e.align_roll(axis(roll))
        assigned[name]=list(layers)[col]
        if kind:widgets[name]=(kind,size)
        return e
    bone('ROOT',(506,1465,0),(506,1465,150),kind='root',size=172,skin=False,roll=(0,-1,0))
    bone('pelvis',BODY['base'],BODY['mid'],'ROOT',kind='waist',size=145)
    bone('spine',BODY['mid'],(506,471,5),'pelvis',kind='waist',size=107,connect=True)
    bone('chest',(506,471,5),BODY['top'],'spine',kind='waist',size=126,connect=True)
    bone('neck',BODY['top'],BODY['neck'],'chest',kind='circle',size=14,connect=True)
    bone('head',BODY['neck'],BODY['crown'],'neck',kind='circle',size=20,connect=True)
    bone('FACE',(706,190,-24),(706,155,-24),'head',2,'face',31,skin=False)
    bone('Gaze',(509,215,-220),(509,173,-220),'head',2,'cross',23,skin=False)
    for i,(a,b) in enumerate(zip(TAIL,TAIL[1:])):
        bone('tail.%02d'%(i+1),a,b,'tail.%02d'%i if i else 'pelvis',3,'circle',10,connect=i>0)
    for s,side in SIDES:
        sh,el,wr=ARM[side]
        hip,knee,ankle,ball,tips=LEG[side]
        def n(st):return st+'.'+side
        bone(n('ear'),(508+s*69,127,0),(508+s*98,73,0),'head',3,'circle',19)
        bone(n('clavicle'),(506+s*36,351,3),sh,'chest',0,'circle',14)
        bone(n('upper'),sh,el,n('clavicle'),4,connect=True)
        bone(n('fore'),el,wr,n('upper'),4,connect=True)
        h=Hand(s,side)
        bone(n('hand'),wr,h(0,56,0),n('fore'),4,roll=h.palm,connect=True)
        for finger in FINGERS:
            key=n('hand')
            for j,(a,b) in enumerate(zip(h.world_joints(finger),h.world_joints(finger)[1:])):
                label=h.phalanx(finger,j+1)
                bone(label,a,b,key,5,roll=h.palm,connect=j>0)
                key=label
        bone(n('thigh'),hip,knee,'pelvis',4,roll=(0,0,-1))
        bone(n('calf'),knee,ankle,n('thigh'),4,roll=(0,0,-1),connect=True)
        bone(n('foot'),ankle,ball,n('calf'),4,roll=(0,-1,0),connect=True)
        bone(n('toes'),ball,tips,n('foot'),0,'circle',19,roll=(0,-1,0),connect=True)
        bone(n('IK.Hand'),wr,h(0,56,0),'ROOT',1,'target',25,roll=h.palm,skin=False)
        bone(n('IK.Foot'),ankle,ball,'ROOT',1,'target',33,roll=(0,-1,0),skin=False)
        for name,start,joint,end in [('Elbow',sh,el,wr),('Knee',hip,knee,ankle)]:
            vec=V(end)-V(start)
            orth=(V(joint)-V(start))-vec*(V(joint)-V(start)).dot(vec)/vec.length_squared
            point=V(joint)+orth.normalized()*(178 if name=='Elbow' else 220)
            if name=='Knee':point=V((506+s*152,joint[1],joint[2]-242))
            bone(n('Pole.'+name),point,point+V((0,-46,0)),'ROOT',1,'pole',24,skin=False)
    dashboard.controls(bone)
    bpy.ops.object.mode_set(mode='POSE')
    modes={}
    for name,layer in assigned.items():
        b=data.bones[name];p=rig.pose.bones[name]
        for c in tuple(b.collections):c.unassign(b)
        layers[layer].assign(b)
        p.rotation_mode='QUATERNION'
        p.ik_stretch=0
        if b.use_deform and name!='pelvis':p.lock_location=(True,)*3
        p.lock_scale=(True,)*3
        if name in widgets:
            kind,size=widgets[name]
            key=(kind,size)
            if key not in modes:modes[key]=control_shape('%s %d'%(kind,size),size,kind)
            p.custom_shape=modes[key]
            p.use_custom_shape_bone_size=False
            if name=='head':p.custom_shape_translation=(0,195*SCALE,0)
            if name=='tail.04':p.custom_shape_translation=(0,14*SCALE,0)
        b.color.palette='CUSTOM'
        color=(.19,.82,.66) if name.endswith('.L') else (.95,.53,.22) if name.endswith('.R') else (.56,.71,.98)
        b.color.custom.normal=color;b.color.custom.select=(1,.93,.36);b.color.custom.active=(1,1,.91)
    for key in list(layers)[4:7]:layers[key].is_visible=False
    dashboard.set_widgets(rig)
    install_controls(rig)
    bind_ik(rig)
    bpy.ops.object.mode_set(mode='OBJECT')
    return rig

def install_controls(rig):
    pb=rig.pose.bones
    for s,side in SIDES:
        for effector in ('Hand','Foot'):
            ctrl=pb['IK.'+effector+'.'+side]
            bind_property(ctrl,'IK',1,0,1,'Zero enables FK for this two-link limb. One follows this target.')
            bind_property(ctrl,'Lock angle',1,0,1,'Keep the hand or shoe rotation in target space.')
        name='IK.Hand.'+side
        ctrl=pb[name]
        bind_property(ctrl,'Grip',.22,0,1,'Open to fist. Per-digit offsets are added before joint limits.')
        bind_property(ctrl,'Fan',0,-1,1,'Separate the fingers from their neutral spread.')
        for finger in FINGERS:
            bind_property(ctrl,finger.title(),0,-1,1,'Signed curl adjustment for this digit.')
        for k,finger in enumerate(FINGERS):
            thumb=finger=='thumb'
            if thumb:
                # Pre-solve an opposition arc in the palm frame. The pad sweeps
                # around the index knuckle before crossing the closed fingers.
                board=Hand(s,side)
                rest=pb['hand.'+side].bone.matrix_local.to_quaternion()
                pose_parent=rest
                target=[V(v) for v in [(13.2,19,1.6),(24.9,25.7,22.4),(13.1,34.1,33.6),(-.7,43.5,37.6)]]
                for n in (1,2,3):
                    bone=pb[f'thumb.{n}.{side}']
                    rest_child=bone.bone.matrix_local.to_quaternion()
                    free=pose_parent @ (rest.inverted() @ rest_child)
                    dest=(world(board(*target[n]))-world(board(*target[n-1]))).normalized()
                    aligned=(free@V((0,1,0))).rotation_difference(dest) @ free
                    local=(free.inverted() @ aligned).normalized()
                    if local.w<0:local.negate()
                    args={'g':(name,'Grip'),'d':(name,'Thumb')}
                    dg=dashboard.add_trim(args,'Grip',side,'tg')
                    dd=dashboard.add_trim(args,'Thumb',side,'td')
                    for channel,amount in enumerate(local):
                        off=1.0 if channel==0 else 0.
                        driver(bone,'rotation_quaternion',rig,f'{off:.1f}+({amount-off:.8f})*min(1,max(0,g+d+{dg}+{dd}))',args,channel)
                    rest=rest_child
                    pose_parent=aligned
                continue
            for n in (1,2,3):
                bone=pb[f'{finger}.{n}.{side}']
                bone.rotation_mode='XYZ'
                a=(76,91,66)[n-1]
                amp=m.radians(a)
                args={'g':(name,'Grip'),'d':(name,finger.title())}
                dg=dashboard.add_trim(args,'Grip',side,'tg')
                dd=dashboard.add_trim(args,finger.title(),side,'td')
                curl=f'min(1,max(0,g+d+{dg}+{dd}))'
                driver(bone,'rotation_euler',rig,f'{amp:.8f}*{curl}',args,0)
                if n==1:
                    spread=m.radians([15,1,-9,-20,17][k])*s
                    df=dashboard.add_trim(args,'Fan',side,'tf')
                    exp=f'{spread:.7f}*min(1,max(-1,f+{df}))*(1-.8*{curl})'
                    args['f']=(name,'Fan')
                    driver(bone,'rotation_euler',rig,exp,args,2)
    f=pb['FACE'];f.lock_location=(True,)*3;f.lock_rotation=(True,)*3
    for key,desc in [('Blink.R','Right eyelid'),('Blink.L','Left eyelid'),('Tense','Angle brows toward the nose'),
                     ('Smile','Lift the corners'),('Frown','Lower the corners'),('Open','Open the lips and jaw'),('Round','Narrow the lips')]:
        bind_property(f,key,0,0,1,desc)
    for key,desc in [('Brow.R','Right brow elevation'),('Brow.L','Left brow elevation')]:
        bind_property(f,key,0,-1,1,desc)
    gaze=pb['Gaze']
    gaze.lock_location=(False,False,True);gaze.lock_rotation=(True,)*3
    limit=gaze.constraints.new('LIMIT_LOCATION')
    limit.name='Visible iris limits';limit.owner_space='LOCAL';limit.use_transform_limit=True
    for a in ('x','y','z'):
        setattr(limit,'use_min_'+a,True);setattr(limit,'use_max_'+a,True)
        span={'x':34,'y':23,'z':0}[a]*SCALE
        setattr(limit,'min_'+a,-span);setattr(limit,'max_'+a,span)

def install_face(rig,meshes):
    for ob in meshes:
        if not ob.data.shape_keys:continue
        for key in ob.data.shape_keys.key_blocks[1:]:
            name=key.name
            data={'v':('FACE',name)};expr='v'
            if name=='Jaw':data={'v':('FACE','Open')}
            elif name=='Sad':data={'v':('FACE','Frown')}
            elif name.startswith('Brow'):
                side=name[-1];data={'v':('FACE','Brow.'+side)}
                if 'Up' in name:expr='max(0,v)'
                elif 'Down' in name:expr='max(0,-v)'
                else:data={'v':('FACE','Tense')}
            elif name.startswith('Look'):
                side=name[-1];horizontal='Left' in name or 'Right' in name
                sign=1 if 'Left' in name or 'Up' in name else -1
                data={'v':('Gaze','LOC_X' if horizontal else 'LOC_Y'),'b':('FACE','Blink.'+side)}
                scale=sign/((34 if horizontal else 23)*SCALE)
                expr=f'min(1,max(0,v*{scale:.8f}))*(1-b)'
            # Sliders trim the underlying native properties. Zero trim leaves
            # the authored action and the editable property values intact.
            if name.startswith('Look'):
                trim=dashboard.add_trim(data,'Blink',name[-1],'tb')
                expr=expr.replace('(1-b)',f'(1-min(1,max(0,b+{trim})))')
            elif name.startswith('Brow') and 'Tense' not in name:
                trim=dashboard.add_trim(data,'Brow',name[-1],'tb')
                sign='-' if 'Down' in name else ''
                expr=f'min(1,max(0,{sign}(v+{trim})))'
            else:
                prop=data['v'][1]
                label=prop.split('.')[0]
                side=prop[-1] if label=='Blink' else ('R' if label in ('Smile','Open','Tense') else 'L')
                trim=dashboard.add_trim(data,label,side,'tp')
                expr=f'min(1,max(0,v+{trim}))'
            driver(key,'value',rig,expr,data)

def bind_ik(rig):
    pb=rig.pose.bones
    calibrated={}
    for s,side in SIDES:
        for upper,mid,end,target,pole in [('upper','fore','hand','Hand','Elbow'),('thigh','calf','foot','Foot','Knee')]:
            chain=pb[mid+'.'+side]
            root=pb[upper+'.'+side]
            name='IK.'+target+'.'+side
            ik=chain.constraints.new('IK')
            ik.name='Two bones • '+target
            ik.target=rig;ik.subtarget=name;ik.pole_target=rig;ik.pole_subtarget='Pole.'+pole+'.'+side
            ik.chain_count=2;ik.use_tail=True;ik.use_stretch=False;ik.iterations=300
            # Find the rest-plane angle from the measured chain. The solver
            # convention depends on roll, so calibrate it instead of assuming a side.
            def error(a):
                ik.pole_angle=a
                bpy.context.view_layer.update()
                return (chain.head-chain.bone.head_local).length/SCALE
            probes=[(-PI+j*TAU/12) for j in range(12)]
            best=min(probes,key=error)
            radius=PI/6
            for _ in range(12):
                radius*=.5
                best=min([(a+PI)%TAU-PI for a in (best,best+radius,best-radius)],key=error)
            e=error(best)
            calibrated[name]=[best,e]
            print('Pole fit',name,round(best,5),round(e,5))
            driver(ik,'influence',rig,'v',{'v':(name,'IK')})
            orient=pb[end+'.'+side].constraints.new('COPY_ROTATION')
            orient.name='Target orientation';orient.target=rig;orient.subtarget=name
            orient.owner_space='WORLD';orient.target_space='WORLD'
            driver(orient,'influence',rig,'w*v',{'w':(name,'Lock angle'),'v':(name,'IK')})
    (PROOFS/'pole-fit.json').write_text(json.dumps(calibrated,indent=2))

def finish(scene,rig,meshes,opts):
    install_face(rig,meshes)
    from motion import animate
    animate(scene,rig)
    bpy.context.view_layer.update()
    rig['Study']='Volumetric Iris / A09. Depth and rear are inferred.'
    rig['Lengths']='1 A09 pixel = 1.25 mm'
    for name in ['IK.Hand.R','IK.Hand.L','IK.Foot.R','IK.Foot.L']:
        print('Target',name,tuple(round(x,2) for x in author(rig.pose.bones[name].head)))
