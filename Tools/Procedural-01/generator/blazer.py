"""A tailored blazer, white collared shirt and ribbon on the shared biped rig."""
from math import sin, cos, pi, sqrt, exp, ceil
from geometry import V, Surface, palette, catmull, interpolate_at, interp, smooth, segment_weights, mix
from layout import ARM, SIDES, torso_bind
from figure import neck
from hands import arm_hand

REFERENCE = False

# Axial contours in the canonical authoring frame. The final three contours
# enclose the top pleats of the companion skirt through the hip.
_CUT = [
    (302, 508, 1, 30, 31, 31), (311, 508, 1, 33, 35, 34),
    (319, 508, 1, 43, 43, 42), (326, 507, 1, 64, 52, 49),
    (332, 507, 1, 90, 55, 53), (344, 507, 2, 114, 59, 57),
    (360, 507, 2, 119, 61, 59), (379, 507, 2, 117, 65, 62),
    (401, 507, 0, 111, 73, 64), (426, 507, -2, 104, 82, 66),
    (448, 507, -4, 101, 88, 66), (468, 507, -4, 97, 86, 66),
    (497, 507, -3, 91, 78, 65), (528, 506, -2, 84, 69, 62),
    (551, 506, -1, 82, 66, 61), (576, 506, 0, 87, 68, 66),
    (599, 506, 0, 97, 74, 76), (624, 506, 0, 111, 80, 86),
    (650, 506, 0, 120, 84, 91), (673, 506, 0, 129, 87, 96)]
_PROFILE = catmull(_CUT, 4)


def _tones():
    def tone(color, gain, lift=0):
        return ''.join(f'{max(0,min(255,round(int(color[i:i+2],16)*gain+lift))):02x}'
                       for i in (0, 2, 4))
    cloth, ribbon = palette['teal'], palette['gold']
    palette.update({
        'jacket edge':tone(cloth,.62), 'jacket seam':tone(cloth,.81),
        'jacket light':tone(cloth,.9,36), 'jacket piping':tone(cloth,.84,11),
        'jacket fold':tone(cloth,.69), 'button':tone(cloth,.36),
        'button rim':tone(cloth,.49), 'button light':tone(cloth,.86,15),
        'shirt':'ffffff', 'shirt fold':'d1d4df', 'shirt seam':'adb1c0',
        'tie light':tone(ribbon,.84,36), 'tie fold':tone(ribbon,.71),
        'tie edge':tone(ribbon,.52), 'tie stitch':tone(ribbon,.69,69)})


def _bind(v):
    side = 'R' if v.x<506 else 'L'
    shoulder = smooth(312,358,v.y)*smooth(440,370,v.y)*smooth(37,102,abs(v.x-506))
    return mix(torso_bind(v),'clavicle.'+side,shoulder)


def _shape(p, angle=0):
    x,h,z = p
    # A little ease at the front of the tailored waist, a rounded opening at the hem.
    if z<0:
        z -= 1.5*exp(-((abs(x-507)-42)/28)**2-((h-446)/38)**2)
        if REFERENCE:
            # The reference panels part just below the second button.
            h -= smooth(624,673,h)*39*exp(-((x-506)/14)**2)
            h -= smooth(640,673,h)*13*smooth(49,130,abs(x-506))
        else:
            h -= smooth(636,673,h)*12*exp(-((x-501)/18)**2)
    return V((x,h,z))


def _on(x,h,offset=0,back=False):
    cx,d,w,f,r = interpolate_at(_PROFILE,h)
    cs = sqrt(max(.005,1-(x/w)**2))
    return _shape((cx+x,h,d+(r*cs+offset if back else -f*cs-offset)))


def _path(o, material, points, radius=.8, back=False):
    o.tube([(*_on(x,h,z,back),radius) for x,h,z in catmull(points,9)],
           material,N=6,steps=1)


def _insert(o, material, fn, cols, rows, thickness=.5):
    # A thin backing keeps the volume closed for both rendering and skinning.
    last = None
    for i in range(rows+1):
        p = [fn(j/cols,i/rows) for j in range(cols+1)]
        outer = [o.vert(q) for q in p]
        inner = [o.vert(q+V((0,0,thickness))) for q in p]
        if last:
            front,back = last
            o.connect(front,outer,material,loop=False)
            o.connect(inner,back,material,loop=False)
            for k in (0,-1):
                o.poly([front[k],back[k],inner[k],outer[k]],material)
        else:
            o.connect(outer,inner,material,loop=False)
        last = outer,inner
    o.connect(inner,outer,material,loop=False)


def _panel(o, color, rows, offset=2, side=1, bulge=0):
    # Each row gives y, inner edge and outer edge across the front of the jacket.
    heights = [rows[0][0]]
    for start,end in zip(rows,rows[1:]):
        count=max(1,ceil((end[0]-start[0])/5))
        heights.extend(interp(start[0],end[0],i/count) for i in range(1,count+1))
    def point(u,v):
        h=heights[round(v*(len(heights)-1))]
        left,right=interpolate_at(rows,h)
        # Shorten the offset near the upper collar to keep the roots sewn in.
        z=(offset+bulge*sin(pi*u))*(.18+.82*smooth(305,330,h))
        return _on(side*interp(left,right,u),h,z)
    width=max(2,ceil(max(abs(b-a) for _,a,b in rows)/6))
    _insert(o,color,point,width,len(heights)-1)


def _emblem(o):
    # Embroidered shield with a raised four-point lozenge over a split chevron.
    def patch(material,rows,lift):
        _panel(o,material,[(h+10,l+5,r+5) for h,l,r in rows],lift)
    patch('button',[(411,42,73),(427,42,73),(436,47,68),(442,57,58)],2.3)
    patch('shirt',[(413,44,71),(427,44,71),(435,49,66),(440,57,58)],3.1)
    patch('tie fold',[(415,46,69),(426,46,69),(433,51,64),(437,57,58)],4)
    for s in (-1,1):
        def point(u,v):
            return _on(62.5+s*(.1+9*u),439+3*u+1.5*v,5)
        _insert(o,'tie stitch',point,4,1)
    patch('shirt',[(417,57,58),(422,55,60),(424,49,66),
                   (426,55,60),(431,57,58)],5.3)


def _bow(o):
    for s in (1,-1):
        # Bias-cut tails hang beneath the two loops. The lower hems are notched.
        def ribbon(u,v):
            x = 8+v*15+6*sin(pi*v)+(u-.5)*(16+v*7)
            h = 350+v*(70+3*s)-smooth(.76,1,v)*(1-abs(2*u-1))*9
            z = 10+sin(pi*v)*4+sin(u*pi)*2.5+u*3*sin(v*7)
            return _on(s*x,h,z)
        _insert(o,'gold',ribbon,8,16,.9)
        for u in (.055,.94):
            o.tube([(*ribbon(u,t/16),.62) for t in range(17)],'tie fold',N=5,steps=1)
        def loop(u,v):
            x = 5+u*35+sin(v*pi)*2.7*u
            h = 350+(v-.5)*(13+u*21)-u*4+s*1.6*u
            z = 15+sin(pi*u)*6+sin(pi*v)*3+cos(2*pi*v)*3*(1-u)
            return _on(s*x,h,z)
        _insert(o,'gold',loop,13,8,4)
        for edge in (0,1):
            o.tube([(*loop(u/12,edge),.8) for u in range(13)],
                   'tie light' if edge==0 else 'tie fold',N=6,steps=1)
        for h in (.32,.73):
            o.tube([(*loop(u/13,h+.06*u/13),1.4*(1-u/15)) for u in range(12)],
                   'tie fold' if h>.5 else 'tie light',N=6,steps=1)
        o.tube([(*loop(.99,v/12),.9) for v in range(13)],'tie fold',N=7,steps=1)
    p = _on(0,350,21)
    o.loft([(p.y-9,p.x,p.z,7,3),(p.y-8,p.x,p.z,10,5),
            (p.y,p.x,p.z,8,7),(p.y+8,p.x,p.z,9,6),(p.y+9,p.x,p.z,7,3)],
           'gold',N=16,steps=2)
    o.tube([(*_on(x,h,off),r) for x,h,off,r in
            [(-6,345,26,.2),(-4,343,26,1.2),(3,343,26,.4)]],'tie light',N=5)


def _reference_tie(o):
    """Broad folded silk loops, small knot and two diagonally cut tails."""
    for side in (-1,1):
        def tail(u,v):
            x=6+15*v+2*sin(pi*v)+(u-.5)*(10+10*v)
            h=346+v*(97-11*u-1.6*side)
            return _on(side*x,h,13+1.7*sin(pi*u)+2.2*sin(pi*v)-u*cos(v*7))
        _insert(o,'silk',tail,9,19,1.6)
        for u in (0.,1.):
            o.tube([(*tail(u,v/19),.64) for v in range(20)],'silk deep',N=5,steps=1)
        o.tube([(*tail(u/9,1),.65) for u in range(10)],'silk deep',N=5,steps=1)

        def loop(u,v):
            x=5+u*(42-12*v)+v*1.5
            h=346+u*(17+2*side)+u*u*4+(v-.5)*(11+14*u+6*sin(pi*u))
            z=19+4.2*sin(u*pi)+2.2*sin(v*pi)+1.8*cos(v*2*pi)*(1-u)
            return _on(side*x,h,z)
        _insert(o,'silk',loop,12,8,4)
        for v in (0.,1.):
            o.tube([(*loop(u/12,v),.76) for u in range(13)],'silk deep',N=5,steps=1)
        o.tube([(*loop(1,v/8),.83) for v in range(9)],'silk deep',N=5,steps=1)
        for v0,delta,color,w in ((.44,.16,'silk deep',1.5),(.2,-.07,'silk shine',1.05)):
            stripe=[]
            for i in range(10):
                q=loop(i/12,v0+delta*i/9)
                q.z-=.2
                stripe.append((*q,w*(1-i/10)))
            o.tube(stripe,color,N=6,steps=1)
    knot=_on(0,346,22)
    o.loft([(knot.y-8,knot.x,knot.z,4.6,2),(knot.y-7,knot.x,knot.z,6.9,5),
            (knot.y+5,knot.x,knot.z,5.5,6),(knot.y+8,knot.x,knot.z,4,3)],
           'silk',N=18,steps=3)
    o.tube([(knot.x-5,knot.y-4,knot.z-4,.15),(knot.x-1,knot.y-6,knot.z-5,.9),
            (knot.x+4,knot.y-5,knot.z-4,.3)],'silk shine',N=6)


def _reference_front(o):
    """Use the Sunburst construction. Leave the shield to the projected texture."""
    palette.update({'pearl trim':'bfb5c6','lapel cloth':'493b52','dark welt':'241c2c',
                    'metal rim':'95622f','metal face':'d6a34f','metal shine':'ffe6a0',
                    'silk':'682c72','silk deep':'35153e','silk shine':'ad6cae'})
    _panel(o,'shirt',[(308,-22,22),(328,-41,41),(381,-32,32),(481,-1,1)],1.3)
    _panel(o,'skin',[(302,-26,26),(310,-23,23),(324,-5,5),(329,-1,1)],3.1)
    # Bridge the neck and the shirt in one continuous arc. A sparse panel
    # would cut through the curved collar at both sides of the shadow.
    def under_chin(u,v):
        a=2*u-1
        h=302+v*(9.8-9.4*a*a)
        return _on(a*25.8,h,1.34+1.2*smooth(305,313,h))
    _insert(o,'skin shade',under_chin,32,5,.25)
    _panel(o,'shirt seam',[(332,-1,1),(473,-.6,.6)],2.3)
    p=_on(1,395,2.5)
    o.ball(p,(2.8,4.3,1),'shirt seam',N=10,L=6)
    o.ball(p+V((0,0,-.7)),(2.2,3.6,.8),'shirt',N=10,L=6)
    for side in (-1,1):
        _panel(o,'jacket fold',[(313,23,32),(358,37,77),(370,35,59),
                                  (383,33,80),(430,17,51),(496,0,3)],2.6,side)
        _panel(o,'lapel cloth',[(314,22,33),(357,37,75),(373,31,49)],4.4,side,1.55)
        lapel=[(348,37,39),(381,31,77),(422,19,54),(487,-1,4)]
        if side<0:
            lapel[-1]=(501,-10,-5)
        _panel(o,'lapel cloth',lapel,5.5,side,1.7)
        # The two rolls meet in a notch. Separate lines keep that corner crisp.
        _path(o,'pearl trim',[(side*x,h,z) for x,h,z in
                               [(29,313,3),(50,335,4.75),(65,346,4.75),(75,357,4.7)]],1.52)
        _path(o,'pearl trim',[(side*x,h,4.9) for x,h in [(75,357),(57,368)]],1.55)
        _path(o,'pearl trim',[(side*x,h,6) for x,h in [(38,349),(58,366),(77,381)]],1.55)
        _path(o,'pearl trim',[(77*side,381,6),(54*side,422,6),
                             (22*side,462 if side<0 else 463,6),
                             (8 if side<0 else 3,500 if side<0 else 484,6)],1.65)
        _panel(o,'shirt fold',[(303,24,28),(312,19,35),(328,0,38),(357,34,39),(365,38,39)],7,side)
        _panel(o,'shirt',[(303,25,27),(312,20,33),(329,2,36),(354,33,38),(362,36,37)],8.4,side,1.35)
        _path(o,'jacket edge',[(side*x,h,1) for x,h in
                                [(74,454),(61,490),(53,539),(59,582),(86,664)]],.75)
        _path(o,'jacket seam',[(side*x,h,1) for x,h in
                                [(71,376),(66,432),(47,541),(55,603),(84,661)]],.76,True)
        def flap(u,v):
            return _on(side*(40+52*u+7*v),579+23*v,3+sin(pi*v))
        _insert(o,'lapel cloth',flap,16,5,1.6)
        for v,color,width in ((0,'dark welt',.86),(1,'pearl trim',1.65)):
            o.tube([(*flap(k/16,v),width) for k in range(17)],color,N=6,steps=1)
        o.tube([(*flap(0,j/5),1.65) for j in range(6)],'pearl trim',N=6,steps=1)
    _path(o,'pearl trim',[(8,500,4),(9,516,2),(8,548,2),(6,586,2),(2,620,2),(0,673,2)],1.66)
    for h in (508,564):
        p=_on(-3,h,2.7)
        for distance,radius,color in [(0,7.2,'dark welt'),(.85,6.7,'metal rim'),
                                      (1.5,6.0,'metal face'),(2.4,4.3,'metal shine'),
                                      (2.8,3.6,'metal face')]:
            o.ball(p+V((0,0,-distance)),(radius,radius,2.3),color,N=16,L=8)
        o.ball(p+V((-2.7,-3.5,-3.6)),(2,1,.7),'metal shine',N=9,L=5)
    _reference_tie(o)


def _coat():
    o = Surface('07 • Blazer, collared shirt and ribbon','teal',_bind)
    rings=o.loft(_CUT,mat=lambda h,a:'shirt' if h<324 else 'teal',N=72,
                 steps=4,deform=_shape,cap=False)
    for rim,scale,rise,color in [(rings[0],.86,2,'shirt fold'),(rings[-1],.975,-1,'jacket edge')]:
        lining=[o.vert((507+(o.pts[i].x-507)*scale,o.pts[i].y+rise,o.pts[i].z*scale)) for i in rim]
        o.connect(rim,lining,color)
    if REFERENCE:
        _reference_front(o)
        o.tube([(*o.pts[i],1.65) for i in rings[-1]],'pearl trim',N=7,steps=1,loop=True,profile=(0,1,0))
        return o
    o.tube([(*o.pts[i],.93) for i in rings[-1]],'jacket seam',N=6,steps=1,loop=True,profile=(0,1,0))
    _panel(o,'shirt',[(319,-30,30),(332,-46,46),(388,-35,35),(493,-1,1)],1.2)
    _panel(o,'shirt fold',[(362,-1,1),(490,-1,1)],1.9)
    for s in (1,-1):
        # The notch and the underside are separate layers, including at the roll line.
        _panel(o,'jacket fold',[(319,28,33),(349,41,79),(359,37,60),(370,31,74),
                                  (478,2,14),(508,-1,1)],2.6,s)
        _panel(o,'jacket light',[(320,27,32),(347,39,77),(361,36,46)],4.5,s,1.5)
        _panel(o,'jacket light',[(358,35,42),(369,32,72),(469,4,16),(500,-.5,1)],4.4,s,2)
        _path(o,'jacket edge',[(s*x,h,5) for x,h in
                                [(34,333),(40,346),(36,360),(26,396),(10,451),(1,495)]],.90)
        _panel(o,'shirt fold',[(305,10,22),(326,2,41),(368,32,34)],7,s,1.1)
        _panel(o,'shirt',[(305,10,20),(325,2,39),(364,31,33)],8,s,1.4)
        # Shaping darts, waist welt pockets and a restrained seam at the back.
        _path(o,'jacket seam',[(s*x,h,1) for x,h in
                                [(65,459),(51,501),(45,554),(52,595)]],.76)
        _path(o,'jacket seam',[(s*x,h,1) for x,h in
                                [(71,376),(66,432),(47,541),(55,603),(84,669)]],.76,True)
        def pocket(u,v):
            return _on(s*(28+54*u),608-15*u+v*11,3+.75*sin(pi*v))
        _insert(o,'jacket light',pocket,14,3,1.8)
        o.tube([(*pocket(k/14,1),1) for k in range(15)],'jacket edge',N=6,steps=1)
    _path(o,'jacket edge',[(x,h,1.2) for x,h in
                            [(0,492),(-7,504),(-8,528),(-8,572),(-8,610),(-8,640),(-11,665)]],1.1)
    for h in (518,572):
        p = _on(2,h,2)
        o.ball(p,(6.6,6.6,2.25),'button rim',N=18,L=8)
        o.ball(p+V((0,0,-1.3)),(5.3,5.3,1.7),'button',N=16,L=8)
        o.ball(p+V((-1.7,-2.7,-2.6)),(1.4,.72,.5),'button light',N=8,L=4)
    _emblem(o)
    _bow(o)
    return o


def _suit_sleeve(s,side):
    shoulder,elbow,wrist = ARM[side]
    a,b,c = shoulder[0],elbow[0],wrist[0]
    def bind(v):
        amount=smooth(330,427,v.y+max(0,s*(v.x-a))*.48)
        upper=mix('clavicle.'+side,'upper.'+side,amount)
        return segment_weights(v.y,[(527,upper),(596,'fore.'+side),(730,'fore.'+side),(770,'hand.'+side)])
    o=Surface('08 • Suit sleeve.'+side,'teal',bind)
    profile = [
        (338,a-s*13,3,9,13),(342,a-s*7,3,20,24),(351,a-s*2,3,28,34),
        (378,a,4,32,41),(409,a,6,32,38),(450,a+s,10,30,34),
        (490,a,14,29,32),(522,interp(a,b,.45),17,27,30),
        (543,interp(a,b,.77),20,26,27),(557,b,21,27,28),
        (568,b,22,25,28),(585,b+s*3,22,28,29),(612,b+s*8,17,29,31),
        (637,b+s*14,10,28,31),(676,b+s*22,3,26,28),(716,b+s*29,-5,24,26),
        (730,c,-9,24,25),(735,c,-9,24,25),(736,c,-9,21,21),(744,c,-10,21,21)]
    rings=o.loft(profile,mat=lambda h,a:'teal' if h<736 else 'shirt',N=36,steps=3,cap=False)
    o.poly(rings[0])
    lining=[o.vert((c+(o.pts[i].x-c)*.58,742,-10+(o.pts[i].z+10)*.58)) for i in rings[-1]]
    o.connect(lining,rings[-1],'shirt fold')
    o.tube([(*o.pts[i],.9) for i in rings[-7]],'jacket edge',N=6,steps=1,loop=True,profile=(0,1,0))
    if REFERENCE:
        return o
    for n in (42,44,46):
        p = o.pts[rings[n][5*s]]
        o.ball(p,(3.0,3.4,2.7),'button',N=9,L=6)
    return o


def make():
    _tones()
    pieces = [neck(collar_shadow=REFERENCE),_coat()]
    for s,side in SIDES:
        pieces.extend([_suit_sleeve(s,side),arm_hand(s,side)])
    return pieces
