"""Iris calibration heads in the procedural generator's A09 authoring frame.

Both characters share the standard facial targets and ear bind points.
The nape transitions onto the existing upper-body bones for pose previews.
"""
import math
from random import Random

import character
import geometry as g
from face import fd
from hair import lock
from hairstyles import _scalp


def _colors():
    # The eye labels are per image side in the frontal reference.
    g.palette.update({
        'hair': 'a84f3e', 'hair side': '934033', 'hair edge': '642d26',
        'hair dark': '70352b', 'hair shadow': '80382e', 'hair inner': '632b25',
        'hair honey': 'ce7c61', 'hair light': 'b05a45', 'hair glint': 'e79678',
        'hair amber': 'b96047', 'brow': '71382c', 'ear': 'a24b3d',
        'ear shade': '75322e', 'ear dusk': '612927', 'tuft': 'fff5f3',
        'tuft shade': 'e3c3bd', 'eye ring': '1d2b52', 'eye upper': '2b4574',
        'eye': '487dc0', 'eye light': '9ed0f7', 'eye glint': 'd3f0ff',
        'pupil': '161728', 'eye gold ring': '553315', 'eye gold upper': '99511b',
        'eye gold': 'd99226', 'eye gold light': 'ffd979', 'eye gold glint': 'fff3c0',
        'pupil gold': '301912',
    })
    # Preserve the warmth of the skin without adding a strong expression.
    for name in ('cheek outer', 'cheek mid', 'cheek warm', 'blush'):
        g.palette[name] = g.palette['skin']


def _head(spec, male):
    # Start from the neutral A09 topology rather than a random seed variation.
    head, features, *ears = character.sculpt(dict(spec, seed=0, eyeSize=1.0))
    for i, (poly, name) in enumerate(zip(features.faces, features.assign)):
        if (name.startswith('eye') or name == 'pupil') and features.pts[poly[0]].x > 508:
            features.assign[i] = name.replace('eye', 'eye gold') if name != 'pupil' else 'pupil gold'

    def transform(surface, fn):
        surface.pts[:] = [fn(g.V(p)) for p in surface.pts]
        for changes in surface.shapes.values():
            for index, position in changes.items():
                changes[index] = fn(g.V(position))

    def jaw(p):
        # A slightly wider jaw under the male cheeks with a round chin tip.
        p.x += (p.x - 508) * (.083 if male else .024) * g.smooth(219, 275, p.y)
        return p

    def place(p):
        x, h, d = p
        if h < 250:
            side = 1 if x > 508 else -1
            u = abs(x - 508)
            v = 216 + (h-216)*(.73 if male else .92)
            if male:
                v -= (u-34)*.092
            xx = 508 + side*((u-34)*(.98 if male else 1.0) + 33.2)
        else:
            xx = 508 + (x-508)*(1.06 if male else .91)
            v = h + 1.5 * min(1, ((x-508)/13)**2)
        return jaw(g.V((xx, v, fd(xx, v) + d - fd(x, h))))

    transform(head, jaw)
    transform(features, place)
    for ear in ears:
        def lift(p):
            p.y -= 5 * g.smooth(141, 70, p.y)
            return p
        transform(ear, lift)
    return [head, features, *ears]


def _bind(p):
    return g.segment_weights(p.y, [(244, 'head'), (304, 'neck'), (362, 'chest'),
                                   (465, 'chest'), (600, 'spine')])


def _rear(surface, male):
    # The solid underlayer keeps light out between separate overlapping locks.
    rows = [
        (169, 508, 54, 56, 17, 28), (200, 508, 64, 78, 33, 37),
        (236, 508, 71, 90, 40, 42), (268, 508, 82, 86, 42, 36),
        (302, 508, 99, 84, 37, 27),
    ]
    if male:
        rows.extend([(326, 508, 108, 76, 22, 20), (347, 508, 115, 49, 10, 9),
                     (359, 508, 112, 25, 6, 6)])
    else:
        rows.extend([(342, 508, 116, 106, 31, 31), (388, 508, 128, 131, 29, 28),
                     (440, 508, 131, 146, 29, 31), (494, 508, 124, 138, 22, 24),
                     (530, 508, 119, 114, 14, 16), (560, 508, 116, 63, 8, 11)])
    shell = []
    for h, x, z, w, f, b in rows:
        taper = g.smooth(248, 352 if male else 545, h)
        shell.append((h-taper*(22 if male else 49), x, z, w*(1-.18*taper), f, b))
    surface.loft(shell, 'hair shadow', N=24, steps=2)
    rng = Random(190)
    # Overlapping S-curves end at distinct heights, with a shorter outer tier.
    for tier, count in enumerate((14, 12)):
        for i in range(count):
            ratio = (i/(count-1) - .5)*1.94
            phase = 1.55*i + 1.22*tier
            xdir = 1 if ratio > 0 else -1
            finish = (376 if male else 598) - (28 if male else 76)*tier
            finish -= abs(ratio)**1.5 * (25 if male else 63)
            finish += rng.uniform(-18, 18) if male else rng.uniform(-32, 32)
            coords = []
            for j in range(10):
                u = j/9
                height = g.interp(112 + 15*(i%3) + 16*tier, finish, u)
                x, z, w, f, b = g.interpolate_at(rows, min(height, 323 if male else 505))
                w *= .68 + .32*g.smooth(120, 205, height)
                ripple = math.sin(phase+u*11) * (4 + 8*u)
                x += ratio*(w + 5) + ripple
                x += xdir*(8 + 13*tier)*u**7 * math.sin(phase+.6)
                z += (b+8*tier)*math.sqrt(1-ratio*ratio) + 2*math.sin(u*12 + phase)
                z -= 7 * g.smooth(235, 142, height)
                if tier == 1 and abs(ratio) > .7:
                    z -= 10 * u
                radius = (w/(count-1)*1.7+5)*(.66+.34*math.sin(math.pi*u))
                if j == 9:
                    radius = .18
                elif j == 8:
                    radius *= .71
                coords.append((x, height, z, radius, radius*.42))
            surface.tube(coords, ('hair side','hair','hair','hair light')[i%4],
                         N=7, steps=2, profile=(1,0,0))


    # The front of the rear fall also needs volume when the arms move aside.
    if male:
        return
    for s in (-1, 1):
        for j in range(7):
            phase = 1.8 * j + s
            m = j/6
            nodes = []
            for k in range(11):
                u = k/10
                h = 272 + (308 - 52*m + 23*math.sin(phase))*u
                w = 48 + 37*m + g.smooth(260,435,h)*(8+65*m)
                wave = math.sin(phase + u*11)
                x = w + wave*(12+6*m) - 19*u**5
                z = 68 + g.smooth(280, 358, h)*(31 + m*10) + 7*math.cos(phase+u*11)
                width = 10+8*math.sin(u*math.pi)
                if k==9:
                    width *= .62
                if k==10:
                    width = .12
                    x += (10 if j%2 else -14)
                nodes.append((508+s*x,h,z,width,width*.43))
            surface.tube(nodes, ('hair side','hair','hair shadow','hair')[j%4],
                         N=7, steps=2, profile=(1,0,0))


def _layers(o, male):
    def strand(s, points, color='hair', profile=(1,0,0)):
        o.tube([(508+s*x, y, z, w, max(.1, w*.47)) for x,y,z,w in points],
               color, N=8, steps=3, profile=profile)

    for side in (-1, 1):
        for i in range(4):
            # Fine temples and flicks around the ears. The rear layers fold in.
            y = 181 + 25*i + side*3 + (0,8,-1,1)[i]
            d = -54+18*i
            flare = (6, -8, 4, -2)[i] if male else (-4,-12,-7,3)[i]
            strand(side, [(45, 110, -52, 5), (76, 142, d-3, 16),
                          (86, y-35, d-5, 18), (90+flare*.2, y-13, d, 12),
                          (105+flare*.6, y+2, d+1, 5), (120-3*i+flare, y-3*(i%3), d-1, .18)],
                   ('hair light','hair','hair side','hair')[i], profile=(1,0,.35*side))
        strand(side, [(54,123,-56,6),(72,155,-62,15),(75,182,-56,12),
                      (71,212,-57,10),(62,236,-62,6),(46,247,-73,.15)])
        strand(side, [(70,155,-48,3),(83,192,-45,11),(80,220,-49,9),
                      (69,246,-52,6),(53,255,-58,.18)], 'hair side')
        # Frame the neck and curl away from the upper arms.
        for i in range(4):
            end = 280 + i*18 + side*4 + (2, 12, 0, 15)[i]
            flare = (4,-7,0,5)[i] + 4*side
            strand(side, [(73,172,19+i*7,7),(89,217,30+i*8,17),
                          (84,249,42+i*6,16),(92, end-36, 49+i*6,14),
                          (96+i*4+flare, end-12, 70+i*9,9),(110+i*5+flare,end-7,86+i*8,4),
                          (122+i*5+flare,end-12-4*(i%2),89+i*8,.2)],
                   ('hair','hair side','hair','hair light')[i])
        # The two front wisps curl over the clavicles and trail down the chest.
        for i in range(2):
            end = 353+33*i+side*5
            strand(side, [(82,201,-20,8),(81,242,-26,14),(62+i*12,280,-30,12),
                          (63+i*12,305,-54,11),(63+i*8,324,-84,9),
                          (56+i*6,end-25,-93,6),(49+i*10,end-9,-98,3.5),
                          (37+19*i,end,-98,.18)], 'hair' if i else 'hair side')


def _fringe(o, male):
    def swoop(side, points, color='hair', shine=False):
        lock(o, [(508+side*x,y,z,w,t) for x,y,z,w,t in points],
             color, 'front', shine, False, False)

    swoop(1, [(0,100,-45,4,3),(0,123,-74,14,8),
              (0,158,-94,14,7),(0,190,-95,7,4),(2,205,-95,.1,.1)],'hair side')
    for s in (-1, 1):
        # Fans of bangs start at the center part. Tips stay clear of the pupils.
        swoop(s,[(0,94,-27,8,6),(34,101,-54,15,9),(57,131,-74,21,10),
                 (76,162,-71,15,8),(89,177,-62,8,5),(110,178,-50,.2,.15)],'hair')
        swoop(s,[(5,91,-21,8,5),(23,106,-65,18,10),(46,138,-87,18,8),
                 (63,167,-87,12,7),(80,186,-76,6,4),(98,188,-67,.2,.12)],
              'hair light' if s<0 else 'hair', True)
        swoop(s,[(5,96,-43,6,4),(18,120,-82,12,7),(30,145,-97,13,8),
                 (40,164,-97,8,5),(51,185,-87,4,3),(63,200,-73,.1,.1)],
              'hair' if s<0 else 'hair side')
        swoop(s,[(5,132,-87,1,1),(17,152,-99,6,3),(29,167,-102,4,2),
                 (40,190,-96,1.6,1),(42,198,-95,.1,.08)])
    # One shorter lock and one long tapered lock sweep past one another.
    swoop(1,[(4,98,-47,5,4),(13,125,-93,14,9),(16,155,-103,12,7),
             (12,179,-103,9,5),(5,197,-103,4,3),(-6,211,-100,.1,.08)], 'hair',True)
    swoop(-1,[(4,94,-45,6,4),(16,114,-82,15,8),(18,148,-102,16,8),
              (13,178,-106,12,6),(4,201,-109,6,4),(9,226 if male else 220,-100,.1,.1)],'hair')
    swoop(-1,[(10,99,-50,1,1),(29,124,-79,4,2),(32,153,-99,3,1.8),
              (33,175,-100,2,1.2),(27,202,-99,.1,.08)],'hair side')
    # A loose crown flick breaks the outline of the male pilot's swept part.
    if male:
        swoop(-1,[(4,105,-58,5,4),(1,86,-55,4,3),(11,73,-38,3,2.5),
                  (27,69,-30,2,1.2),(46,75,-27,.1,.08)],'hair')


def make(spec, sex):
    """Return skinned head surfaces after the caller applies the actor palette."""
    if sex not in ('female', 'male'):
        raise ValueError('Unknown pilot sex')
    male = sex == 'male'
    _colors()
    head = _head(spec, male)
    cap = g.Surface('04 • Wolf cut crown', 'hair')
    layers = g.Surface('05 • Wolf cut layers', 'hair', _bind)
    _scalp(cap, Random(410), 'wolf')
    _rear(layers, male)
    _layers(layers, male)
    _fringe(cap, male)
    return [*head, cap, layers]
