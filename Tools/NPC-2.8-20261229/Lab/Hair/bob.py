"""Layered Iris haircut. Author in the original A09 camera coordinates.

Hair alone is resculpted. Both meshes retain the original head binding.
Individual locks are closed solids. Narrow highlight strips follow the
actual tessellated surface at constant offsets, without coplanar decals.
"""
from geometry import *
from chains import bind,radial
from detail import Threads
import os,json
threads=Threads()
# The distance mesh keeps the same paths and weighted guide pairs. Lower
# the sampling cost of the locks, the inner cap and the finest flyaways.
far=os.environ.get('IRIS_BENCH_VARIANT')=='crowd'
class HairSurface(Surface):
    def tube(self,*args,**kwargs):
        if far:
            kwargs.update(N=4,steps=1)
        return super().tube(*args,**kwargs)
from math import sin,cos,sqrt,exp,radians
palette.update({
    'hair':'a8563e','hair light':'b76549','hair side':'934433',
    'hair inner':'53262a','hair shadow':'78352e','hair dark':'672c2b',
    'hair honey':'d2885d','hair amber':'bf7050','hair glint':'f0b57b',
    'hair edge':'58282a'
})
def pt(row):
    return V(row[:3])

def normal_at(v,mode):
    h=max(0,180-v.y)
    n=V((v.x-508,-h,v.z-3))
    if mode=='front':n=V(((v.x-508)*.51,-h*.49,-100))
    if mode=='side':n.z=min(n.z,-42)
    if mode=='high':n.y-=38
    return n.normalized()

def lock(mesh,keys,tint='hair',mode='radial',steps=3,N=12,twist=(0,0),ink=0,shine=0,accent=0):
    """Sweep a rounded, slightly keeled cross section along a curling spline."""
    if far:
        steps,N=1,6
        ink=accent=0
    firstIndex=len(mesh.pts)
    curve=catmull(keys,steps)
    path=[pt(row) for row in curve]
    rings=[];axes=[]
    for i,row in enumerate(curve):
        c=path[i];w=max(.09,row[3]);d=max(.075,row[4])
        t=i/(len(curve)-1)
        tan=(path[min(i+1,len(curve)-1)]-path[max(0,i-1)]).normalized()
        n=normal_at(c,mode)
        u=tan.cross(n)
        if u.length<.01:u=axes[-1][0] if axes else tan.orthogonal()
        u.normalize()
        if axes and u.dot(axes[-1][0])<0:u=-u
        v=u.cross(tan).normalized()
        k=radians(interp(twist[0],twist[1],smooth(.12,.98,t)))
        u,v=u*cos(k)+v*sin(k),v*cos(k)-u*sin(k)
        axes.append((u.copy(),v.copy()))
        loop=[]
        for j in range(N):
            a=TAU*j/N
            s=sin(a);z=cos(a)
            # A shallow convex facet towards the center, a thinner underside.
            lift=z*(.72+.28*max(0,z)) if z>=0 else z*.72
            loop.append(mesh.vert(c+u*(w*s)+v*(d*lift)))
        if rings:mesh.connect(rings[-1],loop,tint)
        else:mesh.poly(loop,tint)
        rings.append(loop)
    mesh.poly(rings[-1][::-1],tint)
    threads.mark(mesh,curve,axes,firstIndex,N)
    # Interpolate a band directly on the triangle edges of the curved front.
    # Smooth normal variation lets the cut read as small planes in profile.
    def trace(first,last,s0,s1,r,material,bow=0):
        first=max(1,first);last=min(len(rings)-2,last)
        if last-first<2:return
        previous=None
        for j in range(first,last+1):
            f=(j-first)/(last-first)
            w=max(.085,r*(sin(PI*f)**.65))
            x=unit(interp(s0,s1,f)+bow*sin(f*PI),-.94,.94)
            q=m.asin(x)/TAU*N
            a=m.floor(q);b=a+1
            loop=rings[j];u,v=axes[j]
            normal=(u*x+v*sqrt(1.-x*x)).normalized()
            p=mesh.pts[loop[a%N]].lerp(mesh.pts[loop[b%N]],q-a)+normal*.205
            along=(u*sqrt(1.-x*x)-v*x).normalized()
            band=[mesh.vert(p+along*w),mesh.vert(p+normal*.135),
                  mesh.vert(p-along*w),mesh.vert(p-normal*.15)]
            if previous:mesh.connect(previous,band,material)
            else:mesh.poly(band,material)
            previous=band
        mesh.poly(previous[::-1],material)
    end=len(path)-1
    if ink:
        s=1 if ink>0 else -1
        trace(round(end*.24),round(end*.95),s*.76,s*.91,.51*abs(ink),'hair edge',s*.028)
    if accent:
        s=1 if accent>0 else -1
        trace(round(end*.42),round(end*.87),s*.41,s*.58,.37*abs(accent),'hair amber',.05)
    if shine:
        # Group the broken highlights at the same crown height, not at a
        # fixed fraction of widely varying strand lengths.
        start=next((i for i,p in enumerate(path) if p.y>shine-10),0)
        stop=next((i for i,p in enumerate(path) if p.y>shine+9),start+3)
        mid=max(2,(start+stop)//2)
        trace(mid-2,mid+2,-.23,-.02,1.25,'hair honey')
        if not far and max(r[3] for r in curve)>10:
            trace(mid-1,mid+2,.05,.22,.66,'hair honey')
            trace(mid-2,mid+1,-.54,-.44,.55,'hair amber')

def base(o):
    # Set back the nape and lower shell. The outside outline is made by the
    # large locks themselves, not by a continuous hemispherical edge.
    profile=[
     (84,5,4,5,5,.02),(89,33,2,32,33,.02),(99,58,2,58,54,.055),
     (114,75,2,74,70,.21),(130,85,4,86,81,.5),(151,91,4,91,87,.82),
     (179,94,5,93,91,.94),(204,96,2,95,94,.98),
     (223,94,1,89,93,.94),(242,89,1,82,89,.85),(257,79,3,67,82,.75),
     (267,67,2,58,67,.65),(274,53,2,42,47,.62),(277,42,4,33,38,.55)]
    sections=[]
    for h,w,d,f,b,cut in catmull(profile,1 if far else 3):
        outer=[];inner=[]
        N=24 if far else 54
        for j in range(N+1):
            a=cut+(TAU-2*cut)*j/N
            cc=cos(a)
            off=.9*sin(a*7+h*.035)
            x=(w+off)*sin(a);z=-((f if cc>0 else b)+off)*cc
            outer.append(o.vert((508+x,h,d+z)))
            inner.append(o.vert((508+x*.85,h+(.9 if h<230 else -2),d+z*.85)))
        if sections:
            col='hair' if h<148 else ('hair side' if h<218 else 'hair shadow' if h<242 else 'hair inner')
            o.connect(sections[-1][0],outer,col,False)
            o.connect(sections[-1][1],inner,'hair inner',False)
        sections.append((outer,inner))
    for a,b in (sections[0],sections[-1]):o.connect(a,b,'hair inner',False)
    for k in [0,-1]:o.connect([r[0][k] for r in sections],[r[1][k] for r in sections],'hair inner',False)
    o.loft([(86,508,0,10,10),(98,508,-26,37,30),(114,509,-46,44,26),
            (126,514,-61,35,21),(144,521,-75,19,12),(154,524,-76,10,5)],'hair side',N=24,steps=2)

def back(o):
    # The rear is divided into overlapping broad sections. Each arches away
    # from the neck and turns back in at a different length.
    for i in range(15):
        ang=1.15+(TAU-2.30)*i/14
        bend=.08*sin(i*5.4)
        phase=.3+2.68*i
        side=1 if i<7 else -1
        low=284+9*sin(phase)+3*cos(i*1.4)
        fan=sin(2*i+1)
        ctrl=[]
        for j,(y,r,w,d,da) in enumerate([
           (85,11,4,2,-.32),(96,52,10,4,-.24),(121,82,15,6,-.15),
           (161,96,18,7,-.06),(197,101,20,8,.02),
           (227,106+3*fan,19,8,.04),(249,102+3*fan,16,7,.01),
           (low-15,90+6*fan,11,5,-.07),(low-5,78+6*fan,5,3,-.11),
           (low,64+9*fan,.14,.14,-.08)]):
            a=ang+side*da+bend*sin(y*.036)
            if j>5:a+=.07*sin(i*3.7)*(j-5)/4
            r+=2.3*sin(y*.025+phase)
            ctrl.append((508+r*sin(a),y,4-r*cos(a),w,d))
        start=len(o.pts)
        lock(o,ctrl,['hair','hair side','hair','hair','hair side'][i%5],
            steps=3,N=12,twist=(-7,19*fan),ink=(-1 if i%2 else .85),
            shine=151+6*fan if i%3!=0 else 0,accent=1 if i%4==0 else 0)
        bind(o,start,radial(ang))
    # Wisps lifted clear of the rear quarter are visible from oblique angles.
    for i,a in enumerate([1.68,1.92,2.19,2.40,2.72,3.02,3.37,3.69,3.96,4.21,4.52,4.77]):
        k=1 if a<PI else -1
        f=cos(2.61*i+.65)
        h=277+12*f
        pts=[]
        for y,r,w,t,dr in [(141,80,2,1,-.05),(184,100,6,3,-.07),(213,111,7,4,-.04),
           (235,116+2*f,6,3,.035),(258,114+6*f,4.6,2,.085),
           (h-6,108+7*f,2,1,.15),(h,97+5*f,.095,.08,.19)]:
            ang=a+k*dr
            pts.append((508+r*sin(ang),y,3-r*cos(ang),w,t))
        start=len(o.pts)
        lock(o,pts,'hair' if i%3 else 'hair side',N=10,steps=3,twist=(-8,16*f),ink=.7 if i%2 else 0)
        bind(o,start,radial(a))
    for i,a in enumerate([1.57,1.83,2.10,2.51,2.98,3.49,3.88,4.12,4.57]):
        k=1 if a<PI else -1
        f=sin(i*3.6+.1)
        pts=[]
        for y,r,w,da in [(167,94,.7,-.19),(202,106,1.4,-.10),(223,119,1.65,-.03),
             (243,124+4*f,1.45,.04),(257+8*f,121+2*f,1,.1),(262+8*f,111,.62,.13),(256+9*f,103,.12,.18)]:
            ang=a+k*da
            pts.append((508+r*sin(ang),y,2-r*cos(ang),w))
        start=len(o.pts)
        o.tube(pts,'hair side' if i%2 else 'hair dark',N=6,steps=3)
        bind(o,start,radial(a))
    # Interior layers at the neck. These are also needed for a low camera.
    for s in [-1,1]:
        for i,(x,h,z) in enumerate([(38,294,-6),(53,294,-14),(68,296,0),(79,284,-8)]):
            start=len(o.pts)
            lock(o,[(508+s*x*.79,219,z+6,12,8),(508+s*x,253,z-6,13,7),
               (508+s*(x-4),h-14,z-15,9,5),(508+s*(x-6),h-4,z-20,4,2),
               (508+s*(x-1),h+2*s,z-19,.1,.1)],'hair inner' if i<2 else 'hair shadow','side',N=10)

            bind(o,start,12+int(s>0))

def sides(o):
    for s in [-1,1]:
        groups=iter([12,12,14,14,14,14,16,16])
        def strand(rows,col='hair',ink=0,shine=0,twist=(0,0),mode='side',accent=0,n=12):
            start=len(o.pts)
            lock(o,[(508+s*x,y,z,w,t) for x,y,z,w,t in rows],col,mode,4,n,twist,ink*s,shine,accent*s)
            bind(o,start,next(groups)+int(s>0))
        # Dark, tapering mid layer. Unequal lengths keep the hem open.
        strand([(57,122,-39,14,7),(83,171,-42,20,9),(94,217,-35,19,10),
          (93,249,-37,17,9),(82,275,-40,10,6),(71,288,-38,4,3),
          (60,294+3*s,-38,.12,.12)],'hair shadow',1,0,(3,-18))
        strand([(31,113,-43,10,6),(67,143,-63,19,7),(77,180,-68,16,8),
          (80,212,-63,20,9),(75,243,-65,17,8),(66,269,-56,11,6),
          (57,284,-49,5,3),(47,292-2*s,-45,.10,.08)],'hair side',-1,158,(18,-5))
        # Outermost curls. The visible ends turn slightly outwards.
        strand([(64,139,-33,4,2),(92,178,-29,11,6),(104,207,-29,13,7),
          (113,234,-24,9,5),(115,254,-17,6,3.5),(110,267+s,-12,3.2,2),
          (103,272+3*s,-10,.15,.1)],'hair side',1,0,(6,31))
        strand([(42,115,-40,10,5),(76,142,-54,19,7),(92,181,-54,15,8),
          (96,216,-52,15,8),(99,247,-46,12,6),(96,270,-36,7,4),
          (88,281,-30,3,2),(81,286-3*s,-28,.14,.09)],'hair',1,151,(12,-17),accent=-.9)
        # Soft taper around the jaw, then a kicked-out end over the collar.
        strand([(43,114,-52,8,4),(71,153,-66,14,8),(83,189,-66,14,7),
          (87,223,-69,15,8),(83,252,-64,14,7),(76,271,-57,10,5),
          (61,284,-52,6,3),(47,289+3*s,-51,.1,.09)],'hair',-1.1,159,(-7,21),accent=.9)
        strand([(87,208,-51,4,2),(89,238,-57,9,5),(84,263,-49,8,4),
          (75,281,-42,5,2.8),(69,289,-42,2,1.3),(62,296-2*s,-42,.14,.1)],'hair side',1)
        # Face-framing locks sweep back towards the cheekbones.
        strand([(26,107,-64,9,4),(51,123,-73,15,8),(67,153,-80,15,7),
          (74,182,-81,15,8),(74,209,-81,12,6),(68,231,-76,9,5),
          (59,242,-69,5,3),(45,250+1*s,-62,.08,.08)],'hair',1.25,145,(1,-11),'front',-1)
        strand([(50,130,-67,2,1),(64,156,-83,5,3),(70,184,-86,4.8,2),
          (68,209,-85,3,2),(65,223,-82,1.4,1),(60,231,-78,.1,.06)],'hair side',-.64,0,(2,17),'front',n=8)
        # Detached temple loop, and two fine secondary points.
        loose=iter([21,14,12])
        for rows,col in [
         ([(78,152,-29,1),(93,176,-39,2),(111,206,-33,2.25),(123,231-2*s,-31,1.65),
           (124,243,-30,1.2),(118,251,-30,.9),(110,252,-28,.35)],'hair dark'),
         ([(68,178,-66,.66),(84,205,-74,1.5),(92,228,-69,1.8),(93,251,-60,.95),
           (87,266,-55,.09)],'hair shadow'),
         ([(54,198,-54,.6),(55,230,-60,1.55),(62,253,-54,1.38),(60,272,-50,.62),
           (54,282,-49,.13)],'hair dark')]:
            start=len(o.pts)
            o.tube([(508+s*x,y,z,w) for x,y,z,w in rows],col,N=7,steps=4)
            bind(o,start,next(loose)+int(s>0))

def fringe(o):
    def f(group,ctrl,col='hair',ink=1,hi=148,twist=(-5,8),accent=0):
        start=len(o.pts)
        lock(o,ctrl,col,'front',4,12,twist,ink,hi,accent)
        if group:bind(o,start,group)
    # Split hairline. A softly raised double ridge arches over the part.
    f(None,[(432,152,-36,.5,.3),(459,107,-45,13,7),(490,92,-30,14,6),
            (507,91,-22,12,5),(516,97,-40,9,4),(525,108,-61,.15,.1)],
       'hair',.95,0)
    f(None,[(579,132,-39,4,2),(561,110,-48,14,7),(548,97,-37,13,6),
            (532,94,-24,11,5),(523,97,-43,7,4),(521,111,-60,.13,.1)],'hair side',0,0)
    # Two opposed waves bridge the front opening at the crown.
    f(18,[(520,101,-50,4,3),(498,105,-65,13,8),(471,122,-77,18,9),
           (451,159,-83,18,9),(447,183,-80,10,6),(444,208,-70,5,3),
           (450,223,-65,.12,.12)],'hair',1.12,149,(18,-10),-.9)
    f(18,[(521,101,-52,6,4),(496,115,-75,16,8),(474,144,-89,17,9),
           (463,166,-90,13,7),(458,188,-83,6,5),(453,205,-74,.14,.1)],
           'hair side',-.95,142,(-7,17))
    f(18,[(519,102,-58,6,4),(500,112,-80,11,6),(478,139,-90,14,7),
            (472,160,-96,11,6),(466,181,-92,6,3),(457,201,-83,.13,.15)],
           'hair',1,149,(2,-22))
    f(19,[(521,106,-62,5,3),(505,124,-89,15,8),(497,145,-98,16,8),
           (489,170,-100,16,7),(485,188,-94,10,5),(476,199,-91,4,2),
           (468,204,-84,.12,.09)],'hair side',1.15,151)
    f(19,[(519,107,-65,4,4),(508,122,-91,12,6),(502,145,-100,16,7),
            (494,171,-102,12,5),(486,191,-97,6,3),(477,202,-89,.09,.08)],
            'hair',-1.1,151,(-5,16),.7)
    f(19,[(523,106,-65,4,3),(522,131,-92,12,6),(517,156,-101,11,6),
          (510,181,-102,8,5),(500,198,-96,5,3),(487,209,-88,.12,.09)],
          'hair',.87,156,(8,-9))
    f(19,[(526,116,-77,.12,.1),(526,138,-94,5,3),(525,164,-101,4,2.6),
            (518,191,-100,3.5,2),(509,206,-91,2,1),(499,214,-87,.13,.08)],
           'hair side',-.96,0)
    f(20,[(524,109,-68,3,2),(546,121,-81,13,9),(562,143,-88,16,8),
           (568,165,-87,13,7),(570,187,-82,7,4),(565,210,-69,.13,.09)],
           'hair',-1.2,142,(14,-16))
    f(20,[(529,113,-76,2,1),(541,124,-85,9,5),(550,150,-91,8,5),
          (555,173,-90,4,2.5),(556,197,-82,.12,.1)],'hair side',.87,155)
    f(20,[(525,100,-54,3,2),(541,108,-69,11,6),(564,130,-79,13,6),
          (580,163,-81,12,6),(582,193,-78,8,5),(578,208,-68,4,3),
          (570,221,-59,.12,.1)],'hair',.95,143,(-4,7),-.9)
    for group,curve in [
      (18,[(507,121,-91,.35),(483,144,-100,1.12),(477,169,-102,.66),(468,189,-92,.09)]),
      (19,[(522,130,-92,.31),(531,146,-99,.92),(531,165,-100,.86),(527,186,-97,.12)]),
      (20,[(548,141,-90,.32),(559,162,-95,.94),(561,186,-84,.9),(559,195,-78,.12)])]:
        start=len(o.pts);o.tube(curve,'hair edge',N=6,steps=3);bind(o,start,group)

def bob():
    o=HairSurface('04 • Bob volume','hair')
    bangs=HairSurface('05 • Fringe and flyaways','hair')
    base(o);back(o);sides(bangs);fringe(bangs)
    count=0 if far else int(os.environ.get('IRIS_EXTRA_THREADS','384'))
    main=threads.layer(count)
    print('Hair groups',main,'main locks plus',count,'additional threads',flush=True)
    return [o,bangs]
