"""Violeta uniform fitting. Coordinates are calibrated against one Studio PNG."""
from math import cos, sin, pi, tau
import bpy
from geometry import V, author, palette, interpolate_at, unit
from sunburst_source import source, EXPECTED

def ponytail(o,rng):
    """Loose, side-swept ponytail with a tie behind the left silhouette."""
    from hair import lock
    o.ball((465,121,69),(42,32,29),'hair shadow',N=24)
    o.ball((442,125,73),(21,24,23),'silk',N=24)
    for i in range(16):
        a=tau*i/16
        x,z=sin(a),cos(a)
        lag=rng.uniform(-25,23)
        drift=rng.uniform(-18,22)
        guide=[(452+9*x,124,72+9*z,8,7),
               (411+21*x,110+z*9,96+24*z,15,11),
               (374+29*x,151+z*12,110+30*z,16,11),
               (365+34*x,224+lag*.23,118+30*z,18,10),
               (339+38*x,284+lag*.43,130+31*z,19,10),
               (313+35*x,338+lag*.65,147+25*z,17,9),
               (322+37*x+drift,402+lag,152+24*z,12,7),
               (315+42*x+drift,444+lag+23*z,144+16*z,6,3),
               (286+41*x+drift,444+lag+42*z,135+12*z,.2,.1)]
        lock(o,guide,['hair','hair side','hair','hair light','hair'][i%5],
             'radial',i%2==0,True)
    for k in [-1,1]:
        o.tube([(442,116,74,.55),(404+24*k,113,108,1.05),(365+42*k,190,116,1.3),
                (325+41*k,301,131,1.45),(315+45*k,349,132,1.1),(326+47*k,396,127,.25)],
                'hair side',N=6,steps=6)

def prepare(spec,hair):
    hair.REFERENCE_TAIL=ponytail
    palette.update({'teal':'45394d','navy':'403647','gold':'682c72'})
    if spec['hair'].lower()=='#d7dae3':
        palette.update({'hair':'dcd5e0','hair side':'bab2c1','hair dark':'89808f',
                        'hair shadow':'9e94a6','hair light':'eee8f0','hair edge':'73667e',
                        'hair glint':'fffaff','brow':'857989'})
    if spec['skin'].lower()=='#f9c8ab':
        palette.update({'skin':'ffdec9','skin shade':'eab5a1','blush':'f7b4b0',
                        'cheek outer':'ffdbc5','cheek mid':'ffd8c3','cheek warm':'ffd0bb'})

def jacket(p):
    # Map a bounded part of the left breast panel without crossing the lapel
    # or re-projecting the sleeve. The lower piping and fasteners are geometry.
    x,y,z=p
    return (max(578,min(629,603+(x-581)*1.24)),max(391,min(448,420+(y-428)*1.15)))

def sleeve_points(mesh,side):
    # Each row of the sleeve loft has 36 vertices. Avoid touching hand pixels.
    # Map the front two quarters inside the inked sleeve contour.
    guide=[(338,649,326,5),(377,648,365,14),(427,650,421,12),
           (490,649,476,15),(551,655,528,21),(585,662,562,25),
           (630,670,608,23),(682,691,678,26),(735,700,732,21)]
    points=[]
    for i,v in enumerate(mesh.vertices):
        x,h,z=author(v.co)
        mid,y,width=interpolate_at(guide,h)
        t=sin(tau*(i%36)/36)
        if side<0:
            mid=1022-mid
        points.append((mid+width*t*side,y))
    return points

def skirt_points(mesh):
    # Mirror one front-facing fabric panel around the circumference. Each
    # vertex retains its UV through folding, crouching and changing stride.
    import plaid
    grid=plaid._ref_grid()
    coords=[]
    for i,v in enumerate(mesh.vertices):
        x,h,z=author(v.co)
        t=grid[i%len(grid)][0]
        theta=(t-.91)*tau/plaid._PANELS
        # A triangular wave distributes the weave evenly around the sides.
        across=1-abs(((t-.91+4)%16)-8)/4
        height=unit((h-666-9*cos(theta)**2*unit((h-684)/245))/(plaid._REF_HEM-666))
        y=714+height*(233-12*across*across)
        coords.append((506+(136+57*height)*across,y))
    return coords

def apply(scene,objects):
    image=bpy.data.images.load(str(source()))
    assert tuple(image.size)==(2048,3072)
    image.pack()
    image.filepath='//'+source().name
    scene['Sunburst PNG SHA256']=EXPECTED
    mat=bpy.data.materials.new('Sunburst / Uniform')
    mat.use_nodes=True
    mat.diffuse_color=(1,1,1,1)
    tree=mat.node_tree
    base=tree.nodes.get('Principled BSDF')
    base.inputs['Roughness'].default_value=.84
    tex=tree.nodes.new('ShaderNodeTexImage')
    tex.image=image
    tex.name='Original Sunburst PNG'
    tex.location=(-410,330)
    tree.links.new(tex.outputs['Color'],base.inputs['Base Color'])
    for ob in objects:
        me=ob.data
        if ob.name.startswith('07 '):
            mapping=[jacket(author(v.co)) for v in me.vertices]
            def include(f,name):
                x,y,z=author(f.center)
                return name=='teal' and 559<x<602 and 400<y<454 and z<0
        elif ob.name.startswith('08 '):
            mapping=sleeve_points(me,1 if ob.name.endswith('.L') else -1)
            def include(f,name):
                x,h,z=author(f.center)
                return name=='teal' and h>361 and len(f.vertices)==4
        elif ob.name.startswith('09 '):
            mapping=skirt_points(me)
            def include(f,name):return name.startswith('plaid ')
        else:
            continue
        layer=me.uv_layers.new(name='Sunburst')
        original=[m.name.split(' / ')[-1] for m in me.materials]
        slot=len(me.materials)
        me.materials.append(mat)
        count=0
        for f in me.polygons:
            if not include(f,original[f.material_index]):continue
            f.material_index=slot
            count+=1
            for i in f.loop_indices:
                u,v=mapping[me.loops[i].vertex_index]
                layer.data[i].uv=(u/1024,1-v/1536)
        me.update()
        print('Sunburst UV',ob.name,count,flush=True)
        if count==0:raise ValueError('Unmapped uniform mesh '+ob.name)

def cel():
    # Retain the same image in the saved native file. The source has drawn
    # shadows, so use emission for the ink pass rather than lighting twice.
    tree=bpy.data.materials['Sunburst / Uniform'].node_tree
    emission=tree.nodes.new('ShaderNodeEmission')
    tree.links.new(tree.nodes['Original Sunburst PNG'].outputs['Color'],emission.inputs['Color'])
    tree.links.new(emission.outputs[0],tree.nodes.get('Material Output').inputs['Surface'])
