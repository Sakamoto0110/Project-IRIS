"""Barefoot pilot last. A09 y points down, depth increases toward the heel."""
import math

from geometry import FLOOR, TAU, Surface, catmull, interp, mix, smooth
from layout import LEG


def make(s, side, sex):
    """Build an ankle-to-ball shell and five articulated toe pads with nails."""
    ankle, ball, tips = LEG[side][2:5]
    scale = 1.08 if sex == 'male' else 1.0
    foot, toes = 'foot.' + side, 'toes.' + side

    def bind(p):
        if p.y < ankle[1] + 15:
            return mix('calf.' + side, foot, smooth(ankle[1]-30, ankle[1]+15, p.y))
        return mix(foot, toes, smooth(ball[2]+11, ball[2]-21, p.z))

    mesh = Surface('11 • Bare foot.' + side, 'skin', bind)

    def axis(z):
        # Follow the metatarsal and toe bones in plan view.
        if z >= ball[2]:
            return interp(ankle[0], ball[0], smooth(ankle[2], ball[2], z))
        return interp(ball[0], tips[0], smooth(ball[2], tips[2], z))

    def depth(d):
        if d >= -85:
            return interp(ankle[2], ball[2], (9-d)/94)
        return interp(ball[2], tips[2], (-85-d)/48)

    def point(x, y, d):
        z = depth(d)
        # The floor stays fixed if joint positions are recalibrated.
        rise = (ankle[1]-1380) * smooth(1430,1370,y)
        rise += (ball[1]-1440) * smooth(1395,1440,y) * smooth(1465,1440,y)
        return (axis(z)+s*x*scale, min(FLOOR, y+rise), z)

    # Each ring runs from instep to sole. The orientation rotates around
    # the calcaneus and is vertical at the ball. Last column lifts the
    # inner longitudinal arch, while the lateral edge stays low.
    last = [
        # dorsal y,d     plantar y,d   half width, arch
        (1361, -8,       1361, 26,      15.5, 0),
        (1373,-13.4,     1373, 31.3,    19.2, 0),
        (1380,-14.8,     1380, 32.7,    20.4, 0),
        (1385,-15.2,     1385, 32.6,    20.5, 0),
        (1389,-15.9,     1390, 32,      20.4, 0),
        (1394,-17.9,     1401, 32,      20.6, 0),
        (1401,-23,       1419, 35,      21.0, 0),
        (1407,-28,       1439, 37,      22.0, 0),
        (1411,-32,       1453, 33,      23.4, 0),
        (1414,-36,       1462, 25,      24.2, 0),
        (1418,-43,       1465, 15,      24.2, 0),
        (1421,-49,       1465,  4,      24.0, 1),
        (1424,-55,       1465, -9,      24.8, 5),
        (1427,-61,       1464,-22,      25.5,10),
        (1430,-68,       1463,-37,      27.8,13),
        (1433,-77,       1464,-56,      32.0, 8),
        (1435,-84,       1465,-73,      34.7, 2),
        (1436,-90,       1465,-85,      35.8, 0),
        (1438,-97,       1465,-94,      35.2, 0),
        (1441,-104,      1463,-102,     32.4, 0),
        (1445,-111,      1461,-109,     25.5, 0),
        (1449,-114,      1458,-113,     17.8, 0),
    ]
    prev = None
    for top, front, bottom, rear, width, arch in catmull(last, 2):
        ring = []
        for j in range(24):
            angle = TAU*j/24
            u, v = math.sin(angle), math.cos(angle)
            t = .5-.5*v
            d = interp(front, rear, t)
            medial = smooth(.55,-.8,u)
            y = interp(top, bottom, t) - arch*t*medial
            d += (d-9)*(scale-1)*smooth(1420,1390,y)
            y += smooth(-55,-88,d)*max(0,u)*2.4*(1-t)
            w = width - arch*.40*medial
            # The lateral ankle bump sits slightly lower than the medial one.
            w += .74*math.exp(-((y-1383-4*u)/5)**2)*u*u
            ring.append(mesh.vert(point(u*w, y, d)))
        if prev is None:
            mesh.poly(ring)
        else:
            mesh.connect(prev, ring)
        prev = ring
    mesh.poly(prev[::-1])

    # Medial to lateral. The bases overlap the forefoot, but the distal pads
    # separate. Keep the nail plates on the same deformation field as the skin.
    for i,(x,r,base,end,height) in enumerate([
        (-25.5, 9.8, -96, -139, 10.8),
        ( -8.2, 7.0,-102, -137,  8.6),
        (  5.6, 6.4,-102, -133,  8.0),
        ( 18.1, 5.7, -98, -126,  7.3),
        ( 29.3, 5.2, -91, -117,  6.6),
    ]):
        prev = None
        for t, radius, lift in [
            (0,.82,4),(.18,1.07,3.1),(.38,.98,2.2),(.51,.93,1.6),
            (.61,.95,.7),(.73,1,0),(.84,.97,.05),(.94,.84,.3),(.986,.55,.6),
        ]:
            d = interp(base, end, t)
            cx = x*interp(.95,1,smooth(.2,.85,t))
            cy = FLOOR-height-lift
            ring = []
            for j in range(12):
                a = TAU*j/12
                u, v = math.sin(a), math.cos(a)
                u = math.copysign(abs(u)**.84, u)
                v = math.copysign(abs(v)**.76, v)
                ring.append(mesh.vert(point(cx+r*radius*u,cy-height*radius*v,d)))
            if prev is None:
                mesh.poly(ring)
            else:
                mesh.connect(prev, ring)
            prev = ring
        tip = mesh.vert(point(x, FLOOR-height-1, end))
        for j in range(len(prev)):
            mesh.poly((prev[j],prev[(j+1)%len(prev)],tip))
        nail = point(x, FLOOR-2*height+.42, interp(base,end,.772))
        mesh.ball(nail, (r*.72*scale, .84 if not i else .66, (base-end)*.145),
                  mat='nails', bone=toes, N=12, L=6)
    return mesh
