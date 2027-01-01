"""Sculpted auburn bob. The profile and rear fall are inferred."""
from geometry import *

def lock(o,ctrl,color='hair',mode='front',high=False,ridge=False,edge=False):
    path=catmull([tuple(r) if len(r)>4 else (*r,max(.3,r[3]*.35)) for r in ctrl],5)
    points=[V(p[:3]) for p in path]
    nor=[]
    def normal(c,a):
        if mode=='front':
            return V(((c.x-508)*.007,(c.y-168)*.005 if c.y<=168 else .045,-1)).normalized()
        if mode=='side':
            return V(((c.x-508)*.012,-max(0,175-c.y)*.005,-.48)).normalized()
        return V(((c.x-508)*.012,-max(0,175-c.y)*.008,c.z*.012)).normalized()
    last=None; basis=None; data=[]
    N=16
    for i,q in enumerate(path):
        ctr=points[i];w=max(.07,q[3]);t=max(.065,q[4])
        tangent=(points[min(len(points)-1,i+1)]-points[max(i-1,0)]).normalized()
        front=normal(ctr,i)
        right=tangent.cross(front).normalized()
        if basis is not None and right.dot(basis)<0:right=-right
        basis=right
        front=right.cross(tangent).normalized()
        if front.dot(normal(ctr,i))<0:front=-front
        loop=[]
        for j in range(N):
            angle=j*TAU/N
            side=m.sin(angle)
            height=m.cos(angle)*(.83+.17*max(0,m.cos(angle)))
            p=ctr+front*(height*t)+right*(w*side)
            loop.append(o.vert(p))
        if last:
            o.connect(last,loop,color)
        else:o.poly(loop,color)
        last=loop
        data.append((ctr,w,t,right,front))
    o.poly(last[::-1],color)
    def guide(start,end,x0,x1,r,mat):
        entries=[]
        for j,(ctr,w,t,right,front) in enumerate(data):
            frac=j/(len(data)-1)
            if not start<=frac<=end:continue
            u=(frac-start)/(end-start)
            x=interp(x0,x1,u)
            z=m.sqrt(1-x*x)
            center=ctr+front*(z*(.83+.17*z)*t+.09)+right*(w*x)
            width=(.1+.9*m.sin(u*PI))**.83*r
            entries.append((*center,width,max(.08,width*.38)))
        if len(entries)>1:o.tube(entries,mat,N=6,steps=1,profile=tuple(data[len(data)//2][3]))
    if high:
        guide(.32,.52,-.2,-.46,1.42,'hair honey')
        guide(.395,.49,.13,.05,.95,'hair honey')
        if mode=='front':
            guide(.407,.463,-.27,-.39,.66,'hair glint')
            guide(.42,.501,.37,.26,.55,'hair honey')
    if ridge:guide(.3,.88,.72,.83,.50,'hair side' if color=='hair' else 'hair shadow')
    if edge:guide(.17,.99,-.85,-.94,.52,'hair edge')

def bob():
    o=Surface('04 • Bob volume','hair')
    profile=[
        # y, half width, center D, front, rear, frontal opening
        (82,4,3,5,5,.04),(87,33,2,33,34,.04),(98,58,2,59,55,.05),
        (113,76,3,74,70,.14),(129,88,4,86,83,.47),(154,95,4,94,91,.77),
        (179,100,4,99,95,.93),(207,108,1,100,100,.96),(232,111,0,98,103,.87),
        (252,106,0,91,99,.80),(271,94,0,80,85,.73),(281,74,2,55,65,.65),
        (289,52,5,37,49,.67),(294,35,9,25,32,.66)
    ]
    last=None;N=64;ends=[]
    for h,w,d,f,b,cut in catmull(profile,4):
        top=[]
        for j in range(N+1):
            a=cut+(TAU-cut*2)*j/N;cc=m.cos(a)
            r=m.sin(9*a+h*.026)*.68+m.cos(12*a-h*.021)*1.3
            x=508+(w+r)*m.sin(a); y=h+m.sin(a*3)*1.5
            z=d-((f if cc>0 else b)+r)*cc
            top.append(o.vert((x,y,z)))
        if last:o.connect(last,top,(lambda j:'hair side' if h>226 and 3<j<N-3 else 'hair'),False)
        else:o.poly(top,'hair')
        last=top;ends.append(top)
    # Inner lip prevents the cutaway from showing through at grazing angles.
    for seq in [[r[0] for r in ends],[r[-1] for r in ends],ends[-1]]:
        loop=[o.vert((508+(o.pts[i].x-508)*.80,o.pts[i].y-3,o.pts[i].z*.8)) for i in seq]
        o.connect(seq,loop,'hair inner',False)
    # The inner cap fills the parting in overhead views.
    o.loft([(84,508,0,6,7),(93,508,-24,24,24),(106,510,-41,37,24),
            (120,515,-56,31,23),(133,520,-67,18,14),(143,523,-75,7,5)],
            'hair',N=28,steps=3)
    # Lower hair is darker, with separate tapered ends around the neck.
    for side in (-1,1):
        X=lambda v:508+side*v
        for i,(w,h,z) in enumerate([(37,298,4),(52,294,-9),(68,293,-8),(84,284,-1),(97,277,-2),(105,265,-13)]):
            lock(o,[(X(w*.86),207,z+15,10,5),(X(w-3),240,z+1,10,5),
                (X(w-3),h-17,z-7,9,5),(X(w-5),h-6,z-12,4,2),(X(w+(3 if i%2 else -6)),h,z-14,.19,.2)],'hair inner' if i<2 else 'hair shadow','side')
    # Exterior bob facets continue across the back.
    for i in range(15):
        longitude=1.41+i*(TAU-2*1.41)/14
        points=[]
        for j,(h,w,d,f,b,cut) in enumerate(profile[1:]):
            u=j/(len(profile)-2)
            a=longitude+.095*m.sin(i*2+h*.023)
            radius=1.0+.02*m.cos(i+h*.03)
            x=508+m.sin(a)*w*radius
            z=d-(f if m.cos(a)>0 else b)*m.cos(a)*radius
            width=(5+12*m.sin(u*PI))*(.24 if j==0 else (1 if j<11 else .51))
            thick=width*.29
            if j==len(profile)-2:
                x+=4*m.sin(i*2)
                h+=2.8*m.sin(i*2.3)-1.5
                width=.2;thick=.1
            points.append((x,h,z,width,thick))
        lock(o,points,'hair side' if i%3==1 else 'hair','radial',i%3==0,True)
    locks=Surface('05 • Fringe and flyaways','hair')
    # Layered temples. The parting and longer front locks are deliberately asymmetric.
    for s in (-1,1):
        def q(ctrl,color='hair',hi=False,ridge=False,mode='side'):
            lock(locks,[(508+s*x,y,d,w,t) for x,y,d,w,t in ctrl],color,mode,hi,ridge)
        q([(37,99,-31,13,5),(83,141,-35,17,7),(99,186,-27,16,7),(107,222,-25,13,5),(109,249,-28,8,4),(105,264,-26,4,2),(99,270,-23,.2,.2)],'hair side',False,True)
        q([(49,113,-44,22,8),(77,156,-59,20,9),(88,204,-57,16,8),(95,243,-55,14,6),(90,271,-39,8,5),(80,284,-25,.3,.3)],'hair',False,True)
        q([(64,132,-63,11,7),(76,183,-67,11,7),(75,233,-66,12,6),(64,267,-50,10,6),(61,283,-44,5,3),(52,294,-33,.24,.18)],'hair side',False,True)
        q([(65,137,-53,12,6),(78,183,-61,12,7),(80,229,-57,13,7),(85,259,-52,8,4),(75,281,-41,4,3),(68,289,-36,.15,.1)],'hair',False,True)
        # Cheek-framing point.
        q([(31,107,-62,10,5),(57,141,-79,16,7),(68,175,-78,13,6),(71,207,-75,10,6),(66,232,-65,6,4),(56,246,-55,3,2),(46,250,-52,.12,.1)],'hair',True,True,'front')
        # Loose fine strands on the silhouette.
        ah=3.5 if s<0 else 0
        q([(74,149,-14,1,1),(94,178,-7,2.25,1.3),(116,208,-8,2,1.1),(121,229-ah,-7,1.4,1),(115,240-ah,-10,1,1),(107,240-ah,-11,.15,.1)],'hair shadow')
        q([(90,165,0,1.4,.9),(108,203,-9,2.3,1.3),(111,235,-11,1.7,1.1),(115,252,-8,.8,.5),(107,267,-4,.06,.1)],'hair')
        q([(51,220,-42,2.4,2),(59,245,-39,2.8,2.1),(61,270,-37,1.8,1),(71,292,-33,.08,.1)],'hair shadow')
    # Frontal sweep construction. Portions above the hairline overlap the scalp.
    for ctrl,color,hi,ridge,edge in [
        ([(521,104,-62,10,8),(505,119,-76,20,9),(487,149,-92,23,9),(474,178,-91,12,6),(466,192,-83,4,3),(458,201,-74,.2,.16)],'hair side',False,False,True),
        ([(522,106,-62,11,5),(492,118,-76,20,10),(467,144,-87,18,8),(454,176,-82,12,7),(449,198,-76,6,4),(446,217,-68,.15,.15)],'hair',True,True,False),
        ([(518,103,-65,4,5),(479,119,-73,15,6),(452,151,-74,13,7),(440,187,-68,10,5),(441,222,-62,7.5,4),(448,241,-56,4,2),(457,250,-48,.08,.1)],'hair',True,True,False),
        ([(536,111,-66,10,7),(516,125,-88,19,11),(505,149,-95,20,9),(492,174,-100,13,9),(489,189,-95,7,6),(485,207,-87,.13,.1)],'hair',True,True,True),
        ([(530,112,-71,8,5),(520,132,-91,13,8),(515,160,-100,12,7),(507,185,-98,8.4,6),(499,202,-91,3.8,3),(488,213,-79,.03,.1)],'hair',True,True,False),
        ([(525,108,-68,6,5),(528,127,-89,5,4),(530,151,-93,4.5,4),(524,179,-95,3.8,3),(512,208,-87,1.5,1),(502,219,-84,.09,.1)],'hair side',False,False,True),
        ([(527,112,-72,7,5),(542,121,-78,13,9),(559,148,-87,13,8),(563,175,-83,8,6),(563,198,-74,4,2),(567,210,-68,.1,.1)],'hair',True,True,False),
        ([(528,108,-68,2,3),(549,114,-69,10,6),(568,140,-76,13,8),(577,176,-78,10,7),(576,205,-68,6,4),(568,228,-58,.09,.1)],'hair light',True,True,False),
        ([(528,110,-74,2,2),(539,123,-83,7,5),(547,154,-89,6,4),(553,174,-86,2.6,2),(557,190,-80,.04,.1)],'hair side',False,False,False),
    ]:
        lock(locks,ctrl,color,'front',hi,ridge,edge)
    # A split crown curls up from the part.
    for ctrl in [
      [(435,152,-35,4),(457,112,-49,11),(486,93,-42,10),(506,90,-38,8),(521,98,-43,4),(527,112,-58,.1)],
      [(581,142,-37,3),(568,116,-52,10),(550,99,-48,11),(537,96,-38,7),(528,105,-52,3),(526,114,-65,.1)]
    ]:
        lock(locks,ctrl,'hair','front',False,True)
    # Fine locks across the arch of the forehead catch the key light.
    for path in [
      [(527,114,-73,.08),(519,109,-74,.68),(503,110,-72,.6),(485,120,-71,.15)],
      [(506,121,-88,.11),(498,136,-101,.75),(492,148,-105,.39),(490,150,-104,.1)],
      [(554,134,-88,.15),(560,144,-94,.77),(565,154,-90,.16)]
    ]:
        locks.tube(path,'hair honey',N=7,steps=4)
    return [o,locks]
