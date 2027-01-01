"""Four rig-compatible garment cuts in the same authoring space as figure.py.

Tailoring is done before the shared body warp. Patches, bindings and hardware
belong to their host surface, so they use its skin weights in every pose.
"""
import math
from figure import figure, cloth_at, TPROFILE, LEGSHAPE
from geometry import V, PI, TAU, catmull, interpolate_at, smooth, interp


def _shell(h, angle, lift=1.6):
    """Shirt position with an outward allowance for a layer of material."""
    p = cloth_at(h, angle)
    p.x += math.sin(angle)*lift
    p.z -= math.cos(angle)*lift
    return p


def _panel(o, material, sections, lift=1.6):
    """Sew strips between neckline-relative angles. Retain each cloth row."""
    width = max(2, math.ceil(max(abs(b-a) for _, a, b in sections)*11))
    previous = None
    for (h0, a0, b0), (h1, a1, b1) in zip(sections, sections[1:]):
        rows = ([h0] if previous is None else []) + [h for h, *_ in TPROFILE if h0<h<h1] + [h1]
        for h in rows:
            t = (h-h0)/(h1-h0)
            a, b = interp(a0,a1,t), interp(b0,b1,t)
            # Give each insert a thin backing. Consistent outward normals
            # survive Blender's recalculation, even under back-face culling.
            full = abs(abs(b-a)-TAU)<1e-6
            angles = [interp(a,b,i/width) for i in range(width if full else width+1)]
            row = [o.vert(_shell(h,ang,lift)) for ang in angles]
            lining = [o.vert(_shell(h,ang,lift-.32)) for ang in angles]
            if previous:
                outer,inner = previous
                o.connect(outer,row,material,loop=full)
                o.connect(lining,inner,material,loop=full)
                if not full:
                    for j in (0,-1):
                        o.poly([outer[j],inner[j],lining[j],row[j]],material)
            else:
                o.connect(row,lining,material,loop=full)
            previous = row,lining
    o.connect(lining,row,material,loop=full)


def _ring(o, material, h, radius, lift):
    o.tube([(*_shell(h,TAU*i/64,lift),radius) for i in range(64)], material,
           N=6, steps=1, profile=(0,1,0), loop=True)


def _symmetric(o, material, sections, lift=1.6):
    for side in (-1,1):
        _panel(o,material,[(h,a*side,b*side) for h,a,b in sections],lift)


def _sleeve(o, style):
    # The sleeve loft has 28 axial intervals, each with 40 faces.
    bands = {
        'flight': [(15,'navy'),(17,'gold'),(19,'navy'),(20,'gold'),(25,'teal'),(28,'navy')],
        'varsity':[(16,'navy'),(19,'rubber'),(21,'navy'),(24,'rubber'),(28,'navy')],
        'atelier':[(20,'teal'),(22,'teal shade'),(27,'teal light'),(28,'navy')],
    }
    start = 0
    for end, color in bands[style]:
        o.assign[start*40:end*40] = [color]*((end-start)*40)
        start = end
    if style == 'atelier':
        for i in range(22,28):
            ring=o.pts[i*40:(i+1)*40]
            center=sum(ring,V())/40
            for p in ring:
                p.x += (p.x-center.x)*.09
                p.z += (p.z-center.z)*.09


def _flight_arm(o):
    # Convert the arm loft to a long technical undersleeve. The hand remains bare.
    for n in range(46):
        ring = o.pts[n*28:(n+1)*28]
        c = sum(ring,V())/28
        h = c.y
        extra = smooth(436,482,h)*smooth(748,726,h)
        for p in ring:
            p.x += (p.x-c.x)*.105*extra
            p.z += (p.z-c.z)*.105*extra
        if n < 45:
            mat = ('navy' if h<613 else 'navy light' if h<688 else 'navy seam'
                   if h<710 else 'gold' if h<719 else 'navy' if h<739 else 'skin')
            o.assign[n*28:(n+1)*28] = [mat]*28
    for i in range(45*28,len(o.faces)):
        if o.assign[i]=='skin shade' and o.pts[o.faces[i][0]].y<639:
            o.assign[i]='navy seam'


def _flight(o):
    # A stand collar slopes into the existing neckline, following the neck bones.
    last = [o.vert((508+26*math.sin(a),305,1-26*math.cos(a)))
            for a in (TAU*i/64 for i in range(64))]
    for k in range(7):
        t = k/6
        row = []
        for i in range(64):
            a = TAU*i/64
            start = V((508+30*math.sin(a),302,1-30*math.cos(a)))
            point = start.lerp(_shell(325.6,a,2.9),t)
            point.y += (1-t)*4*math.cos(a)
            point.x += math.sin(a)*1.5*math.sin(PI*t)
            point.z -= math.cos(a)*1.5*math.sin(PI*t)
            row.append(o.vert(point))
        if last:
            o.connect(last,row,'gold' if k<=1 else 'navy')
        last=row

    _symmetric(o,'navy',[(326,.55,1.82),(349,.51,1.84),(370,.71,1.81),(391,1.17,1.80)])
    # Dark rib panels frame the teal front and continue around the back.
    _symmetric(o,'navy',[(379,1.34,1.91),(416,1.15,2.11),(493,.95,2.23),
                          (539,.67,2.42),(600,.77,2.38),(669,1.10,2.21)])
    _symmetric(o,'accent',[(386,1.27,1.31),(416,1.13,1.17),(493,.92,.97),
                             (539,.64,.70),(600,.745,.795),(665,1.05,1.10)],2.3)
    _panel(o,'teal dark',[(326,-.045,.045),(667,-.045,.045)],1.7)
    _panel(o,'gold',[(326,-.012,.012),(667,-.012,.012)],2.4)
    _panel(o,'navy',[(338,-.065,.065),(355,-.051,.051)],3.1)
    _panel(o,'gold',[(341,-.037,.037),(351,-.02,.02)],4.2)

    # Wing insignia and two smaller bars on one side of the chest.
    _panel(o,'navy',[(386,.21,.62),(412,.23,.64)],2.1)
    _panel(o,'gold',[(390,.25,.59),(395,.25,.59),(401,.25,.41)],3.0)
    _panel(o,'accent',[(405,.25,.44),(408,.25,.44)],3.0)
    # Belt and recessed buckle.
    _panel(o,'navy seam',[(590,-PI,PI),(620,-PI,PI)],4.6)
    _ring(o,'navy light',590,1.35,4.9)
    _ring(o,'navy light',620,1.35,4.9)
    _panel(o,'gold',[(594,-.22,.22),(617,-.20,.20)],5.7)
    _panel(o,'navy',[(598,-.17,.17),(613,-.16,.16)],6.8)
    _symmetric(o,'teal dark',[(587,.56,.72),(623,.56,.72)],6.1)


# The glyphs follow the same torso profile as the cloth. Small gaps keep
# independent color panels from becoming coplanar at the corners.
def _number(o, angle, material, lift):
    def section(left,right,top,bottom):
        _panel(o,material,[(top,angle+left,angle+right),(bottom,angle+left,angle+right)],lift)
    section(-.40,-.06,396,408)
    section(-.40,-.29,408,453)
    section(-.17,-.06,408,453)
    section(-.40,-.06,453,465)
    section(.05,.40,396,408)
    _panel(o,material,[(408,angle+.28,angle+.40),(465,angle+.10,angle+.23)],lift)


def _varsity(o):
    _symmetric(o,'navy',[(326,.83,2.25),(350,.99,2.08),(383,1.38,1.85),
                         (500,1.35,1.80),(665,1.28,1.83)])
    _panel(o,'navy',[(325,-PI,PI),(333,-PI,PI)],2.0)
    _ring(o,'rubber',333,2.8,2.2)
    for angle in (0,PI):
        _number(o,angle-.026,'navy',2.25)
        _number(o,angle,'rubber',3.4)
        _panel(o,'navy',[(376,angle-.33,angle+.33),(382,angle-.33,angle+.33)],2.1)
    _panel(o,'navy',[(619,-PI,PI),(669,-PI,PI)],2.4)
    for h in (626,643):
        _panel(o,'rubber',[(h,-PI,PI),(h+7,-PI,PI)],3.0)


def _atelier(o):
    # Narrow shoulder straps curve from the front bib to a crossed back.
    _symmetric(o,'navy',[(328,.99,1.31),(351,.61,.85),(392,.49,.70),
                          (417,.54,.74)],2.1)
    for s in (1,-1):
        _panel(o,'navy',[(328,PI+s*1.3,PI+s*.95),(357,PI+s*.74,PI+s*.48),
                         (432,PI+s*.10,PI-s*.11),(539,PI-s*.69,PI-s*.94),
                         (569,PI-s*.86,PI-s*1.09)],2.0+s*.35)
    _panel(o,'navy',[(329,.98,2.13),(340,.91,2.30)],2.0)
    _panel(o,'navy',[(329,-.98,-2.13),(340,-.91,-2.30)],2.0)

    bib=[(392,-.79,.79),(449,-.84,.84),(495,-.94,.94),
         (571,-1.28,1.28),(621,-1.42,1.42),(669,-1.52,1.52)]
    _panel(o,'navy',bib,2.6)
    _panel(o,'navy seam',[(392,-.79,.79),(401,-.79,.79)],3.3)
    _symmetric(o,'canvas',[(380,.49,.70),(411,.48,.70),(419,.51,.66)],3.6)
    for s in (-1,1):
        _panel(o,'gold',[(384,s*.465,s*.73),(393,s*.465,s*.73)],4.2)
        o.ball(_shell(409,s*.594,4.2),3.1,'gold',N=10,L=6)

    # Chest patch, utility pockets, edge stitching and an adjustable waist tie.
    _panel(o,'navy light',[(434,-.26,.26),(472,-.30,.30),(480,-.065,.065)],3.9)
    _panel(o,'canvas',[(435,-.26,.26),(442,-.26,.26)],4.7)
    _panel(o,'gold',[(436,-.21,-.09),(440,-.21,-.09)],5.3)
    _panel(o,'canvas',[(556,-PI,PI),(574,-PI,PI)],3.6)
    _symmetric(o,'navy light',[(584,.09,1.00),(642,.09,1.03),(648,.15,.97)],4.4)
    _symmetric(o,'canvas',[(584,.09,1.00),(590,.09,1.00)],5.2)
    _symmetric(o,'gold',[(585,.16,.24),(589,.16,.24)],6.0)
    _ring(o,'navy seam',665,1.1,3.6)


def _trousers(o,style):
    # Change the cut along each calf while retaining the hip and ankle seams.
    profile=catmull(LEGSHAPE,4)
    if style in ('atelier','flight'):
        for p in o.pts:
            if p.y < 810:
                continue
            w,d,rx,_,_ = interpolate_at(profile,p.y)
            side=-1 if p.x<504 else 1
            cx=504+side*w+(-side*1.5-5.5)*smooth(940,1300,p.y)+(4.5*side-.5)*math.exp(-((p.y-1008)/91)**2)
            if style=='atelier':
                extra=smooth(835,1035,p.y)*smooth(1320,1275,p.y)*min(.72,14.0/rx)
            else:
                extra=smooth(830,965,p.y)*smooth(1334,1300,p.y)*.095
            p.x+=(p.x-cx)*extra
            p.z+=(p.z-d)*extra
    for i,face in enumerate(o.faces):
        if o.assign[i] not in ('navy','navy cuff'):
            continue
        p=o.pts[face[0]]
        if p.y<778:
            continue
        w,d,rx,f,r=interpolate_at(profile,p.y)
        outside=abs(p.x-504)>w+rx*.35
        depth=(p.z-d)/(f if p.z<d else r)
        if style=='varsity' and outside and -.18<depth<.25:
            o.assign[i]='rubber'
        if style=='flight':
            if p.y>=1130:
                o.assign[i]='navy seam' if p.y>1165 else 'canvas'
            elif outside and abs(depth)<.23:
                o.assign[i]='teal'
        if style=='atelier' and 1260<p.y<1305:
            o.assign[i]='navy light'


def make(style):
    if style not in ('casual','flight','varsity','atelier'):
        raise ValueError('Unsupported wardrobe style: '+str(style))
    surfaces = figure()
    if style=='casual':
        return surfaces
    top, trousers = surfaces[1:3]
    top.name = '07 • '+style.capitalize()+' top'
    trousers.name = '09 • '+style.capitalize()+' trousers'
    {'flight':_flight, 'varsity':_varsity, 'atelier':_atelier}[style](top)
    _trousers(trousers,style)
    for sleeve,arm,shoe in (surfaces[4:7],surfaces[7:10]):
        _sleeve(sleeve,style)
        if style=='flight':
            _flight_arm(arm)
            shoe.assign[:]=['navy seam' if m=='skin' else m for m in shoe.assign]
    return surfaces
