"""Procedural mesh helpers for Iris. All authored geometry lives in A09 pixels.
The first two components are the original image x/y, the third is rearward."""
from __future__ import annotations
import math as m
from mathutils import Vector as V
from collections import defaultdict
import bpy, bmesh
from pathlib import Path

SCALE = 1 / 800
BUILD = FACE_WIDTH = EAR_SIZE = 1.0
CX, FLOOR = 506, 1465
PI, TAU = m.pi, m.tau

def measurements(recipe):
    # Set once, before importing the geometry consumers. The skull landmark
    # (excluding ears and hair) is at row 100, and soles at row 1465.
    global SCALE, BUILD, FACE_WIDTH, EAR_SIZE
    SCALE = recipe['heightCm'] * .01 / (FLOOR - 100)
    BUILD = recipe['build']
    FACE_WIDTH = recipe['faceWidth']
    EAR_SIZE = recipe['earSize']

def widths(h):
    t = smooth(265,365,h)
    return interp(FACE_WIDTH,BUILD,t), interp(1.,1.+.76*(BUILD-1),t)

def world(p):
    # The rig, IK targets, all blend shapes and every garment use this map.
    x,h,d = p
    w,z=widths(h)
    return V(((x-CX)*w*SCALE,d*z*SCALE,(FLOOR-h)*SCALE))

def author(p):
    x,y,z=p
    h=FLOOR-z/SCALE
    w,depth=widths(h)
    return V((x/(SCALE*w)+CX,h,y/(SCALE*depth)))

def unit(x,lo=0,hi=1):
    return min(hi,max(lo,x))

def smooth(a,b,t):
    r = unit((t-a)/(b-a))
    return r*r*(3-2*r)

def interp(a,b,t):
    return a+(b-a)*t

def catmull(ctrl,steps=4,loop=False):
    pts=[tuple(p) for p in ctrl]
    if len(pts)<2: return pts
    if steps<2: return pts
    if loop:
        padded=[pts[-1]]+pts+pts[:2]
    else:
        padded=[tuple(2*x-y for x,y in zip(pts[0],pts[1]))]+pts+[tuple(2*x-y for x,y in zip(pts[-1],pts[-2]))]
    out=[]
    for i in range(len(padded)-3):
        prev,start,end,nxt=padded[i:i+4]
        for j in range(steps):
            t=j/steps
            out.append(tuple(.5*(2*b+t*((-a+c)+t*((2*a-5*b+4*c-d)+t*(-a+3*b-3*c+d)))) for a,b,c,d in zip(prev,start,end,nxt)))
    if not loop: out.append(pts[-1])
    return out

def interpolate_at(table,h):
    if h<=table[0][0]: return table[0][1:]
    if h>=table[-1][0]:return table[-1][1:]
    for a,b in zip(table,table[1:]):
        if h<=b[0]:
            return tuple(interp(x,y,(h-a[0])/(b[0]-a[0])) for x,y in zip(a[1:],b[1:]))

def weight(name):
    if isinstance(name,str): return {name:1.0}
    return name

def mix(a,b,t):
    t=unit(t)
    if t<.0001:return weight(a)
    if t>.9999:return weight(b)
    vals=defaultdict(float)
    for k,v in weight(a).items():vals[k]+=v*(1-t)
    for k,v in weight(b).items():vals[k]+=v*t
    return dict(vals)

def segment_weights(pos,entries):
    if pos<=entries[0][0]:return weight(entries[0][1])
    for (start,s),(end,t) in zip(entries,entries[1:]):
        if pos<=end:return mix(s,t,smooth(start,end,pos))
    return weight(entries[-1][1])

def rgb(hexstr):
    values=[int(hexstr[i:i+2],16)/255 for i in (0,2,4)]
    return tuple(v/12.92 if v<=.04045 else ((v+.055)/1.055)**2.4 for v in values)+(1.0,)

palette={
    'skin':'f9c8ab','skin shade':'e4a583','skin edge':'9c5945','skin glow':'ffdfc3','blush':'efad93','nails':'f7b49c',
    'hair':'a65940','hair side':'91432f','hair dark':'662f28','hair inner':'4e2925','hair honey':'ce8055','hair light':'ba6645',
    'hair edge':'53261f','hair glint':'e6a36a','hair shadow':'77392e','hair amber':'bb6b4d',
    'ear':'9b8c90','ear dusk':'716367','ear shade':'645158','tuft':'f8e4dc','tuft shade':'d2aaa0',
    'lash':'291419','lash warm':'512626','brow':'663224','sclera':'fff9f4','sclera shade':'e0c9c1',
    'cheek outer':'f9c5aa','cheek mid':'f9c0a6','cheek warm':'f8bca3',
    'eye ring':'14312a','eye upper':'225242','eye':'3f8f65','eye light':'7fd886','eye glint':'b9ef98','pupil':'12271f','white':'fffaf5',
    'lips':'984b42','mouth':'491e21','tongue':'df8077','teeth':'ffebdd',
    'teal':'3b7a80','teal light':'49848a','teal shade':'2e656c','teal dark':'1c464f','teal seam':'284d52',
    'navy':'3b3e5b','navy shade':'282b46','navy seam':'24243b','navy light':'484a67','navy cuff':'34354e',
    'canvas':'704539','canvas hi':'946458','canvas dark':'48302b','rubber':'efe0d5','sole':'bca398','lace':'fff4e6','lace shade':'cfb5a1',
    'stage':'e4d7cc','accent':'9ee5d1','gold':'ffd79f'
}
mats={}

def material(name):
    if name in mats:return mats[name]
    mat = bpy.data.materials.new("Iris / "+name)
    mat.diffuse_color=rgb(palette[name])
    mat.use_nodes=True
    bs=mat.node_tree.nodes.get('Principled BSDF')
    bs.inputs['Base Color'].default_value=mat.diffuse_color
    bs.inputs['Roughness'].default_value=.80
    bs.inputs['Specular IOR Level'].default_value=.13 if name.startswith('hair') else .085
    bs.inputs['Emission Color'].default_value=mat.diffuse_color
    bs.inputs['Emission Strength'].default_value=.58 if name in ['white','eye light','eye glint'] else .22
    mats[name]=mat
    return mat

class Surface:
    def __init__(self,name,material,bind='head'):
        self.name=name
        self.default=material
        self.bind=bind
        self.pts=[]
        self.faces=[]
        self.assign=[]
        self.skin=[]
        self.shapes=defaultdict(dict)
    def vert(self,pt,bone=None,keys=None):
        v=V(pt)
        i=len(self.pts)
        self.pts.append(v)
        b=self.bind if bone is None else bone
        if callable(b):b=b(v)
        self.skin.append(weight(b))
        if keys:
            for name,p in keys.items():self.shapes[name][i]=V(p)
        return i
    def poly(self,indices,mat=None):
        self.faces.append(tuple(indices))
        self.assign.append(mat or self.default)
    def connect(self,a,b,mat=None,loop=True):
        assert len(a)==len(b)
        for j in range(len(a)-(0 if loop else 1)):
            k=(j+1)%len(a)
            self.poly([a[j],b[j],b[k],a[k]],mat(j) if callable(mat) else mat)
    def loft(self,profile,mat=None,N=40,steps=3,bone=None,deform=None,cap=True,exponent=1):
        """Closed contours with controls (image y, center x, center depth, x radius, front radius, optional rear radius)."""
        rings=[]
        for h,cx,cd,w,f,r in catmull([tuple(row)+(row[-1],) if len(row)==5 else row for row in profile],steps):
            ring=[]
            for j in range(N):
                ang=TAU*j/N
                sc,cc=m.sin(ang),m.cos(ang)
                sx=m.copysign(abs(sc)**exponent,sc)
                sy=m.copysign(abs(cc)**exponent,cc)
                point=V((cx+max(.04,w)*sx,h,cd-max(.04,f if cc>0 else r)*sy))
                if deform:point=deform(point,ang)
                ring.append(self.vert(point,bone))
            if rings:self.connect(rings[-1],ring,(lambda j:mat(h,TAU*j/N)) if callable(mat) else mat)
            rings.append(ring)
        if cap:
            self.poly(rings[0],mat(profile[0][0],0) if callable(mat) else mat)
            self.poly(list(reversed(rings[-1])),mat(profile[-1][0],0) if callable(mat) else mat)
        return rings
    def ball(self,p,size,mat=None,bone=None,N=16,L=10,rot=None):
        center=V(p)
        if isinstance(size,(float,int)):size=(size,)*3
        def make(q):
            point=V(q)
            return self.vert(center+(rot@point if rot is not None else point),bone)
        top=make((0,-size[1],0))
        last=None
        for i in range(1,L):
            v=i*PI/L;s=m.sin(v)
            ring=[make((size[0]*s*m.sin(TAU*j/N),-size[1]*m.cos(v),-size[2]*s*m.cos(TAU*j/N))) for j in range(N)]
            if last:self.connect(last,ring,mat)
            else:
                for j in range(N):self.poly([top,ring[j],ring[(j+1)%N]],mat)
            last=ring
        end=make((0,size[1],0))
        for j in range(N):self.poly([end,last[(j+1)%N],last[j]],mat)
    def tube(self,ctrl,mat=None,bone=None,N=10,steps=3,profile=(1,0,0),loop=False,cap=True,tag=None):
        """Centerline (x, y, depth, radius along profile, optional orthogonal radius).
        Cross sections are parallel transported to avoid sudden twists."""
        data=catmull([tuple(row)+(row[-1],) if len(row)==4 else row for row in ctrl],steps,loop)
        path=[V(r[:3]) for r in data]
        rings=[]
        axis=V(profile)
        for i,(center,section) in enumerate(zip(path,data)):
            a=path[i-1] if loop or i>0 else path[i]
            b=path[(i+1)%len(data)] if loop or i+1<len(data) else path[i]
            tangent=(b-a).normalized()
            axis=axis-tangent*axis.dot(tangent)
            if axis.length<.0001:axis=tangent.orthogonal()
            axis.normalize()
            across=tangent.cross(axis).normalized()
            row=[]
            for j in range(N):
                angle=TAU*j/N
                pos=center+axis*(max(.018,section[3])*m.cos(angle))+across*(max(.018,section[4])*m.sin(angle))
                w=bone(pos,i/(len(data)-1)) if tag=='param' else bone
                row.append(self.vert(pos,w))
            if rings:self.connect(rings[-1],row,mat)
            rings.append(row)
        if loop:self.connect(rings[-1],rings[0],mat)
        elif cap:
            self.poly(rings[0],mat)
            self.poly(rings[-1][::-1],mat)
        return rings
    def key(self,name,start,fn):
        for i in range(start,len(self.pts)):
            v=fn(self.pts[i].copy())
            if v is not None:self.shapes[name][i]=v
    def build(self,collection,rig=None,smooth_faces=True):
        me=bpy.data.meshes.new(self.name)
        me.from_pydata([world(v) for v in self.pts],[],self.faces)
        mnames=list(dict.fromkeys(self.assign))
        for key in mnames:me.materials.append(material(key))
        for f,key in zip(me.polygons,self.assign):
            f.material_index=mnames.index(key)
            f.use_smooth=smooth_faces
        bm=bmesh.new()
        bm.from_mesh(me)
        bmesh.ops.recalc_face_normals(bm,faces=list(bm.faces))
        bm.to_mesh(me)
        bm.free()
        me.update()
        obj=bpy.data.objects.new(self.name,me)
        collection.objects.link(obj)
        if self.shapes:
            obj.shape_key_add(name='Basis',from_mix=False)
            for name,changes in self.shapes.items():
                k=obj.shape_key_add(name=name,from_mix=False)
                for i,point in changes.items():k.data[i].co=world(point)
                k.value=0
        if rig:
            buckets=defaultdict(list)
            for i,weights in enumerate(self.skin):
                assert abs(sum(weights.values())-1)<.001,weights
                for key,w in weights.items():
                    if w>1.e-6:buckets[key,round(w,6)].append(i)
            for (name,w),ids in buckets.items():
                assert name in rig.pose.bones,name
                group=obj.vertex_groups.get(name) or obj.vertex_groups.new(name=name)
                group.add(ids,w,'REPLACE')
            mod=obj.modifiers.new("Iris • Skin",'ARMATURE')
            mod.object=rig
            mod.use_deform_preserve_volume=True
            obj.parent=rig
        return obj
