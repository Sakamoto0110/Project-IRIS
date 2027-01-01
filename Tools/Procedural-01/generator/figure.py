"""Fitted clothing, skin and the skinned tail with A09 front registration."""
from layout import *
from hands import arm_hand
from shoes import shoes

def neck(collar_shadow=False):
    def bind(v):return segment_weights(v.y,[(268,'head'),(296,'neck'),(314,'neck'),(354,'chest')])
    o=Surface('06 • Neck and neckline','skin',bind)
    def chin_shadow(v,a):
        if v.y>=273:
            tip=max(0,m.cos(a))**2.3
            if collar_shadow:
                # Meet the shadow panel at the upper edge of the fitted shirt.
                tip=max(tip,.78)
            delta=(7.3*tip-1)*smooth(273,298,v.y)*smooth(308,298,v.y)
            # Keep the shadow arc under the jaw and off the clavicles.
            if v.y<298:v.y+=delta
            else:v.y=298+max(0,tip*7.3-1)+(v.y-298)*(1.-max(0,tip*7.3-1)/10.)
        return v
    rings=o.loft([(241,508,5,22,22),(273,508,5,29.2,30),(298,508,1.5,27.2,27.5),
        (308,508,1,27.2,27.6)],mat=lambda h,a:'skin shade' if h<=298 else 'skin',N=64,cap=False,deform=chin_shadow)
    def neckline(a,t):
        c=V((508+27.2*m.sin(a),308,1-27.6*m.cos(a)))
        edge=cloth_at(325.1,a)
        q=c.lerp(edge,t**1.75)
        q.y=interp(c.y,edge.y,t)
        return q
    prev=rings[-1]
    for i in range(1,11):
        ring=[o.vert(neckline(TAU*j/64,i*.1)) for j in range(64)]
        o.connect(prev,ring)
        prev=ring
    for s in (-1,1):
        points=[]
        for u,t,r in catmull([(.10,.84,.08),(.30,.78,.65),(.56,.85,.47),(.80,.94,.12)],3):
            p=neckline(s*u,t)
            points.append((p.x,p.y,p.z-.24,r))
        o.tube(points,'skin shade',N=6,steps=1)
    return o

TOP=[
 (325,507,1,45,49,40),(330,507,1,65,51.5,46),(338,507,2,92,54,52),(346,507,2,112,54),
 (358,507,2,118,56),(378,507,2,114,60),(400,507,0,105,67,58),
 (425,507,-2,98,77,61),(449,507,-4,96.4,84,60),(469,507,-4,91,81,60),
 (492,507,-4,85,72,59),(518,507,-3,79,64,56),(542,506,-2,73.1,58,54),
 (551,506,-2,74.9,59,54),(559,506,-1,72.4,59,54),(571,506,-1,78.4,59,56),
 (582,506,0,76.5,61,58),(605,506,0,89,66,62),(625,506,1,99,67,73),
 (645,506,1,106,70,78),(655,506,1,111,71,81),(669,506,1,114,73,84)]
TPROFILE=catmull([tuple(p)+(p[4],) if len(p)==5 else p for p in TOP],4)

def cloth_point(v,a):
    x,h,d=v;cs=m.cos(a);s=m.sin(a)
    # Soft fabric creases are continuous in the mesh and follow its bones.
    if cs>0:
        amp=1.25*m.sin(h*.19+2.3*s)+.95*m.sin(h*.123-4.4*s)
        d-=smooth(486,559,h)*smooth(650,602,h)*cs*amp
        d-=m.exp(-((abs(x-507)-43)/29)**2-((h-447)/32)**2)*5
        d+=m.exp(-((x-507)/24)**2-((h-436)/28)**2)*2
        h+=smooth(622,668,h)*18*cs**1.5
    else:
        d+=m.sin(h*.162+4*s)*smooth(475,555,h)*smooth(660,630,h)*1.1*(-cs)
        h+=smooth(623,668,h)*12*(-cs)**1.4
    h+=smooth(365,325,h)*max(0,cs)**1.8*25
    return V((x,h,d))

def cloth_at(h,a):
    cx,d,w,f,r=interpolate_at(TPROFILE,h)
    return cloth_point(V((cx+w*m.sin(a),h,d-(f if m.cos(a)>0 else r)*m.cos(a))),a)

def top():
    def bind(v):
        side='R' if v.x<506 else 'L'
        return mix(torso_bind(v),'clavicle.'+side,smooth(310,358,v.y)*smooth(438,371,v.y)*smooth(36,99,abs(v.x-506)))
    o=Surface('07 • A09 cotton tee','teal',bind)
    rings=o.loft(TOP,N=64,steps=4,deform=cloth_point,cap=False)
    for i,mat in [(0,'teal shade'),(-1,'teal dark')]:
        edge=rings[i];inside=[]
        for n in edge:
            x,h,d=o.pts[n]
            inside.append(o.vert((506+(x-506)*.95,h+(2 if i==0 else -3),d*.95)))
        o.connect(edge,inside,mat)
    # Bound collar and double-stitched lower hem.
    for h,radius,mat in [(325.1,2.1,'teal shade'),(331.4,.72,'teal dark'),(332.3,.6,'teal light'),
                         (653.4,.72,'teal seam'),(655,.44,'teal light'),(668.6,1.3,'teal shade')]:
        rim=[]
        for j in range(64):
            a=j*TAU/64
            p=cloth_at(h,a)
            p.x+=m.sin(a)*.32;p.z-=m.cos(a)*.32
            rim.append((*p,radius))
        o.tube(rim,mat,N=6,steps=1,loop=True,profile=(0,1,0))
    # Short, tapered streaks suggest the crease vocabulary of the reference.
    def streak(data,mat):
        p=[]
        for h,angle,w in catmull(data,3):
            q=cloth_at(h,angle);q.z-=m.cos(angle)*.34;q.x+=m.sin(angle)*.38
            p.append((*q,w,.42))
        o.tube(p,mat,N=8,steps=1,profile=(0,1,0))
    for side in (-1,1):
        for points in [[(378,1.01,.15),(405,1.04,2.4),(437,1.28,.18)],
                       [(442,1.27,.1),(474,1.12,3.2),(506,.65,.12)],
                       [(547,1.17,.08),(556,.97,1.9),(565,.69,.15)],
                       [(575,1.22,.08),(586,.77,2.6),(594,.48,.22)]]:
            streak([(h,a*side,w) for h,a,w in points],'teal shade')
    streak([(467,-.35,.12),(469,-.24,2.5),(465,.015,3.2),(458,.41,.16)],'teal shade')
    streak([(641,-.46,.09),(641,-.15,1.5),(639,.23,2.15),(630,.58,.18)],'teal shade')
    return o

def sleeve(s,side):
    x=ARM[side][0][0]
    def bind(v):
        amount=smooth(336,424,v.y+max(0,s*(v.x-x))*.55)
        return mix('clavicle.'+side,'upper.'+side,amount)
    o=Surface('08 • Sleeve.'+side,'teal',bind)
    profile=[(345,x-s*8,4,7,9),(348,x-s*6,3,15,21),(359,x-s*2,3,24,34),
             (378,x,3,28,39),(401,x,5,29,37),(433,x+s*2,8,29,34),
             (450,x+s*3,9,29.7,33.6),(464,x+s*3.7,10,30.5,33.3)]
    def adjust(p,a):
        p.y-=s*m.sin(a)*smooth(380,465,p.y)*8.9
        return p
    rings=o.loft(profile,N=40,steps=4,deform=adjust,cap=False)
    o.poly(rings[0])
    inner=[o.vert((x+(o.pts[i].x-x)*.76,o.pts[i].y-3,10+(o.pts[i].z-10)*.78)) for i in rings[-1]]
    o.connect(rings[-1],inner,'teal dark')
    for ring,r,mat in [(rings[-5],.68,'teal seam'),(rings[-1],1.1,'teal shade')]:
        o.tube([(*o.pts[i],r) for i in ring],mat,N=7,steps=1,loop=True,profile=(0,1,0))
    # Arc over the shoulder and a narrow line above the underarm.
    seam=[]
    for i,ring in enumerate(rings[3:17]):
        p=o.pts[ring[-s*2]].lerp(o.pts[ring[-s*3]],smooth(1,11,i))
        p.z-=.34
        seam.append((*p,.25+.46*m.sin(PI*i/14)))
    o.tube(seam,'teal seam',N=7,steps=1)
    seam=[]
    for ring in rings[2:]:
        p=o.pts[ring[-s*4]].copy()
        p.z-=.35
        seam.append((*p,.55))
    o.tube(seam,'teal seam',N=7,steps=1)
    return o

LEGSHAPE=[
 # y, distance from center, center depth, half width, front and rear radii
 (778,68,2,63.2,65,76),(807,68.5,0,62.5,63,73),(855,68,-1,55,58,61),
 (915,68.4,-4,44.3,50,51),(966,68,-8,37,42,42),(995,69.2,-11,34.4,39,37),
 (1014,70.4,-11,33.1,38,34),(1035,74,-10,32,34,36),(1066,79.5,-4,32.9,34,39),
 (1103,85,3,35.5,34,46),(1145,87.8,7,36,34,48),(1181,87.9,9,33.4,33,42),
 (1230,86.3,11,26.6,29,33),(1272,85.6,13,22,26,28),(1299,84,13,19.8,24.5,25),
 (1306,84,13,19.2,24,24),(1311,84,13,20.4,25.2,25.5),(1317,84,13,19,23.6,24.3),
 (1334,84,13,18.9,22.5,23.5)]

def pants():
    def bind(p):
        s,side=SIDES[0] if p.x<504 else SIDES[1]
        dx=abs(p.x-504)
        value=mix('pelvis','thigh.'+side,smooth(691,796,p.y+smooth(35,105,dx)*22)*smooth(0,20,dx+(p.y-762)*.42))
        value=mix(torso_bind(p),value,smooth(627,680,p.y))
        return segment_weights(p.y,[(966,value),(1050,'calf.'+side),(1310,'calf.'+side),(1355,'foot.'+side)])
    o=Surface('09 • Leggings, joined hip topology','navy',bind)
    N=40
    def leg_point(row,s,j):
        h,w,d,r,f,b=row
        a=(j-N/8)*TAU/N
        cx=504+s*w+(-s*1.5-5.5)*smooth(940,1300,h)+(4.5*s-.5)*m.exp(-((h-1008)/91)**2)
        v=V((cx+s*r*m.sin(a),h,d-(f if m.cos(a)>0 else b)*m.cos(a)))
        v.z-=m.cos(a)*m.sin(h*.37+s*a*1.7)*1.4*m.exp(-((h-1010)/38)**2)
        v.y+=m.cos(a)*smooth(1300,1334,h)*3.5
        return v
    # Each outer half becomes 30/40 samples of a thigh. Ten shared inseam
    # vertices bridge the fork, keeping the pelvis connected when legs diverge.
    shared={}
    for s,side in SIDES:
        prev=None
        for i,(h,w,d,f,b) in enumerate(catmull([(624,88,1,58,61),(650,103,3,62,69),(679,116,4,66,74),
                    (710,125,4,69,78),(731,130,4,69,80),(745,131,3,68,79)],3)):
            loop=[]
            for j in range(31):
                x0=504+2*smooth(732,624,h)
                a=j*PI/30
                taper=.90+.10*smooth(635,697,h)
                depth_taper=.855+.145*smooth(650,705,h)
                base=V((x0+s*w*m.sin(a)*taper,h,d-(f if m.cos(a)>0 else b)*m.cos(a)*depth_taper))
                fac=smooth(694,746,h)*.91*smooth(0,6,j)*smooth(30,24,j)
                v=base.lerp(leg_point(LEGSHAPE[0],s,j),fac)
                v.y=h
                if j in (0,30):
                    if (i,j) not in shared:shared[(i,j)]=o.vert(v)
                    loop.append(shared[(i,j)])
                else:loop.append(o.vert(v))
            if prev:o.connect(prev,loop,loop=False)
            prev=loop
        # Bridge behind-to-front, with a shallow arch between the legs.
        for j in range(1,10):
            if j not in shared:
                t=j/10
                shared[j]=o.vert((504,745+21*m.sin(t*PI)**.78,82-147*t))
            loop.append(shared[j])
        for h in [752,758,765,771]:
            joined=[]
            for j,k in enumerate(loop):
                v=o.pts[k].lerp(leg_point(LEGSHAPE[0],s,j),(h-745)/33)
                joined.append(o.vert(v))
            o.connect(prev,joined)
            prev=joined
        profile=catmull(LEGSHAPE,4)
        for row in profile:
            ring=[o.vert(leg_point(row,s,j)) for j in range(N)]
            o.connect(prev,ring,'navy cuff' if row[0]>1311 else 'navy')
            prev=ring
        # Fine tapered folds across the knee and lower hem, attached to the pants.
        for marks in [
           [(1003,-.89,.10),(1025,-.70,2.4),(1047,-.32,5.4),(1068,.03,.18)],
           [(1007,.99,.12),(1024,.77,1.4),(1039,.58,.15)],
           [(1291,-.91,.09),(1301,-.61,2.5),(1304,.02,1.7),(1303,.67,.10)],
           [(1312,-.76,.05),(1317,-.23,2.1),(1318,.51,.13)]]:
            trail=[]
            for h,angle,width in catmull(marks,4):
                profile_at=(h,*interpolate_at(profile,h))
                p=leg_point(profile_at,s,angle*N/TAU+N/8)
                p.z-=.23*m.cos(angle)
                p.x+=.25*s*m.sin(angle)
                trail.append((*p,width,.36))
            o.tube(trail,'navy shade',N=6,steps=1,profile=(1,0,0))
        inner=[o.vert(leg_point((1330,84,13,15.5,20,21),s,j)) for j in range(N)]
        o.connect(prev,inner,'navy seam')
        o.tube([(*o.pts[i],.84) for i in prev],'navy seam',N=6,steps=1,loop=True,profile=(0,1,0))
        o.tube([(504+s*x,h,d,w) for x,h,d,w in [(1,754,-63,.3),(19,747,-67,.8),(42,738,-64,.1)]],'navy shade',N=7)
    o.tube([(506,676,-62,.52),(505,706,-65.5,.69),(504,730,-65.6,.75),(504,745,-65.4,.58)],'navy seam',N=7)
    return o

def feline_tail(fluffy=False):
    """Build the nine-joint tail with optional swept, individually tapered fur."""
    o=Surface('12 • Tail','ear','tail.01')
    weights=[(0,'tail.01')]
    for i in range(1,len(TAIL)-1):
        weights.extend([((i-.29)/9,'tail.%02d'%i),((i+.29)/9,'tail.%02d'%(i+1))])
    widths=[11,12.5,12.7,12.8,12.7,12.3,11.9,11.5,11.8,12.4]
    if fluffy:
        widths=[11,12,14,16,17.5,17.8,17.8,17.3,17.9,18.2]
    data=[(*p,r) for p,r in zip(TAIL,widths)]
    smooth_data=catmull(data,6)
    end=V(TAIL[-1])
    axis=(end-V(TAIL[-2])).normalized()
    radius=widths[-1]
    for i in range(1,8):
        angle=i*PI/14.05
        smooth_data.append((*(end+axis*radius*m.sin(angle)),radius*m.cos(angle)))
    o.tube(smooth_data,'ear',lambda p,t:segment_weights(t*61/54,weights),N=20,steps=1,profile=(0,1,0),tag='param')
    if not fluffy:
        return o

    # Match the ear colour, with narrow variations for the overlapping coat.
    from random import Random
    rng=Random(2031)
    for key,other,amount in [('fur pearl','tuft',.54),('fur shade','ear dusk',.32)]:
        palette[key]=''.join('%02x'%round(interp(int(palette['ear'][j:j+2],16),
                                            int(palette[other][j:j+2],16),amount))
                             for j in (0,2,4))
    points=[V(row[:3]) for row in smooth_data[:55]]
    pitch=(points[-1]-points[-2]).length
    def frame(f):
        # Keep the plane of the silhouette continuous as the S-curve turns.
        i=min(53,int(f))
        t=min(1,f-i)
        tangent=(points[i+1]-points[max(0,i-1)]).normalized()
        following=(points[min(54,i+2)]-points[i]).normalized()
        tangent=tangent.lerp(following,t).normalized()
        normal=V((-tangent.y,tangent.x,0)).normalized()
        center=points[i].lerp(points[i+1],t)+axis*max(0,f-54)*pitch
        width=interp(smooth_data[i][3],smooth_data[i+1][3],t)
        return center,normal,tangent.cross(normal),width

    def lock(start,angle,length,lift,width,color,tip=False):
        # Start below the skin so every lock stays rooted during flexion.
        step=(points[min(54,int(start)+1)]-points[int(start)]).length
        span=length/step
        bend=rng.uniform(-.28,.28)
        path=[]
        for u,w,rise in ((0,.62,-2.6),(.25,1.,-.65),(.55,.86,.25),
                         (.79,.48,.46),(1.,.025,1.)):
            center,n,b,r=frame(start+u*span)
            a=angle+bend*(u*u-.15*u)
            radial=n*m.cos(a)+b*m.sin(a)
            if not path:
                profile=b*m.cos(a)-n*m.sin(a)
            distance=r+rise*(lift if rise>0 else 1)
            if tip:
                distance*=1.-.72*u*u
            path.append((*(center+radial*distance),w*width,w*width*.56))
        o.tube(path,color,
               lambda p,t:segment_weights(min(1,(start+t*span)/54),weights),
               N=6,steps=1,profile=profile,tag='param')

    # Stagger the clumps around the full circumference, then place sparse
    # fine guard hairs on the contours and feather the end into a soft point.
    for row in range(23):
        for strand in range(8):
            f=6+row*2.0+rng.uniform(-.52,.52)
            a=strand*TAU/8 + .22*m.sin(1.7*row)+rng.uniform(-.15,.15)
            color=rng.choice(('ear','ear','ear','fur pearl','fur shade'))
            lock(f,a,rng.uniform(14,22),rng.uniform(1.5,4.5),rng.uniform(2.7,4.9),color)
    for side in (0,PI):
        for j in range(17):
            f=17+2.17*j+rng.uniform(-.8,.8)
            lock(f,side+rng.uniform(-.24,.24),rng.uniform(10,17),
                 rng.uniform(2,6.4),rng.uniform(.6,1.5),rng.choice(('ear','fur pearl')))
    for j in range(21):
        lock(52.1+rng.random()*1.58,j*TAU/21,rng.uniform(23,34),
             rng.uniform(1.0,4.8),rng.uniform(1.5,3.4),
             rng.choice(('ear','fur pearl','ear','fur shade')),True)
    return o

def figure():
    surfaces=[neck(),top(),pants(),feline_tail()]
    for s,side in SIDES:
        surfaces.extend([sleeve(s,side),arm_hand(s,side),shoes(s,side)])
    return surfaces
