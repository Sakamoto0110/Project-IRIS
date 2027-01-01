"""Waist-length A09. Build a neutral, editable rig plus rest data for the solver."""
import sys, json, random
from pathlib import Path
here=Path(__file__).resolve().parent
sys.path[:0]=[str(here.parent/'Depth'),str(here.parent/'Hair')]
from geometry import *
import geometry, build, skeleton, delivery, bob, chains, startup, motion, ink
from math import sin,cos,pi,sqrt
ALT=here.parents[1]/'artifacts'/'Depth-Long'
geometry.PROOFS=skeleton.PROOFS=build.PROOFS=here/'proofs'
opts=build.parse()
paths=[]
rng=random.Random(57413)
def num(i,j):return f'Long.{i+1:02d}.{j+1:02d}'
def path(i):
    # Author the neutral silhouette as a series of nested, staggered waves.
    phase=2.34*i+.7
    if i<16:
        u=1-2*i/15
        a=pi-u*1.475
        tip=605-48*u*u+17*cos(phase)+6*sin(i*4)
        s=1 if u>0 else -1
        rows=[]
        for k,(h,r) in enumerate([(86,13),(99,53),(121,80),(151,95),(184,102),(220,107),(258,105),(296,105),(330,109),(368,115),(409,117),(452,114),(492,107),(tip-38,98),(tip-15,99),(tip,106)]):
            f=smooth(189,369,h)
            wave=sin((h-220)*.026+u*3.12)
            side=sin(a)*r
            x=interp(side,117*u+10*wave+5*sin(h*.032+phase),f)
            x+=smooth(420,tip,h)*(sin(phase)*16-15*u)
            d=interp(3-r*cos(a),91-32*u*u+9*sin(phase)+8*sin(h*.03+2*u),f)
            d+=smooth(480,tip,h)*(9+sin(i*3.1)*6)
            rows.append((h,508+x,d))
        return rows
    sign=(-1,1)[i%2]
    outer=i>=18
    end=(532 if outer else 475)+(sign*12)
    return [(h,508+sign*x,d) for h,x,d in (
      [(118,51,-37),(141,78,-46),(174,95,-45),(209,102,-38),(248,108,-35),
       (289,103,-39),(325,97,-55),(359,101,-61),(403,107,-65),(442,102,-68),
       (end-35,88,-71),(end-16,82,-69),(end,86,-66)] if outer else
      [(112,39,-57),(141,62,-70),(174,78,-73),(213,82,-78),(250,81,-75),
       (293,71,-70),(333,64,-66),(370,65,-73),(410,76,-82),
       (end-24,73,-89),(end-10,78,-88),(end,84,-84)])]
curves=[path(i) for i in range(20)]
for i,q in enumerate(curves):
    p=catmull(q,5)
    root=179 if i<16 else 169
    points=[]
    for j in range(10):
        h=interp(root,q[-1][0],j/9)
        x,d=interpolate_at(p,h)
        points.append([x,h,d])
    paths.append(points)
def bind(mesh,start,i):
    keys=[(paths[i][0][1]-8,'head')]
    for j in range(9):keys.append((interp(paths[i][j][1],paths[i][j+1][1],.48),num(i,j)))
    for k in range(start,len(mesh.pts)):
        mesh.skin[k]=segment_weights(mesh.pts[k].y,keys)
def bones(rig):
    keep={i:chains.GUIDES[i] for i in (18,19,20)}
    chains.GUIDES.clear();chains.GUIDES.update(keep)
    chains.build_bones(rig)
    bpy.ops.object.mode_set(mode='EDIT')
    arm=rig.data;group=arm.collections['09 · Hair dynamics']
    for i,points in enumerate(paths):
        parent=arm.edit_bones['head']
        for j in range(9):
            bone=arm.edit_bones.new(num(i,j))
            bone.head=world(points[j]);bone.tail=world(points[j+1])
            bone.parent=parent;bone.use_connect=j>0;bone.use_deform=True
            bone.align_roll(V((0,-1,0)))
            parent=bone
    bpy.ops.object.mode_set(mode='POSE')
    for b in arm.bones:
        if not b.name.startswith('Long.'):continue
        for c in list(b.collections):c.unassign(b)
        group.assign(b);b.color.palette='THEME09'
        p=rig.pose.bones[b.name];p.rotation_mode='QUATERNION'
        p.lock_location=(True,)*3;p.lock_scale=(True,)*3;p.ik_stretch=0
    rig['Hair chains']=23;rig['Fine threads']=1536
    bpy.ops.object.mode_set(mode='OBJECT')
def make():
    front=Surface('05 • Fringe and face framing locks','hair')
    back=Surface('04 • Waist length layers','hair')
    bob.base(back)
    # Recess the lower scalp into the head instead of retaining the
    # blunt jawline volume of the original short cut.
    for v in back.pts:
        f=smooth(157,264,v.y)
        v.x=508+(v.x-508)*(1-.54*f)
        v.z=4+(v.z-4)*(1-.52*f)
    bob.fringe(front)
    # Sweep the temple layers around the ear and into the long side panels.
    # They turn with the scalp first and merge into the outer rear guides.
    for s,i in [(-1,15),(1,0)]:
        layers=[
          ([(42,120,-46,14,8),(78,155,-39,22,10),(92,195,-25,21,10),(96,230,-8,19,9),(94,260,9,14,8),(88,282,20,8,4),(81,300,27,.1,.1)],'hair side'),
          ([(68,139,-34,6,4),(92,169,-32,16,7),(105,198,-20,13,6),(107,227,-3,11,6),(98,249,18,6,4),(91,266,24,.1,.1)],'hair'),
          ([(50,132,-46,6,4),(73,155,-63,13,8),(85,181,-56,17,8),(93,208,-45,16,8),(93,234,-29,15,8),(85,259,-7,10,6),(81,270,11,5,3),(73,283,13,.1,.1)],'hair'),
          ([(38,119,-57,7,4),(60,143,-72,13,7),(68,180,-78,11,6),(68,209,-79,11,6),(64,234,-73,8,4),(56,247,-69,4,2),(44,256,-67,.1,.1)],'hair'),
          ([(57,155,-78,1,1),(69,181,-86,4,3),(68,210,-85,4,3),(64,227,-80,2,1),(58,238,-75,.1,.1)],'hair side')]
        for ix,(rows,col) in enumerate(layers):
            first=len(front.pts)
            bob.lock(front,[(508+s*x,h,z,w,d) for x,h,z,w,d in rows],col,'side' if ix<3 else 'front',4,12,(-9,12),s*.95,161 if ix<4 else 0,.4)
            for k in range(first,len(front.pts)):
                v=front.pts[k]
                front.skin[k]=mix('head',num(i,1),smooth(185,310,v.y)*(.60 if ix<3 else .13))
    sources=[]
    def lock(i,mesh,rows,col,mode,n,steps,highlight,stroke,twist):
        a=len(mesh.pts)
        bob.lock(mesh,rows,col,mode,steps,n,twist,stroke,highlight,.55 if highlight else 0)
        bind(mesh,a,i)
        sources.append((i,*bob.threads.sources[-1][:3]))
    for i,q in enumerate(curves):
        mesh=front if i>=16 else back
        mode='front' if i>=16 else 'radial'
        phase=i*2.34+.7
        main=[];outer=[];lace=[]
        end=q[-1][0]
        for j,(h,x,z) in enumerate(q):
            f=smooth(180,end,h);a=smooth(100,190,h)
            t=smooth(end+1,end-100,h)
            width=interp(6,16 if i<16 else 13,a)*(.97+.1*sin(.029*h+phase))
            if i<16:width*=1.19-.26*f
            d=interp(3,8,a)
            if i>=16:d*=.83
            fade=sqrt(t) if j<len(q)-1 else 0
            main.append((x,h,z,.12+width*fade,.1+d*fade))
            if h<130:continue
            normal=V((x-508,0,z)).normalized() if h<=230 else V(((x-508)*.004,0,1 if i<16 else -1)).normalized()
            tangent=V((normal.z,0,-normal.x))
            off=sin(phase+h*.019)*width*.59
            p=V((x,h,z))+normal*(d*.86+2.1*sin(phase+h*.035))+tangent*off
            p.y-=f*f*(19+22*cos(phase))
            outer.append((*p,.1+width*(.33+.12*cos(phase))*fade,.08+d*.41*fade))
            if h>=185:
                p+=tangent*(6*sin(h*.033+phase)+f*7)+normal*(5+3*sin(.037*h+i))
                p.y-=f*f*17
                lace.append((*p,.08+1.26*fade))
        lock(i,mesh,main,['hair','hair side','hair','hair','hair side'][i%5],mode,12,4,149+6*sin(phase),(-1)**i,(6*sin(i),23*cos(i)))
        lock(i,mesh,outer,'hair' if i%3 else 'hair light',mode,8,3,0,.72*(-1)**(i+1),(-10,30*sin(i)))
        a=len(mesh.pts)
        mesh.tube(lace,'hair side' if i%2 else 'hair shadow',N=6,steps=3);bind(mesh,a,i)
    # Additional narrow solid strands run along the swept cross sections.
    # Most highlights stay in the same hue family to avoid line noise.
    for n in range(1536):
        i,mesh,c,axes=sources[n%len(sources)]
        u=rng.uniform(-.91,.91);phase=rng.random()*TAU
        start=rng.uniform(.02,.38);end=rng.uniform(.73,1.)
        far=n%15==1
        lift=rng.uniform(2.7,6.7) if far else rng.uniform(.15,1.65)
        width=rng.uniform(.24,.57) if far else rng.uniform(.10,.38)
        tone=rng.random()
        mat='hair side' if tone<.42 else 'hair' if tone<.83 else 'hair light' if tone<.975 else 'hair amber'
        pts=[]
        for j in range(18):
            t=j/17;pos=interp(start,end,t)*(len(c)-1)
            k=min(int(pos),len(c)-2);r=pos-k
            U,N=[axes[k][s].lerp(axes[k+1][s],r).normalized() for s in range(2)]
            w,d=[interp(c[k][s],c[k+1][s],r) for s in (3,4)]
            p=V(c[k][:3]).lerp(V(c[k+1][:3]),r)
            a=unit(u+.16*sin(t*6.9+phase),-.99,.99);b=sqrt(1-a*a)
            p+=U*(a*w+(8 if far else 2.8)*sin(phase+t*7)*t*t)+N*(b*d*(.72+.28*b)+lift*sin(pi*t)**2-1.3*(1-t)**2)
            pts.append((*p,.048+width*sin(pi*t)**.6))
        first=len(mesh.pts)
        mesh.tube(pts,mat,N=4,steps=1,profile=tuple(axes[2][0]));bind(mesh,first,i)
    print('Built 1536 secondary strands',len(back.pts),len(front.pts),flush=True)
    return [back,front]
scene=build.setup()
folder=build.collection('Iris • Geometry')
camera=build.scene_tools(scene,build.collection('Studio • lights and camera'))
rig=skeleton.create(build.collection('Iris • Skeleton'))
bones(rig)
import types
sys.modules['hair']=types.SimpleNamespace(bob=make)
surfaces=build.build_meshes('rig')
objs=[s.build(folder,rig) for s in surfaces]
skeleton.finish(scene,rig,objs,opts)
(here/'guides.json').write_text(json.dumps({'points':paths,'bangs':chains.GUIDES}))
build.engine(scene,'WB')
build.aim(scene,camera,'medium',1080)
delivery.export_glb(scene,rig,here/'rig.glb')
bpy.ops.object.mode_set(mode='POSE')
ink.setup(scene,24,1.1)
rig.animation_data.action=None
motion.configure(rig,'Neutral')
scene.timeline_markers.clear()
scene.frame_set(1)
scene.render.fps=30;scene.frame_end=900
rig.update_tag()
startup.prepare(scene,rig)
bpy.context.view_layer.update()
bpy.ops.wm.save_as_mainfile(filepath=str(ALT/'Iris-long-pose.blend'),compress=True)
