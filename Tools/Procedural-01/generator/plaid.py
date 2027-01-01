"""Knee-length box pleats, striped 7/8 stockings and black penny loafers."""
from math import copysign, cos, exp, sin
from figure import LEGSHAPE
from layout import (LEG, SIDES, Surface, TAU, V, catmull, interp, interpolate_at,
                    mix, palette, segment_weights, smooth, torso_bind)

# The alternate tailoring matches the supplied Sunburst illustration.
# Keep the baseline garment for pre-existing recipes.
REFERENCE = False
_REF_HEM = 928.0
_REF_CUFF = 959.0
_REF_STRIPES = ((968,974),(981,987))

# Height, half-width, depth center, front and rear radius. The hem follows
# the standing knee landmark. A tailored waist fits under the blazer hem.
_KNEE = LEG['R'][1][1]
_DRAPE = [
    (624,94,1,62,66), (650,106,2,70,76), (673,116,3,75,83),
    (695,126,3,80,88), (717,135,3,85,94), (746,144,4,90,99),
    (786,152,4,97,107), (856,165,4,112,122),
    (936,182,4,132,140), (_KNEE,197,4,148,155),
]

# One complete fabric repeat. Columns describe the distance along the
# circumference and the depth of the folds at each crease.
_PLEAT=[(0,-1),(.055,-.9),(.11,.23),(.134,.34),(.16,.38),
        (.25,.45),(.33,.47),(.387,.48),(.55,.49),
        (.78,.43),(.82,.40),(.863,.38),(.89,.33),(.95,-.91)]
_BANDS=(0,.055,.11,.134,.16,.25,.33,.387,.55,.78,.82,.863,.89,.95)
_PANELS=16
_CUFF=829.0
_STRIPES=((837,841),(848,852))


def _cloth(vertical,h):
    # Weave both stripe directions into common mesh cells. This keeps checks
    # aligned across every fold and prevents a second surface from flickering.
    horizontal=((h-686)/56)%1
    def weave(t):
        if .11<=t<.16 or .82<=t<.863:
            return 3
        if .25<=t<.387:
            return 2
        if t<.055 or t>=.95:
            return 1
        return 0
    a,b=weave(vertical),weave(horizontal)
    if a==3 or b==3:
        return 'plaid plum' if min(a,b)>0 else 'purple'
    if a in (1,2) and b in (1,2):
        return 'navy'
    if a==2 or b==2:
        return 'plaid stripe'
    return 'plaid grey' if a or b else 'plaid ground'


# The underlying cloth repeats once every two pleats, independent of the
# fold positions. Broad purple bands are crossed by pale thread pairs.
def _ref_weave(value):
    u=value%1.0
    if .205<=u<.226 or .71<=u<.731:
        return 2
    return int(.33<=u<.605)


def _ref_grid():
    cuts={i+t for i in range(_PANELS) for t,_ in _PLEAT}
    cuts.update(2*(i+t) for i in range(_PANELS//2)
                for t in (.205,.226,.33,.605,.71,.731))
    cuts=sorted(cuts)
    depths=_PLEAT+[(1,-1)]
    result=[]
    for i,t in enumerate(cuts):
        right=cuts[i+1] if i+1<len(cuts) else _PANELS
        result.append((t,interpolate_at(depths,t%1)[0],(t+right)*.5))
    return result


def _ref_tartan(mid,h):
    across=_ref_weave(mid*.5)
    down=_ref_weave((h-738)/111)
    if 2 in (across,down):
        return 'plaid lilac'
    if mid%1.0<.065 or mid%1.0>.948:
        return 'plaid crease'
    if across and down:
        return 'plaid violet'
    return 'plaid purple' if across or down else 'plaid ground'


def _skirt():
    def bind(v):
        # An overlapping blend across the centre keeps the skirt continuous
        # as the underlying independently animated legs exchange places.
        w = smooth(684,824,v.y)
        amount=smooth(-92,92,v.x-505)
        legs=mix('thigh.R','thigh.L',amount)
        if v.y<=920:
            return mix(torso_bind(v),legs,w)
        # Keep the hem over the knee as the shin swings back.
        calves=mix('calf.R','calf.L',amount)
        return mix(legs,calves,.24*smooth(920,1015,v.y))
    label='Reference tartan pleats' if REFERENCE else 'Knee-length tartan pleats'
    o=Surface('09 • '+label,'plaid ground',bind)
    profile=catmull(_DRAPE,3)
    rows=sorted({624,650,673,_KNEE} |
                {686+56*(j+u) for j in range(-2,6) for u in (0,.055,.11,.16,.25,.387,.55,.82,.863,.95)
                 if 624<686+56*(j+u)<_KNEE})
    if REFERENCE:
        rows=sorted({624,650,673,_REF_HEM} |
                    {738+111*(j+u) for j in range(-2,2)
                     for u in (0,.11,.205,.226,.33,.44,.55,.605,.71,.731,.86)
                     if 624<738+111*(j+u)<_REF_HEM})
        grid=_ref_grid()
    else:
        grid=[(panel+t,crease,None) for panel in range(_PANELS) for t,crease in _PLEAT]
    previous=None
    for h in rows:
        width,d,front,back=interpolate_at(profile,h)
        hem=smooth(685,_KNEE,h)
        ring=[]
        if REFERENCE:
            width+=10*smooth(678,_REF_HEM,h)
        for t,crease,_ in grid:
            a=TAU*(t-(.91 if REFERENCE else .52))/_PANELS
            depth=front if cos(a)>0 else back
            if REFERENCE:
                fold=crease*(4+13*hem)*smooth(647,736,h)
                y=h+hem*(1.45*sin(3*a)+1.6*crease+9*cos(a)**2)
            else:
                fold=crease*(3+12*hem)*smooth(647,756,h)
                y=h+hem*(1.25*sin(3*a)+1.6*crease)
            x=505+(width+fold)*sin(a)
            z=d-(depth+fold)*cos(a)
            ring.append(o.vert((x,y,z)))
        if previous:
            mid=(prior_h+h)*.5
            if REFERENCE:
                o.connect(previous,ring,lambda j:_ref_tartan(grid[j][2],mid))
            else:
                o.connect(previous,ring,lambda j:_cloth(_BANDS[j%len(_BANDS)],mid))
        else:
            o.poly(ring,'navy')
        previous,prior_h=ring,h
    # Rolled fabric return and a dark fitted lining above the knee.
    inner=[]
    for v in previous:
        p=o.pts[v]
        inner.append(o.vert((505+(p.x-505)*.982,p.y-1.8,p.z*.982)))
    o.connect(previous,inner,'navy')
    ceiling=[]
    for v in inner:
        p=o.pts[v]
        taper=.78 if REFERENCE else .91
        ceiling.append(o.vert((505+(p.x-505)*taper,p.y-52,p.z*taper)))
    o.connect(inner,ceiling,'navy')
    o.poly(ceiling[::-1],'navy')
    return o


def _stocking(s,side):
    def bind(v):
        return segment_weights(v.y,[(966,'thigh.'+side),(1050,'calf.'+side),
                                     (1310,'calf.'+side),(1355,'foot.'+side)])
    o=Surface('10 • Striped stocking.'+side,'white',bind)
    # Soft anatomical knee and calf; remove the original trouser ankle cuff.
    profile=catmull(LEGSHAPE[:15]+[
        (1324,84,13,18.8,23,23.5),(1344,84,13,18,21,23),
        (1363,84,10,18.9,22,22.5),(1396,84,6,19,26,23)],4)
    heights=sorted({_CUFF,831,834,837,841,848,852,857,861,864} |
                   {h for h,*_ in profile if h>865})
    if REFERENCE:
        heights=sorted({832,851,875,891,910,923,936,943,953,957,_REF_CUFF,961,965,
                        968,974,981,987,989,992} | {h for h,*_ in profile if h>=995})
    previous=None
    for h in heights:
        w,d,r,f,b=interpolate_at(profile,h)
        x=504+s*w+(-s*1.5-5.5)*smooth(940,1300,h)+(4.5*s-.5)*exp(-((h-1008)/91)**2)
        band=1.1*smooth(865,855,h)
        if REFERENCE:
            band=1.1+1.95*smooth(957,961,h)*smooth(1004,990,h)
            x+=s*4.5*smooth(855,930,h)*smooth(1105,970,h)
        ring=[]
        for j in range(36):
            a=j*TAU/36
            knee=cos(a)*sin(h*.37+s*a*1.7)*.91*exp(-((h-1010)/38)**2)
            row=h
            if REFERENCE:
                row+=3.0*cos(a)*smooth(933,960,h)*smooth(1011,988,h)
            ring.append(o.vert((x+s*(r+band)*sin(a),row,d-((f if cos(a)>0 else b)+band)*cos(a)-knee)))
        if previous is None:
            o.poly(ring,'white')
        else:
            stripes=_REF_STRIPES if REFERENCE else _STRIPES
            stripe=any(low<=prior_h and h<=high for low,high in stripes)
            color='black' if stripe else 'stocking white' if REFERENCE else 'white'
            if REFERENCE and h<=_REF_CUFF:
                color='skin shade' if h<943 else 'skin'
            o.connect(previous,ring,color)
        previous,prior_h=ring,h
    o.poly(previous[::-1],'white')
    return o


def _loafer(s,side):
    x=LEG[side][2][0]
    def bind(p):
        return mix('foot.'+side,'toes.'+side,smooth(-45,-98,p.z))
    o=Surface('11 • Black penny loafer.'+side,'black',bind)
    def centre(d):
        return x+s*(1.4-.05*d)
    # Back to front, width and top of the upper.
    path=catmull([(46,6,1398),(43,15,1387),(34,23,1380),
                  (12,26,1380),(-14,25,1381),(-34,25,1386),
                  (-53,26,1393),(-79,29.5,1402),(-108,32,1411),
                  (-126,30,1415),(-138,24,1419),(-146,14,1423),
                  (-148,5,1426)],4)
    def volume(rows,material,exponent):
        previous=None
        for d,w,top,bottom in rows:
            ring=[]
            for j in range(28):
                a=j*TAU/28
                width=w*copysign(abs(sin(a))**exponent,sin(a))
                h=interp(top,bottom,.5-.5*copysign(abs(cos(a))**exponent,cos(a)))
                ring.append(o.vert((centre(d)+width,h,d)))
            if previous is None:
                o.poly(ring,material)
            else:
                o.connect(previous,ring,material)
            previous=ring
        o.poly(previous[::-1],material)
    volume([(d,w,hi,1446) for d,w,hi in path],'loafer charcoal' if REFERENCE else 'black',.66)
    volume([(d,w+1.7,1436,1463.7-16*smooth(-70,-6,d)-.008*max(-d-114,0)**2)
            for d,w,hi in path],'loafer sole',.32)
    volume([(d,w,1445,1463.7) for d,w in
            [(44,9),(40,17),(30,23),(8,25),(-17,23),(-24,19)]],'loafer sole',.35)
    # Raised welt and hand-stitched apron.
    for sign in (-1,1):
        o.tube([(centre(d)+sign*(w+1),1437,d,1.1) for d,w,_ in path],
               'loafer edge',N=6,steps=1,profile=(0,1,0))
    seam=[]
    for sign in (1,-1):
        part=[(centre(d)+sign*w*.82,hi+5,d,1.65) for d,w,hi in path if d<=-44]
        seam.extend(part if sign>0 else part[::-1])
    o.tube(seam,'loafer edge',N=7,steps=1)
    # Broad strap cut across the instep, with a small elongated coin slot.
    for d in (-56,-72):
        o.tube([(centre(d)+29*sin(a*1.4/10),1395+.35*(-d-56)+20*(1-cos(a*1.4/10)),d,9,2.4)
                for a in range(-10,11)],'loafer strap',N=12,steps=1,profile=(0,0,1))
    o.tube([(centre(-65)+u,1394+.011*u*u,-65,2,1.2)
            for u in (-9,-5,0,5,9)],'loafer sole',N=8,profile=(0,0,1))
    rim=[]
    for j in range(32):
        a=TAU*j/32;d=11-27*cos(a)
        rim.append((centre(d)+21*sin(a),1383-2*cos(a),d,2.2))
    o.tube(rim,'loafer edge',N=7,steps=1,loop=True,profile=(0,1,0))
    return o


def make():
    """Return the skirt, both stocking meshes and both loafers in rig space."""
    def cloth(factor, lift=0, accent=0):
        return ''.join(f'{max(0,min(255,round(int(palette["navy"][i:i+2],16)*factor + lift + int(palette["purple"][i:i+2],16)*accent))):02x}' for i in (0,2,4))
    palette.update({'plaid ground':palette['navy'],'plaid grey':cloth(.73,1,.03),
                    'plaid stripe':cloth(.49,2,.03),'plaid plum':cloth(.22,0,.51),
                    'loafer sole':'111116','loafer edge':'494752',
                    'loafer strap':'302F37'})
    if REFERENCE:
        palette.update({'stocking white':'f2edf5','plaid ground':'41384B', 'plaid lilac':'99879E',
                        'plaid purple':'623570', 'plaid violet':'7A418C',
                        'plaid crease':'2B2032','loafer strap':'3A3340',
                        'loafer edge':'574E5A','loafer charcoal':'28232D'})
    return [_skirt(), *[_stocking(s,side) for s,side in SIDES],
            *[_loafer(s,side) for s,side in SIDES]]
