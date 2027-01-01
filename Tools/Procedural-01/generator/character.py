"""Construct the complete adult biped in author units before skinning."""
import random
import geometry as g
from layout import TAIL
from face import face_skin, expressions, ears, blob, fd

def color_family(field, keys, spec, reference=None):
    """Preserve the original palette's darks and highlights around a new midtone."""
    def channels(value):
        return [int(value[i:i+2],16) for i in (0,2,4)]
    src=channels(g.palette[reference or keys[0]])
    target=channels(spec[field].lstrip('#'))
    for name in keys:
        result=[]
        for x,a,b in zip(channels(g.palette[name]),src,target):
            v = (x*b/max(1,a)) if x<=a else b+(x-a)*(255-b)/max(1,255-a)
            result.append(f'{round(v):02x}')
        g.palette[name]=''.join(result)

def palette(spec):
    for key, group in (('skin',['skin','blush','nails','cheek']),
                       ('eyes',['eye','pupil']),('fur',['ear','tuft']),
                       ('hair',['hair','brow']), ('top',['teal']),('bottom',['navy'])):
        keys=[k for k in g.palette if k.split()[0] in group]
        color_family(key,keys,spec,group[0])
    g.palette['gold']=spec['accent'][1:]
    if spec['seed']:
        g.palette['accent']=spec['accent'][1:]
        color_family('bottom',['canvas','canvas hi','canvas dark'],spec)
    if spec['outfit']=='blazer':
        g.palette.update(shirt='ffffff',white='ffffff',purple=spec['accent'][1:],black='1e1e24')
        g.palette['tuft']='ffffff'
        g.palette['tuft shade']='d7dae3'
        if spec['hair'].upper()=='#D7DAE3':
            g.palette.update({'hair side':'acb0c9','hair dark':'85869f','hair inner':'61617b',
                'hair honey':'efeffb','hair light':'e3e4f2','hair edge':'686383','hair glint':'ffffff',
                'hair shadow':'9395af','hair amber':'d1d2e3','brow':'76708e'})

def star_pins():
    """Two beveled five-point hairpins following the swept ponytail fringe."""
    o=g.Surface('05b • Star clips','purple','head')
    for x,h,d,r in [(551,139,-99,11.6),(565,159,-94,8.5)]:
        previous=None
        o.ball((x,h,d+8),(3.2,2.6,9),'navy',N=12,L=7)
        for scale,dz,mat in [(1.,2,'navy'),(1.,-.4,'navy'),(.83,-1.5,'white'),(.65,-2.6,'purple')]:
            ring=[]
            for j in range(10):
                a=j*g.PI/5-.25
                length=scale*r*(.50 if j%2 else 1.)
                u=length*g.m.sin(a)
                ring.append(o.vert((x+u,h-length*g.m.cos(a),d+dz+.34*u)))
            if previous: o.connect(previous,ring,mat)
            else:o.poly(ring[::-1],'navy')
            previous=ring
        o.poly(previous,'purple')
        o.ball((x,h,d-3.1),(r*.14,r*.14,.75),'white',N=10,L=6)
    return o

def sculpt(spec):
    # A stable seed changes eye spacing, mouth width, jaw and small landmarks.
    rng=random.Random(spec['seed'])
    fitted=spec.get('reference') and spec['seed']==652
    if fitted:
        import violeta_face
        violeta_face.prepare(spec)
    vary=bool(spec['seed']) and not fitted
    spread=rng.uniform(-2.0,2.0) if vary else 0
    lean=rng.uniform(-.085,.085) if vary else 0
    jaw=rng.uniform(-.085,.085) if vary else 0
    smile=rng.uniform(.88,1.15) if vary else 1.
    head,features=face_skin(),expressions()
    def remap(surf, fn):
        for i,pt in enumerate(surf.pts): surf.pts[i]=fn(pt)
        for changes in surf.shapes.values():
            for i,pt in changes.items(): changes[i]=fn(pt)
    def features_map(p):
        x,h,d=p
        u=abs(x-508)
        if h<249:
            u2=34+(u-34)*spec['eyeSize']+spread
            v=216+(h-216)*spec['eyeSize']+(u-34)*lean
        else:
            u2=u*smile
            v=h
        xx=508+(-u2 if x<508 else u2)
        # Preserve the distance between each detail and the curved face.
        return g.V((xx,v,d+fd(xx,v)-fd(x,h)))
    if fitted:
        remap(features,lambda p:violeta_face.features(p,spec['eyeSize']/1.04))
    elif vary or spec['eyeSize']!=1:
        remap(features,features_map)
    if vary and spec['seed']%3==0 and spec['outfit']!='blazer':
        for side in [-1,1]:
            for j in range(10):
                u=rng.uniform(20,50)
                r=rng.uniform(.32,.79)
                blob(head,508+side*u,rng.uniform(232,241),r,r*.86,1.5,'skin edge',N=9)
    elif vary and spec['seed']%3==1 and spec['outfit']!='blazer':
        blob(head,551,237,1,1,1.44,'lash warm',N=12)
    def contour(p):
        x,h,d=p
        return g.V((508+(x-508)*(1+jaw*g.smooth(226,279,h)),h,d))
    if jaw:
        remap(head,contour)
        remap(features,contour)
    pair=ears()
    if fitted:violeta_face.finish(head,pair)
    for s,obj in zip((-1,1),pair):
        base=g.V((508+s*69,127,0))
        remap(obj,lambda pt: base+(pt-base)*spec['earSize'])
    return [head,features,*pair]

def assemble(spec):
    import hairstyles, wardrobe
    palette(spec)
    origin=g.V(TAIL[0])
    TAIL[:]=[tuple(origin+(g.V(point)-origin)*spec['tailLength']) for point in TAIL]
    if spec.get('reference'):
        import projection
        projection.prepare(spec,hairstyles)
        if spec['seed']==652:
            import violeta_face
            hairstyles.REFERENCE_FRINGE=violeta_face.fringe
    hair=hairstyles.make(spec['hairStyle'],spec['seed'])
    if spec['outfit']=='blazer':
        import blazer, plaid, figure
        if spec['hairStyle']=='ponytail':
            pins=star_pins()
            if spec.get('reference'):
                pins.assign=['metal shine' if m=='purple' else 'metal rim' if m=='navy' else m for m in pins.assign]
                for x,h,d in [(551,139,-99),(565,159,-94)]:
                    for radius,col,depth in [(2.4,'metal rim',3.2),(1.4,'metal shine',.8)]:
                        pins.tube([(x-17,h+6,d-4+depth,radius*.8),(x,h,d+depth,radius),(x+9,h-4,d+5+depth,radius*.5)],col,N=8)
            hair=[*hair,pins]
            if spec.get('reference') and spec['seed']==652:violeta_face.crown(hair)
        body=[*blazer.make(),*plaid.make(),figure.feline_tail(fluffy=bool(spec.get('reference')))]
    else:
        body=wardrobe.make(spec['outfit'])
    tail=next(o for o in body if o.name.startswith('12 '))
    if spec['seed']%2 and spec['outfit']!='blazer':
        for i,poly in enumerate(tail.faces):
            t=sum(poly)/(len(poly)*len(tail.pts))
            if .88<t: tail.assign[i]='tuft'
            elif .54<t<.59 or .7<t<.75: tail.assign[i]='ear shade'
    return [*sculpt(spec),*hair,*body]
