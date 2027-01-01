"""A09 body profiles fitted to frontal references. Depth is an explicit design prior.
All geometry is expressed in the original rig's authoring coordinates.
"""
from math import cos, sin, exp, pi, sqrt, asin
import geometry as g
from geometry import V, Surface, catmull, interpolate_at, segment_weights, smooth, mix, interp
from layout import ARM, LEG, BODY, SIDES, TAIL, torso_bind

C=506
N=64
def clamp(x,a,b): return min(b,max(a,x))

def set_layout(sex,fit,extra=None):
    male=sex=='male'
    cx=fit['hips']/4
    sy=fit['shoulderY']
    shoulder=fit['shoulders']*.5-fit['arm']*.55
    arm_offset=max(shoulder+2,fit['waist']*.5+fit['arm']*.65+5)
    wrist_offset=fit['hips']*.50+34
    # The resting palm and fingers continue approximately 109 units below the IK point.
    wrist_y=(extra['fingertipY']-109) if extra else (782 if male else 791)
    for s,side in SIDES:
        ARM[side]=[(C+s*shoulder,sy+36,2),(C+s*arm_offset,sy+224,22),(C+s*wrist_offset,wrist_y,-11)]
        dx=cx*.94
        LEG[side]=[(C+s*cx,fit['hipY']-1,4),(C+s*cx*.95,fit['kneeY'],-11),
                   (C+s*dx,1380,9),(C+s*(dx+8),1440,-85),(C+s*(dx+13),1452,-133)]
    BODY['base']=(C,fit['hipY']-7,2)
    BODY['mid']=(C,fit['waistY'],3)
    BODY['top']=(C,sy+9,5)
    BODY['neck']=(508,fit['chinY']-29,9)
    # Nine segments, including a buried root at the back of the pelvis.
    h=fit['hipY']-65
    scale=((extra['tailExtent'] if extra else (326 if male else 314))-43)/319
    # The coat continues beyond the centerline. Keep the root anchored to the pelvis.
    high=(extra['tailTopY'] if extra else (688 if male else 640))+29-h
    low=(extra['tailBottomY'] if extra else (898 if male else 892))-46-h
    TAIL[:]=[(C+x*scale,h+y,z) for x,y,z in [(0,0,51),(55,14,111),(120,51,154),
        (169,low*.79,168),(229,low,168),(291,low*.87,163),(319,low*.42,153),
        (301,high+36,137),(257,high,136),(210,high+14,136)]]

def tail():
    """A softly tapered brush with flowing guard locks bound to the nine tail bones."""
    from random import Random
    rng=Random(241)
    obj=Surface('12 • Brush tail','ear','tail.01')
    weights=[(0,'tail.01')]
    for i in range(1,9):
        weights.extend([(i-.35,'tail.%02d'%i),(i+.35,'tail.%02d'%(i+1))])
    radius=[15,18,21,29,36,40,39,35,28,10]
    data=catmull([(*p,r) for p,r in zip(TAIL,radius)],8)
    pts=[V(p[:3]) for p in data]
    v=(pts[-1]-pts[-2]).normalized()
    data.extend([(*(pts[-1]+v*i),r) for i,r in [(4,7),(8,3),(11,.25)]])
    obj.tube(data,'ear',lambda p,t:segment_weights(t*75/8,weights),
             N=22,steps=1,profile=(0,0,1),tag='param')
    g.palette.update({'tail warm':'a8533f','tail deep':'974934'})
    for j in range(8):
        for i in range(9):
            start=int(10+j*7+rng.uniform(-2,2))
            end=min(72,start+rng.randint(9,14))
            path=[]
            a=2*pi*(i+.5*(j%2)+rng.uniform(-.14,.14))/9
            for k in range(start,end+1):
                t=(k-start)/(end-start)
                tangent=(pts[min(72,k+1)]-pts[k-1]).normalized()
                normal=V((-tangent.y,tangent.x,0)).normalized()
                angle=a+.22*t
                axis=normal*cos(angle)+tangent.cross(normal)*sin(angle)
                lift=8*t**3
                p=pts[k]+axis*(data[k][3]*(.63+.39*t)+lift)
                r=(1-t**1.56)*min(11,data[k][3]*.41)+.10
                path.append((*p,r,r*.89))
            obj.tube(path,rng.choice(['ear','ear','ear','tail warm','tail deep']),
                     lambda p,t:segment_weights(interp(start,end,t)/8,weights),
                     N=7,steps=1,tag='param',profile=(0,0,1))
    return obj

def local_bind(p):
    side='R' if p.x<C else 'L'
    weight=torso_bind(p)
    return mix(weight,'clavicle.'+side,smooth(51,115,abs(p.x-C))*smooth(284,337,p.y)*smooth(455,365,p.y)*.78)

def limb_bind(p):
    side='R' if p.x<C else 'L'
    hip,knee,*_=LEG[side]
    dx=abs(p.x-C)
    v=mix('pelvis','thigh.'+side,smooth(hip[1]-66,hip[1]+87,p.y+smooth(33,112,dx)*21)
         *smooth(0,19,dx+(p.y-hip[1]-48)*.48))
    v=mix(torso_bind(p),v,smooth(607,685,p.y))
    return segment_weights(p.y,[(knee[1]-52,v),(knee[1]+46,'calf.'+side),
                                (1350,'calf.'+side),(1395,'foot.'+side)])

def ring_line(o,ring,material,radius):
    o.tube([(*o.pts[i],radius) for i in ring],material,N=6,steps=1,loop=True,profile=(0,1,0))

class Trunk:
    def __init__(self,sex,fit):
        self.male=sex=='male'
        self.f=fit
        m=self.male
        neck=32 if m else 26
        sy,cy,wy,py,gy=[fit[i] for i in ('shoulderY','chestY','waistY','hipY','crotchY')]
        c,w,h=[fit[i]/2 for i in ('chest','waist','hips')]
        # The target for a covered section includes the visible cotton layer.
        if m:
            c-=2.1
            w-=3.75
            h-=2
        self.fork=gy-27
        self.brief=wy+(py-wy)*(.59 if m else .51)
        self.start=fit['chinY']-47
        self.crest=sy-8
        self.center=cy
        shoulder=fit['shoulders']*.5-fit['arm']*.41
        # Independent front and rear radii. A frontal drawing alone cannot measure these.
        self.table=catmull([
            (self.start,neck+1,34,35),
            (fit['chinY']+5,neck,32,34),
            (sy-25,neck+5,33,36),
            (sy-13,shoulder*.53,36,43),
            (sy-3,shoulder*.87,40,49),
            (sy+9,shoulder,46,55),
            (sy+35,shoulder*.943,52,60),
            (cy-45,c-.5,58 if m else 60,62),
            (cy-12,c,63 if m else 69,63),
            (cy+13,c*.986,62 if m else 66,61),
            (cy+40,interp(c,w,.50),56,57),
            (interp(cy,wy,.7),interp(c,w,.85),51,54),
            (wy,w,48 if not m else 53,53),
            (wy+32,w+(h-w)*.118,52,57),
            (wy+(py-wy)*.49,interp(w,h,.51),57,65),
            (wy+(py-wy)*.75,interp(w,h,.86),61,73),
            (self.fork-10,h,64,77),
            (self.fork+1,h,64,76)],4)
        if any(a[0]>=b[0] for a,b in zip(self.table,self.table[1:])):
            raise ValueError('Non-monotone profile. Check landmark spacing.')
    def point(self,y,a,offset=0):
        r,front,back=interpolate_at(self.table,y)
        center=interp(508,C,smooth(self.start,self.crest,y))
        x=sin(a)*(r+offset)
        z=4-cos(a)*((front if cos(a)>0 else back)+offset)
        if cos(a)>0:
            relief=(2.3 if self.male else 6.8)
            z-=cos(a)*relief*exp(-((abs(x)-41)/31)**2-((y-self.center+4)/30)**2)
            z-=1.5*exp(-((y-self.f['waistY']-44)/38)**2)*(cos(a)**2)
        return V((center+x,y,z))
    def skin(self):
        o=Surface('06 • Torso and pelvis','skin',local_bind)
        prev=None
        for y,*_ in self.table[:-1]:
            ring=[o.vert(self.point(y,j*2*pi/N)) for j in range(N)]
            if prev: o.connect(prev,ring)
            else:o.poly(ring)
            prev=ring
        # End with one shared ring exactly at the origin of the lower-body fork.
        ring=[o.vert(self.point(self.fork,j*2*pi/N),limb_bind) for j in range(N)]
        o.connect(prev,ring)
        if not self.male:
            # A small curved line follows the abdomen at the navel.
            row=self.f['waistY']+41
            o.tube([(*self.point(row+v,u/78,.33),r)
                    for u,v,r in [(-2,-3,.09),(0,-1,1),(0,2,1.14),(1,5,.12)]],
                   'skin shade',N=6,profile=(1,0,0))
        return o,ring
    def top(self):
        o=Surface('07 • White tank' if self.male else '07 • Cotton sports bra','cotton',local_bind)
        sy,cy=self.f['shoulderY'],self.center
        front=sy+63 if self.male else cy-25
        back=sy+27 if self.male else cy-23
        def chest_edge(a):
            # Center scoop and a slightly raised binding at each strap.
            base=front if cos(a)>=0 else back
            u=abs(sin(a))
            return interp(base-(12 if self.male else 21)*smooth(.02,.81,u),cy+1 if self.male else cy+5,smooth(.67,1,u))
        def bottom(a):
            return self.brief+12+cos(a)*2 if self.male else cy+43-3*cos(a)
        prev=None
        for j in range(29):
            fraction=j/28
            def pt(a):
                y=interp(chest_edge(a),bottom(a),fraction)
                ease=2.95 if not self.male else 3.35+smooth(cy+22,self.brief,y)*1.45
                return self.point(y,a,ease)
            ring=[o.vert(pt(2*pi*i/N)) for i in range(N)]
            if prev:o.connect(prev,ring,'binding' if j>=26 else 'cotton')
            if j in (0,25,28):ring_line(o,ring,'seam' if j!=25 else 'binding',.84 if j!=25 else .52)
            prev=ring
        # Straps trace the changing radius of the shoulder, including the back.
        for s in (-1,1):
            centerx=(.615 if self.male else .70)*(self.f['chest']*.5)
            width=33 if self.male else 9
            previous=None
            for j in range(37):
                row=[]
                for i in range(9):
                    x=centerx+width*(i/8-.5)
                    roof=next(y for y,w,*_ in self.table if w>=x)
                    start=front if j<=18 else back
                    for _ in range(3):
                        u=asin(min(.998,x/interpolate_at(self.table,start)[0]))
                        start=chest_edge(u if j<=18 else pi-u)+4
                    y=interp(roof,start,(abs(18-j)/18)**1.32)
                    r=interpolate_at(self.table,y)[0]
                    u=asin(min(.99998,x/r))
                    angle=s*(u if j<=18 else pi-u)
                    v=self.point(y,angle,4.45 if self.male else 4)
                    if j==18:v.z=4
                    if j in (17,18,19):v.y-=1
                    row.append(o.vert(v))
                if previous:o.connect(previous,row,lambda k:'binding' if k in (0,7) else 'cotton',loop=False)
                previous=row
        return o


    def lower(self,body,split):
        fit=self.f
        bottom=Surface('09 • Cotton boxer briefs' if self.male else '09 • White cotton briefs','cotton',limb_bind)
        def wearing(y,a):
            return self.point(y,a,3.1)
        def cloth_row(y_at):
            return [bottom.vert(wearing(y_at(2*pi*i/N),2*pi*i/N)) for i in range(N)]
        def border(a):
            # A higher leg opening on the front, more coverage at the back.
            if self.male:return self.fork
            return self.fork-(self.fork-self.brief-33)*abs(sin(a))**1.6*(.97+.30*cos(a))
        prev=None
        for j in range(16):
            if j<3:
                row=cloth_row(lambda a:self.brief+6*j)
            else:
                row=cloth_row(lambda a:interp(self.brief+12,border(a),(j-2)/13))
            if prev:bottom.connect(prev,row,'binding' if j<=2 else 'cotton')
            if j==0 or j==2 or (j==15 and not self.male):
                ring_line(bottom,row,'seam' if j!=2 else 'binding',.8)
            prev=row
        shorts=prev
        # Split the continuous pelvic section into two rings. The inner arc
        # is shared between sides, including the short bridge between the legs.
        k=fit['kneeY']
        gy=fit['crotchY']
        h=fit['hips']/2
        tr=min(h*.497,fit['thigh']*.5+(-1.05 if self.male else 1.55))
        dx=max(h*.5+1.8,tr+2.7)
        calf=1.08 if self.male else 1.
        split_links={}
        for sign,side in SIDES:
            ankle=abs(LEG[side][2][0]-C)
            knee=abs(LEG[side][1][0]-C)
            # All sections use the same seam direction and vertex order.
            profile=catmull([
                (gy+26,dx,3,tr,tr*1.05,tr*1.19),
                (gy+(53 if self.male else 60),dx-.4,1,tr*.963,tr*1.02,tr*1.12),
                (gy+104,interp(dx,knee,.26),-2,tr*.854,tr*.96,tr*.948),
                (interp(gy,k,.73),knee,-7,tr*.65,44,43),
                (k-20,knee,-11,32*calf,37,35),
                (k,knee,-11,30*calf,36,32),
                (k+28,knee,-8,29.5*calf,32,34),
                (k+82,knee+.8,1,34*calf,33,43),
                (k+115,knee+1,5,34.7*calf,31,44),
                (k+147,knee+.5,7,32*calf,29,39),
                (interp(k,1340,.78),ankle,10,23*calf,25,28),
                (1340,ankle,11,19*calf,22*calf,22*calf),
                (1360,ankle,10,18.5*calf,21*calf,21*calf),
                (1373,ankle,9,20*calf,23*calf,23*calf),
                (1380,ankle,9,21*calf,24*calf,24*calf),
                (1389,ankle,8,20*calf,23*calf,23*calf),
                (1395,ankle,7,18*calf,21*calf,21*calf)],3)
            def legpoint(section,j,ease=0):
                y,w,d,rx,front,back=section
                a=(j-5)*2*pi/42
                sx=sin(a)
                z=cos(a)
                # Patella and contour of the inner calf.
                x=w+sx*(rx+ease)
                depth=d-z*((front if z>0 else back)+ease)
                depth-=max(0,z)**4*2.3*exp(-((y-k)/23)**2)
                return V((C+sign*x,y,depth))
            def crotch(obj,half,cloth):
                shared=split_links.setdefault(1 if cloth else 0,{})
                for i in range(1,10):
                    t=i/10
                    if i not in shared:
                        point=V((C, self.fork+27*sin(pi*t)**.8+(3 if cloth else 0),interp(80,-60,t)))
                        shared[i]=obj.vert(point,limb_bind)
                    half.append(shared[i])
                return half
            half=crotch(body,[split[(sign*j)%N] for j in range(33)],False)
            if self.male:
                bot_half=crotch(bottom,[shorts[(sign*j)%N] for j in range(33)],True)
            else:
                # A narrow gusset continues the curved leg openings.
                if sign<0:
                    front=[shorts[i%N] for i in range(-2,3)]
                    for i in range(1,15):
                        t=i/15
                        mid=[bottom.vert((C+j*(15+6*cos(2*pi*t)),self.fork+31*sin(pi*t)**.8-4*abs(j),
                                            interp(-63,84,t))) for j in range(-2,3)]
                        bottom.connect(front,mid,loop=False)
                        front=mid
                    bottom.connect(front,[shorts[32-i] for i in range(-2,3)],loop=False)
            last=half
            if self.male:clast=bot_half
            for j in range(1,7):
                t=j/7
                row=[body.vert(body.pts[v].lerp(legpoint(profile[0],i),t),limb_bind) for i,v in enumerate(half)]
                body.connect(last,row)
                last=row
                if self.male:
                    crow=[bottom.vert(bottom.pts[v].lerp(legpoint(profile[0],i,3),t)) for i,v in enumerate(bot_half)]
                    bottom.connect(clast,crow)
                    clast=crow
            for j,section in enumerate(profile):
                row=[body.vert(legpoint(section,i),limb_bind) for i in range(42)]
                body.connect(last,row)
                last=row
                if self.male and j<=3:
                    crow=[bottom.vert(legpoint(section,i,3)) for i in range(42)]
                    bottom.connect(clast,crow,'binding' if j==3 else 'cotton')
                    clast=crow
                    if j==3:ring_line(bottom,crow,'seam',.68)
            body.poly(last)
        return bottom

def arm(s,side,fit):
    # Keep the detailed palm and independent fingers of the existing A09 rig.
    import hands
    shoulder,elbow,wrist=ARM[side]
    old=hands.arm_hand(s,side)
    a,b,c=shoulder[0],elbow[0],wrist[0]
    y=fit['shoulderY']
    r=fit['arm']/2
    ew=elbow[1]; wy=wrist[1]
    def bind(p):
        return segment_weights(p.y,[(ew-38,'upper.'+side),(ew+32,'fore.'+side),
                                     (wy-21,'fore.'+side),(wy+18,'hand.'+side)])
    o=Surface('10 • Arm and hand.'+side,'skin',bind)
    shape=[(y,a-s*r*.57,4,5,7),
        (y+9,a-s*r*.27,3,r*.94,r*1.12),
        (y+28,a,2,r*1.125,r*1.29),(y+55,a,4,r*1.09,r*1.19),
        (y+91,a+s,8,r*1.111,r*1.15),(y+127,interp(a,b,.37),12,r*1.073,r*1.129),
        (y+164,interp(a,b,.7),17,r*.961,r*1.023),
        (ew-19,b,21,r*.805,r*.88),(ew,b,22,r*.802,r*.86),
        (ew+22,interp(b,c,.10),20,r*.867,r*.9),
        (ew+46,interp(b,c,.245),17,r*.94,r*.956),
        (ew+68,interp(b,c,.37),12,r*.871,r*.929),
        (ew+99,interp(b,c,.57),6,r*.75,r*.816),
        (wy-46,interp(b,c,.81),-3,15.7,17.9),
        (wy-15,c,-9,13.8,15.7),(wy,c,-11,13.6,15.6),(wy+13,c,-11,12.2,15.1)]
    o.loft(shape,N=26,steps=3)
    # Skip the original 16-section forearm and its two decorative elbow arcs.
    begin=(15*3+1)*28+2*7*6
    assert all(w.get('hand.'+side,0)==1 for w in old.skin[begin:begin+28])
    offset=len(o.pts)-begin
    for p,w in zip(old.pts[begin:],old.skin[begin:]):o.vert(p,w)
    for face,mat in zip(old.faces,old.assign):
        if min(face)>=begin:o.poly([q+offset for q in face],mat)
    return o

def assemble(sex,fit):
    import pilot_feet
    g.palette.update({'cotton':'f9f7ff','seam':'c7bed1','binding':'edeaf6'})
    t=Trunk(sex,fit)
    skin,ring=t.skin()
    lower=t.lower(skin,ring)
    skin.name='06 • Fitted body'
    parts=[skin,t.top(),lower]
    for s,side in SIDES:
        parts.extend([arm(s,side,fit),pilot_feet.make(s,side,sex)])
    return parts
