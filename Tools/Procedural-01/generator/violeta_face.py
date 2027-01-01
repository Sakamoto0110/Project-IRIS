"""Fitted neutral landmarks in the Violeta authoring frame, with live morphs."""
from geometry import V, palette, catmull, interp, smooth
import face

# Frontal positions in the source illustration, in 1024 × 1536 coordinates.
# The common author frame uses the nose line at x=508 and a 32-unit offset in y.
# Keep the unseen depth of the skull on the original rig.
SECTION=[
    (90,508,8,3,7,7),(100,508,7,35,36,34),(117,508,6,60,61,62),
    (138,508,4,71,73,76),(162,508,3,75,81,82),(185,508,2,73,83,84),
    (205,508,1,69.0,83,84),(222,508,0,64.5,84,83),(238,508,-1,61.8,84,76)]
# Retain Iris's lower cheek volume through the corners of the mouth.
SECTION.extend(row for row in face.IRIS_FACE if 247 <= row[0] <= 270)
SECTION=face.rounded_jaw(SECTION,297.8)

def prepare(spec):
    face.FACE=SECTION
    face.PROFILE=catmull(SECTION,4)
    face.FITTED=True
    if spec['eyes'].lower()=='#8a5cd6':
        palette.update({'eye ring':'311737','eye upper':'521c59','eye':'9e4bad',
                        'eye light':'e58be3','eye glint':'ffe0f8','pupil':'241027'})
    palette.update({'lash':'251422','lash warm':'49202c','lips':'713833',
                    'skin glow':'fff6ee'})

def features(p,size):
    x,y,z=p
    u=abs(x-508)
    if y<249:
        # The source irises are 73 units apart. Reshape eyelids and their
        # blink/gaze targets together, keeping the front-to-skin distance.
        across=(u-34.1)*size
        xx=508+(-1 if x<508 else 1)*(36.45+across)
        yy=211.7+(y-215.3)*.91*size-across*.108
    else:
        xx=508+(x-508)*1.10
        yy=y-.2-1.55*((x-508)/13)**2
    return V((xx,yy,z+face.fd(xx,yy)-face.fd(x,y)))

def finish(head,ears):
    # Local highlights and a narrow warm bridge shadow.
    face.blob(head,509.7,242.1,2.4,3.5,1.08,'skin shade')
    face.blob(head,506.5,241.5,1.28,2.25,1.35,'skin glow')
    face.blob(head,508.1,269.2,1.8,1.05,.75,'skin glow')
    for ear in ears:
        for v in ear.pts:
            v.y-=26*smooth(150,65,v.y)+7*smooth(167,115,v.y)*(1-smooth(120,70,v.y))

def crown(hair):
    for h in hair:
        for p in h.pts:
            p.y-=14*smooth(195,80,p.y)
            if h.name.startswith('04 '):
                taper=smooth(211,274,p.y)
                p.x=508+(p.x-508)*(1.065-.14*taper)
                p.y-=9*taper

def fringe(o,rng):
    """Swept fringe, two curved wisps at the cheeks and longer loose side locks."""
    from hairstyles import _strand
    for s in [-1,1]:
        _strand(o,[(32,109,-53,6,4),(67,143,-62,19,9),(84,184,-53,16,8),
                   (84,214,-45,14,5),(75,240,-48,8,4),(54,262,-59,.18,.1)],side=s,plane='side')
        _strand(o,[(47,121,-46,5,3),(83,159,-41,15,8),(91,199,-36,12,7),
                   (85,231,-32,10,4),(65,254,-44,.15,.1)],'hair side',side=s,plane='side')
        _strand(o,[(41,126,-64,5,4),(72,163,-75,12,6),(76,194,-70,10,4),
                   (69,221,-63,5,2),(60,238,-68,2,1),(46,249,-79,.1,.1)],side=s)
        _strand(o,[(67,179,-51,3,3),(72,206,-52,7,4),(65,236,-50,6,3),
                   (58,263,-41,5,2),(66,295,-57,4.7,2),(67,326,-79,3.1,1.4),
                   (55,347,-84,.15,.1)],side=s,shine=False)
        _strand(o,[(76,170,-37,.8,.6),(88,210,-45,1.4,1),(76,238,-50,1,.6),
                   (63,261,-51,.1,.1)],'hair side',side=s,shine=False)
    # The part is to the viewer's right. The other locks sweep over one brow.
    for i in (2,1,0):
        _strand(o,[(11,100,-46,5,4),(33+7*i,119,-70,15,8),
                   (48+8*i,150,-86+7*i,14,6),(57+9*i,175,-83+6*i,10,4),
                   (67+9*i,198+7*i,-72+6*i,.18,.1)],'hair side' if i==1 else 'hair')
    for i,(tip,end) in enumerate([(-71,209),(-59,199),(-38,190),(-17,202)]):
        _strand(o,[(6+i*3,99,-51,7,4),(tip*.30+8,117,-72-i*2,17,7),
                   (tip*.58+5,144,-81-4*i,19,7),(tip*.74+2,169,-80-6*i,13,5),
                   (tip*.86,end-10,-74-9*i,5,3),(tip,end,-72-9*i,.1,.1)],
                'hair',shine=i!=1)
    _strand(o,[(17,103,-58,5,3),(21,126,-79,9,5),(18,157,-96,8,5),
               (11,185,-109,5,3),(-2,205,-106,2.6,1.3),(-14,219,-100,.1,.1)])
    _strand(o,[(8,112,-68,2,1),(9,149,-99,4,2),(4,177,-106,3,2),
               (-11,198,-103,1.9,1),(-20,205,-96,.1,.1)],'hair',shine=False)
