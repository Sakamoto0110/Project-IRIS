"""Sculpted face, expression topology and articulated ears."""
from geometry import *

def rounded_jaw(upper, chin_y):
    """Continue a cheek section to the chin, using relative radii.

    Keep the width through the mouth corners, then roll into the underside
    in both axes. The last rings get closer in height for a smooth tip.
    Each row is descent, half-width ratio, forward reach and section
    thickness. The final ring has a small positive area for the cap.
    """
    h,x,d,w,front,back=upper[-1]
    arc=[
        (.360,.736,.978,.838),
        (.582,.540,.953,.656),
        (.755,.370,.924,.475),
        (.895,.214,.889,.296),
        (.965,.120,.840,.150),
        (1.00,.016,.754,.020),
    ]
    result=list(upper)
    for t,width,near,thickness in arc:
        depth=thickness*(front+back)
        center=d-near*front+depth*.54
        result.append((h+(chin_y-h)*t,x,center,w*width,depth*.54,depth*.46))
    return result

FACE=[
    # height, center x, center depth, half width, front, back
    (96,508,8,3,7,7),(102,508,7,33,35,34),(117,508,6,58,61,61),
    (138,508,4,71,73,76),(162,508,3,75,81,82),(185,508,2,74,83,84),
    (205,508,1,71,83,84),(222,508,0,68.5,84,83),(238,508,-1,64.5,85,76),
    (247,508,-3,59,83,73),(258,508,-7,54,80,65),(270,508,-14,45,73,54),
    (280,508,-21,34,64,43),(289,508,-33,19.2,51,27),(295,508,-51,8,28,15),
    (297.5,508,-64,2,10,6)
]
IRIS_FACE=tuple(FACE)
PROFILE=catmull(FACE,4)
EXP=.91
FITTED=False

def features(x,h):
    nose=8.2*m.exp(-((x-508)/5.8)**2-((h-242)/7.0)**2)+4.3*m.exp(-((x-508)/6)**2-((h-227)/16)**2)
    cheek=1.8*m.exp(-((abs(x-508)-35)/20)**2-((h-238)/14)**2)
    if FITTED:
        # Add relief below the eye, clear of the eyelids and smile. Both
        # the surface and the expression layers sample this same function.
        cheek+=4.2*m.exp(-((abs(x-508)-40)/17)**2-((h-253)/18)**2)*smooth(224,241,h)
    muzzle=1.75*m.exp(-((x-508)/17)**2-((h-264)/10)**2)
    return nose+cheek+muzzle

def fd(x,h):
    cx,d,w,f,r=interpolate_at(PROFILE,h)
    u=min(.9998,abs((x-cx)/w))
    return d-f*max(0,1-u**(2/EXP))**(EXP/2)-features(x,h)

def sculpt(p,a):
    x,h,d=p
    p.z-=features(x,h)*smooth(.02,.44,m.cos(a))
    return p

def blob(o,x,h,rx,ry,z,mat,key=None,N=28):
    # A nested contour disk on the curved face, oriented toward the viewer.
    def at(a,r):
        u=x+rx*m.cos(a)*r; v=h+ry*m.sin(a)*r
        return o.vert((u,v,fd(u,v)-z))
    center=o.vert((x,h,fd(x,h)-z-.03))
    last=None
    for scale in [.3,.6,.84,1]:
        ring=[at(j*TAU/N,scale) for j in range(N)]
        if last:o.connect(last,ring,mat)
        else:
            for j in range(N):o.poly([center,ring[j],ring[(j+1)%N]],mat)
        last=ring

def stroke(o,ctrl,mat,z,steps=4,N=8):
    o.tube([(x,h,fd(x,h)-z,w,w*.53) for x,h,w in catmull(ctrl,steps)],mat,N=N,steps=1,profile=(0,1,0))

def panel(o,rows,mat):
    prev=None
    for points in rows:
        ids=[o.vert(p) for p in points]
        if prev:o.connect(prev,ids,mat,False)
        prev=ids

def face_skin():
    if FITTED:palette['skin face']=palette['skin']
    o=Surface('01 • Head sculpt','skin face' if FITTED else 'skin')
    o.loft(FACE,N=96,steps=4,exponent=EXP,deform=sculpt)
    def jaw(v):
        w=smooth(267,295,v.y)
        v.y+=4.2*w; v.z+=1*w
        return v
    o.key('Jaw',0,jaw)
    # The small nose sits in relief at the center of the mesh.
    stroke(o,[(508.5,243.8,.10),(509,245.8,.60),(508.7,247.7,.12)],'skin edge',.5)
    blob(o,507.6,240.8,.8,1.55,.55,'skin glow')
    for s in (-1,1):
        o.ball((508+61*s,234,0),(10,16,6),'skin shade')
        o.ball((508+64*s,231,-2),(8,13,5),'skin')
    return o

def expression_keys(o,st,s,side,layer):
    def shut(v):
        x,h,d=v; u=(x-508)*s-39
        closed=224.2-.014*u*u
        if layer=='top':
            new=closed+(h-(203.3+.014*u*u-.09*u))*.44
            # Preserve depth within each strand to avoid collapsing its tube.
            return (x,new,fd(x,new)-4+.60*(d-fd(x,h)+4.5))
        # Sink the narrow iris and whites just behind the eyelid. Retain a
        # small thickness even at full closure for clean silhouette tracing.
        new=closed+(h-217)*.129
        return (x,new,fd(x,new)+1.05+.44*(d-fd(x,h)+1.9))
    o.key('Blink.'+side,st,shut)
    if layer=='iris':
        for name,offset in [('LookLeft',5.1),('LookRight',-5.1),('LookUp',-2.6),('LookDown',3.7)]:
            def gaze(v):
                x,h,d=v
                xx,hh=x,h
                if 'Left' in name or 'Right' in name:xx+=offset
                else:hh+=offset
                u=abs(xx-508)
                ceil=203.1+.014*(u-39)**2-.09*(u-39)
                floor=228.52-.017*(u-35)**2-.072*(u-36)
                hh=unit(hh,ceil,floor)+.012*(hh-(ceil+floor)/2)
                return (xx,hh,fd(xx,hh)+d-fd(x,h))
            o.key(name+'.'+side,st,gaze)

def expressions():
    o=Surface('02 • Eyes and speech','lash')
    for s,side in ((-1,'R'),(1,'L')):
        def x(u):return 508+s*u
        def lo(u):return 228.7-.017*(u-35)**2-.072*(u-36)
        def hi(u):return 203.3+.014*(u-39)**2-.09*(u-39)
        def strokes(ctrl,mat,z):
            stroke(o,[(x(u),h,w) for u,h,w in ctrl],mat,z)
        # Warm cheek gradient and three tapered anime hatching strokes per cheek.
        for spread,mat,z in [(1,'cheek outer',.26),(.78,'cheek mid',.37),(.50,'cheek warm',.48)]:
            blob(o,x(39.7),235.5,11.3*spread,4.0*spread,z,mat)
        for i in (-1,0,1):
            u=40+i*2.8
            strokes([(u-1,236.6,.04),(u,235.5,.23),(u+1,234.3,.04)],'blush',.66)
        st=len(o.pts)
        def whitepart(u,v):
            a=hi(u);b=max(a+.1,lo(u))
            fade=unit(min((u-17)/8,(58-u)/4))
            b=a+max(.64,(b-a)*(1-(1-fade)**2))
            y=interp(a,b,v)
            return (x(u),y,fd(x(u),y)-1.5-.25*m.sin(v*PI))
        panel(o,[[whitepart(17+41*j/40,k/10) for j in range(41)] for k in range(11)],'sclera')
        panel(o,[[tuple(V(whitepart(17+41*j/40,k*.11))+V((0,0,-.31))) for j in range(41)] for k in range(3)],'sclera shade')
        strokes([(19,222,.07),(23,226,.28),(30,228.7,.43),(42,227.2,.42),(49,224.4,.2),(55,221,.08)],'lash warm',2.3)
        strokes([(47,225,.12),(52,221.7,.72),(56,215.8,1.08),(58,209,.32)],'lash',2.7)
        strokes([(21,205,.2),(29,200,.65),(42,198.5,.82),(51,201,.22)],'skin edge',1.2)
        expression_keys(o,st,s,side,'white')
        st=len(o.pts)
        def disk(mid,h,wx,hy,z,mat,top=0,bottom=1):
            def point(i,j):
                u=mid+wx*(i*2-1)
                span=hy*m.sqrt(max(.008,1-(2*i-1)**2))
                y=interp(unit(h-span,hi(u)-.55,lo(u)-.17),unit(h+span,hi(u)-.55,lo(u)-.17),interp(top,bottom,j))
                return (x(u),y,fd(x(u),y)-z)
            panel(o,[[point(j/32,k/8) for j in range(33)] for k in range(9)],mat)
        # Green iris, lower reflected light, pupil, sharp wet highlights.
        disk(34.1,214.7,10.7,14.2,2.55,'eye ring')
        disk(34.1,215.2,9.3,13.1,2.84,'eye upper')
        disk(34.1,216.5,9.1,11.9,3.06,'eye',.43)
        disk(34.1,219.1,7.3,9.55,3.23,'eye light',.56)
        disk(34.1,216.2,4.9,7.7,3.38,'pupil')
        disk(34.1,221.4,2.3,3.4,3.6,'eye upper',.36)
        disk(34.1-6*s,211.8,2.45,3.2,3.71,'white')
        disk(34.1+5.5*s,222.5,1.25,1.25,3.75,'eye glint')
        disk(34.1-2*s,214,.7,1.1,3.8,'white')
        expression_keys(o,st,s,side,'iris')
        st=len(o.pts)
        # The upper eyelash sweeps out past the eye corner.
        strokes([(16,211.4,.1),(20,207.8,.77),(26,205.6,1.72),(33,203.4,2.23),(43,202.9,2.7),(52,204.1,3.43),(56,205.7,2.9),(62,203.7,.16)],'lash',4.5)
        strokes([(50,205.6,.23),(55,206.7,2.25),(57.2,210,1.94),(55.2,218,.1)],'lash',4.51)
        strokes([(53,205.7,.25),(56.1,204.1,.86),(58.3,201.3,.08)],'lash',4.58)
        strokes([(50,204,.36),(53,201.2,.12)],'lash',4.6)
        if FITTED:
            strokes([(49,204,1.3),(54,202.8,1.2),(57,199,.08)],'lash',4.7)
            strokes([(41,203.5,1.1),(46,201.3,1),(48,198.8,.08)],'lash',4.7)
            strokes([(55,206,2),(60,205.5,1.5),(66,203.9,.08)],'lash',4.7)
        expression_keys(o,st,s,side,'top')
        st=len(o.pts)
        strokes([(14,192.5,.28),(22,189.5,1.35),(34,187.1,1.62),(45,187.25,1.10),(54,190,.1)],'brow',1.4)
        for key,shift in [('BrowUp.',-6.5),('BrowDown.',5.5),('BrowTense.',7.2)]:
            def brow(v):
                x0,h,d=v
                y=h+(shift*(1-(abs(x0-508)-16)/24) if key=='BrowTense.' else shift)
                return (x0,y,fd(x0,y)+d-fd(x0,h))
            o.key(key+side,st,brow)
    st=len(o.pts)
    # Closed seam and layered opening, with upper and lower lips sharing endpoints.
    def lip(u):
        return 266.6-1.05*u*u
    def pt(u,v,depth):
        x=508+12.8*u; h=lip(u)+(.12+.30*(1-u*u))*v
        return (x,h,fd(x,h)-depth)
    def mouth_grid(v0,v1,z,mat):
        start=len(o.pts)
        panel(o,[[pt(j/16-1,interp(v0,v1,i/4),z) for j in range(33)] for i in range(5)],mat)
        def opening(p):
            x,h,d=p
            u=unit((x-508)/12.8,-1,1);v=(h-lip(u))/(.12+.3*(1-u*u))
            y=h+(1.7+v*7.2)*(1-u*u)
            return (x,y,fd(x,y)-z)
        o.key('Open',start,opening)
    mouth_grid(-1,1,1.30,'mouth')
    mouth_grid(-.87,-.40,1.42,'teeth')
    mouth_grid(.33,.88,1.45,'tongue')
    # Centerline, which becomes the upper lip on open.
    lipstart=len(o.pts)
    stroke(o,[(495.5,265.3,.19),(501,266.23,.51),(508,266.6,.38),(516,266.3,.46),(521,265.3,.16)],'lips',1.67)
    def top(p):
        x,h,d=p
        y=h-5.5*max(0,1-((x-508)/12.8)**2)
        return (x,y,fd(x,y)+d-fd(x,h))
    o.key('Open',lipstart,top)
    for key,curve,spread in [('Smile',-4.2,.36),('Sad',5.1,-.06),('Round',1.2,-.39)]:
        def shape(p):
            x,h,d=p
            xx=x+spread*(x-508)
            yy=h+curve*((x-508)/13)**2
            return (xx,yy,fd(xx,yy)+d-fd(x,h))
        o.key(key,st,shape)
    return o

def ears():
    ears=[]
    for sign,side in ((-1,'R'),(1,'L')):
        o=Surface('03 • Ear.'+side,'ear','ear.'+side)
        x=lambda u:508+sign*u
        # Slight inward surfaces shaped into the triangular rim.
        controls=[
          (65,x(103),-2,1.4,1.5),(69,x(98),-1,7.0,7),(79,x(87),0,16,14),
          (95,x(78),1,27,19),(115,x(72),1,32,21),(134,x(72),0,26,20),(149,x(76),-1,15,15),(158,x(78),-1,4.5,6)
        ]
        o.loft(controls,'ear',N=32)
        def patch(grid,mat):
            panel(o,[[(x(u),h,d) for u,h,d in row] for row in grid],mat)
        patch([[(99,72,-6),(99.5,72,-7),(101,72,-6)],
               [(84,86,-15),(94,86,-19),(101,86,-12)],
               [(66,105,-22),(84,105,-24),(100,105,-15)],
               [(55,123,-16),(78,123,-24),(98,123,-15)],
               [(66,140,-18),(78,140,-23),(92,140,-15)],
               [(73,151,-15),(79,151,-19),(85,151,-13)]],'ear shade')
        def fur(ctrl,mat='tuft'):
            o.tube([(x(u),h,d,w,t) for u,h,d,w,t in ctrl],mat,N=14,profile=(0,1,0))
        fur([(65,126,-23,10,5),(73,110,-24,14,6),(84,96,-22,9,5),(94,88,-16,.3,.3)])
        fur([(65,124,-25,8,4),(78,112,-27,12,6),(89,106,-23,7,3),(103,102,-18,.18,.2)])
        fur([(66,125,-26,7,3),(79,120,-31,10,5),(93,119,-23,6,3),(105,126,-18,.18,.2)])
        fur([(69,124,-25,8,3),(81,127,-27,8,4),(92,133,-21,5,3),(98,142,-15,.2,.2)])
        fur([(68,129,-21,7,4),(77,137,-18,8,5),(83,152,-11,1,.2)],'tuft shade')
        fur([(71,119,-29,7,3),(78,129,-31,6,4),(87,144,-17,.1,.3)])
        o.tube([(x(u),h,d,w) for u,h,d,w in [(57,114,-17,1.2),(79,90,-16,1.1),(101,70,-6,.2)]],'ear dusk',N=7)
        ears.append(o)
    return ears
