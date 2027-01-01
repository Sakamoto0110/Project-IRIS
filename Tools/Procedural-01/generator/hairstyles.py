"""Seeded, skinned hairstyles. All paths use the same A09 space as the face."""
from math import cos, pi, sin, tau
from random import Random

from geometry import Surface, catmull, interpolate_at
from hair import bob, lock

# Height, half width, depth center, front radius, back radius, facial opening.
# The temple opening keeps the eye/eyebrow morphs clear.
_CAP = (
    (82, 4, 4, 6, 6, 0), (87, 32, 4, 34, 34, 0),
    (98, 57, 3, 58, 57, 0), (115, 74, 4, 77, 74, 0),
    (131, 84, 4, 86, 85, 0.12), (150, 90, 3, 92, 93, 0.64),
    (170, 91, 3, 95, 98, 0.96), (195, 90, 3, 96, 98, 1.08),
    (220, 86, 3, 90, 96, 1.19), (238, 80, 3, 78, 87, 1.26),
    (252, 73, 3, 66, 77, 1.41), (263, 62, 3, 49, 60, 1.76),
    (276, 44, 5, 35, 43, 2.00), (282, 31, 6, 28, 31, 2.30),
)


def _scalp(o, rng, cut):
    rows = []
    for h, w, d, f, b, opening in catmull(_CAP, 3):
        ring = []
        opening = max(.004, opening)
        for j in range(49):
            a = opening + (tau - 2 * opening) * j / 48
            r = sin(11 * a + h / 34) + cos(17 * a - h / 37) * 0.44
            ring.append(o.vert((
                508 + (w + r) * sin(a), h, d - ((f if cos(a) > 0 else b) + r) * cos(a)
            )))
        if rows:
            o.connect(rows[-1], ring, 'hair shadow' if h > 245 else 'hair side', False)
        else:
            o.poly(ring, 'hair')
        rows.append(ring)
    # Roll all exposed edges under the contour to avoid paper-thin tips.
    for edge in ([r[0] for r in rows], [r[-1] for r in rows], rows[-1]):
        inner = [o.vert((508 + (o.pts[i].x - 508) * .76,
                         o.pts[i].y + (5 if o.pts[i].y < 116 else -6), o.pts[i].z * .72)) for i in edge]
        o.connect(edge, inner, 'hair inner', False)

    # Vary the depth of the underlying volume, then overlay directional locks.
    for i in range(15):
        a0 = 1.16 + (tau - 2.32) * i / 14 + rng.uniform(-.035, .035)
        part = []
        for j, (h, w, d, f, b, opening) in enumerate(_CAP[1:]):
            u = j / (len(_CAP) - 2)
            a = a0 + (pi - a0) * .51 * (u ** 4) + .095 * sin(i + u * 5.4)
            r = 1 + (.035 if cut == 'pixie' else -.018) * sin(pi * u)
            x = 508 + w * sin(a) * r
            z = d - (f if cos(a) > 0 else b) * cos(a) * r
            radius = (4 + 13.5 * sin(pi * u)) * rng.uniform(.98, 1.02)
            if u == 1:
                radius = .25
                h += rng.uniform(-5, 5)
            part.append((x,h,z,radius,radius*.32))
        o.tube(part, 'hair' if i % 4 else 'hair side', N=10, steps=2,
               profile=(cos(a0), 0, sin(a0)))


def _back(o, rng, cut):
    """Guide the locks towards the nape, high tie or lateral plaits."""
    profile = catmull(_CAP, 3)
    for side in (-1,1):
        for i in range(8):
            t = i/7
            start = rng.uniform(-3,3)
            end = rng.uniform(-4,4)
            nodes = []
            for j in range(8):
                u = j/7
                arc = sin(pi * u)
                if cut == 'pixie':
                    # Overlapping diagonal feathers in two staggered rows.
                    h = 110 + start + (96 if i % 2 else 111)*u + 40*(i%2)
                    a = .1 + 1.48*t + (.24 if i%2 else -.12)*arc
                    lift = 2 + 7.5*arc + 11*u
                    width = 3 + 16*arc
                elif cut == 'ponytail':
                    # Sweep the side and underside towards the raised band.
                    h = (137 + 136*t + start)*(1-u) + (103 + 10*t)*u + 8*arc
                    a = (1.85 - 1.71*t)*(1-u) + side*.28*u + .12*arc
                    lift = 1.5 + 2.6*arc
                    width = 3 + 11*arc
                else:
                    # Rows flare out to the bases of the two plaits.
                    h = (91 + 171*t + start)*(1-u) + (174 + 57*t)*u - 9*arc
                    a = .012 + (1.26 + .23*(1-t))*u
                    lift = 5.2 + 1.1*arc - 2.6*u
                    width = 8*(1-u) + 10*arc
                h += end*u
                w, d, f, b, _ = interpolate_at(profile,h)
                x = 508 + side * (w + lift) * sin(a)
                z = d + ((b if cos(a)>0 else f) + lift) * cos(a)
                nodes.append((x, h, z, width if j<7 else .15, 1+3.3*arc if j<7 else .12))
            lock(o, nodes, 'hair side' if i%3==2 else 'hair', 'radial', i%3==1, i%2==0)


def _strand(o, path, tone='hair', *, side=1, plane='front', shine=True):
    """Place locks relative to the face center line, with optional handedness."""
    lock(o, [(508 + side*x, h, d, w, t) for x,h,d,w,t in path],
         tone, plane, shine, True)


def _pixie(o, rng):
    # Short, feathered sides with upturned tips behind the temples.
    for s in (-1, 1):
        for i in range(5):
            d = -47 + 17 * i
            x = 88 + (9 if i in (1, 2, 3) else 2)
            h = 194 + i * 16 + rng.uniform(-4, 4)
            _strand(o, [(43,110,d+3,6,4), (78,145,d,17,8),
                        (x, h-32, d-4,15,7), (x+5,h-8,d-3,9,4),
                        (x+19-i,h,d+5,.2,.16)],
                    ['hair', 'hair side', 'hair', 'hair', 'hair side'][i],
                    side=s, plane='side', shine=i==0)
        _strand(o, [(49,121,-58,6,4),(71,157,-63,15,7),
                    (79,193,-53,12,6),(75,214,-52,8,4),
                    (64,238,-56,.18,.1)], side=s)
        _strand(o, [(55,135,-50,4,2),(81,172,-44,10,6),
                    (89,207,-37,10,4),(88,220,-37,5,4),
                    (92,234,-28,.3,.2)],'hair side',side=s, plane='side',shine=False)

    # A raked asymmetric part. Small points break up the broad diagonal.
    mirror = rng.choice((-1, 1))
    for i in range(6):
        root = 28 + i * 4
        end = -70 + i * 15
        h = 181 + rng.uniform(-5,5) + (8 if i == 3 else 0)
        _strand(o, [(root, 106,-53,7,4), (root-20,113,-74,17,8),
                    (end+20,138,-88+abs(end+10)*.15,19,9),
                    (end,162,-99+abs(end)*.27,13,6),
                    (end-12,h-5,-99+abs(end)*.32,5,3),
                    (end-19,h,-96+abs(end)*.39,.18,.12)],
                'hair' if i%3 else 'hair side', side=mirror)
    for i in range(3):
        _strand(o, [(28,106,-50,8,6), (45+i*6,123,-71+i*5,15,8),
                    (56+i*6,145,-77+i*5,14,7), (49+i*11,168,-84+i*4,9,4),
                    (40+i*18,184+i*4,-87+i*5,.16,.1)],
                'hair' if i!=1 else 'hair light', side=mirror, shine=i!=1)
    for i in range(3):
        _strand(o, [(34,123,-57,3,2),(9-i*8,95,-49+i*15,13,5),
                    (-30-i*5,83-i*2,-37+i*12,11,5),
                    (-52+i*14,74-i*5,-28+i*11,.09,.09)],
                side=mirror, shine=False)


def _temples(o, rng, length):
    for s in (-1,1):
        end = length + rng.uniform(-9, 9)
        _strand(o, [(38,113,-63,6,4),(68,149,-65,17,7),
                    (79,185,-59,14,6),(78,211,-56,10,4),
                    (66,end-15,-58,5,2),(61,end,-66,.2,.1)],side=s)
        _strand(o, [(53,126,-55,5,3),(79,165,-50,13,7),
                    (87,203,-43,11,5),(83,end-21,-46,5,3),
                    (77,end-5,-43,.16,.16)],'hair side',side=s,plane='side',shine=False)
        _strand(o, [(75,149,-40,1,1),(91,179,-30,1.5,1),
                    (96,203,-41,1,1),(90,218,-53,.09,.07)],
                side=s, plane='side',shine=False)


def _ponytail(o, rng):
    if REFERENCE_FRINGE:
        REFERENCE_FRINGE(o,rng)
        REFERENCE_TAIL(o,rng)
        return
    # Swept curtain bangs leave a high central opening above the brows.
    _temples(o, rng, 270)
    for s in (-1,1):
        for i in (2,1,0):
            _strand(o, [(8,101,-48,6,5),(20+i*5,107,-71,15,6),
                        (39+i*10,131,-88+i*7,16,7),
                        (50+i*11,163,-89+i*8,13,5),
                        (62+i*8,184,-84+i*9,6,3),
                        (65+i*9,204+i*6,-77+i*9,.17,.17)],
                    'hair side' if i==1 else 'hair',side=s)
        _strand(o, [(2,101,-48,4,3),(9,115,-79,9,6),(19,144,-96,7,4),
                    (37,168,-96,4,2),(46,181,-91,.2,.1)],side=s)
    _strand(o, [(-10,107,-57,5,4),(-5,131,-90,8,4),
                (-12,160,-99,6,3),(-10,173,-98,3,2),(-3,183,-95,.15,.1)], shine=False)

    # Gathered roots and raised band sit behind the ears.
    if REFERENCE_TAIL:
        REFERENCE_TAIL(o,rng)
        return
    o.ball((523,112,66),(34,31,28),'hair shadow',N=24)
    o.ball((534,95,81),(35,21,24),'teal dark',N=24)
    for k in range(11):
        a=tau*k/11
        x=sin(a)
        d=cos(a)
        fall=rng.uniform(-12,12)
        path=[(22+12*x,97,80+12*d,8,7),
              (48+23*x,67+6*d,114+23*d,16,11),
              (88+29*x,78+5*d,154+26*d,19,12),
              (105+29*x,133,179+29*d,17,11),
              (102+25*x,198,185+26*d,14,10),
              (117+23*x,240+fall*.4,175+18*d,12,8),
              (142+15*x,267+fall,157+10*d,7,5),
              (157+16*x,259+fall,143+9*d,.18,.1)]
        _strand(o, path, ['hair','hair side','hair','hair','hair light'][k%5],
                plane='radial',shine=k%3==0)
    for k in (-1,1):
        o.tube([(552,84,79,.7), (615+27*k,74,133,1.5), (619+37*k,150,142,1.7),
                (610+33*k,220,135,1.2), (649+16*k,268,136,.08)],
               'hair side', N=6,steps=6)


def _braids(o, rng):
    _temples(o, rng, 233)
    # Layered, blunt fringe with a shallow arch over the eyes.
    for i in range(-4,5):
        x=i*14.2
        end=175 + abs(i)*2.4 + rng.uniform(-2,2)
        _strand(o, [(x*.52,99,-46,7,5), (x*.84-4,119,-76+abs(x)*.21,14,7),
                    (x-4,148,-95+abs(x)*.24,14,6),
                    (x,end-7,-99+abs(x)*.26,11,5),
                    (x-1,end,-97+abs(x)*.26,8.7,2.5),
                    (x-5,end+2,-95+abs(x)*.26,.2,.15)],
                'hair' if i%4 else 'hair side',shine=i%3!=0)

    for s in (-1,1):
        # Three sinusoids separated by a third of a turn travel alternately
        # above and below one another at the crossings of a real plait.
        span = rng.uniform(95,104)
        for k in range(3):
            path=[]
            for j in range(53):
                u=j/52
                phi=tau*(k/3 + 2.25*u)
                volume=1.0-.36*u
                spread=10.8*volume*sin(phi)
                x=508+s*(74+31*sin(u*pi*.57)+spread)
                h=184+u*span
                d=37-28*u+7.5*volume*sin(2*phi)
                path.append((x,h,d,10.5*volume,9.8*volume))
            o.tube(path, ['hair', 'hair side','hair light'][k], N=10,steps=1)
        h=184+span
        x=508+s*104
        o.loft([(h-5,x,10,12,11),(h-1,x,10,14,13),(h+4,x,10,13,12),
                (h+7,x,10,11,10)],'teal dark',N=16,steps=2)
        o.ball((x,h+1,-2),(5.3,5.3,2.8),'gold',N=12,L=8)
        for k in range(-2,3):
            _strand(o, [(104+k*2,h+5,9+k,4,4),(104+k*4,h+13,7+k*3,6.5,4),
                        (107+k*5,h+23,7+k*3,5,3),
                        (111+k*6,h+29+rng.uniform(-3,4),6+k*4,.2,.2)],
                    'hair' if k%2 else 'hair side',side=s,plane='side',shine=False)


REFERENCE_TAIL = None
REFERENCE_FRINGE = None
_STYLES = {'pixie': _pixie, 'ponytail': _ponytail, 'braids': _braids}


def make(style, seed):
    """Return two head-bound surfaces with deterministic detailing."""
    if style=='bob':
        return bob()
    if style not in _STYLES:
        raise ValueError(f'Unknown hair style {style!r}')
    rng=Random(seed)
    cap=Surface('04 • Hair foundation','hair')
    locks=Surface('05 • '+style.title()+' layers','hair')
    _scalp(cap,rng,style)
    _back(cap,Random(str(seed)+"_layers"),style)
    _STYLES[style](locks,rng)
    return [cap,locks]
