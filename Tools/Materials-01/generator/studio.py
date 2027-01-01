"""Run as a Blender background script to create the editable material study."""
import bpy, sys, json, math, time
import numpy as np
from mathutils import Vector
from pathlib import Path
root=Path(__file__).resolve().parents[1]
items=json.loads((root/'materials.json').read_text(encoding='utf-8'))['materials']
args=sys.argv[sys.argv.index('--')+1:] if '--' in sys.argv else []
quick='proof' in args
bpy.ops.wm.read_factory_settings(use_empty=True)
sc=bpy.context.scene
sc.render.engine='CYCLES'
sc.cycles.samples=6 if quick else 26
sc.cycles.max_bounces=5
sc.cycles.use_denoising=True
sc.cycles.sample_clamp_indirect=5
try:
    pref=bpy.context.preferences.addons['cycles'].preferences
    pref.compute_device_type='OPTIX'
    pref.get_devices()
    available=[d for d in pref.devices if d.type=='OPTIX']
    if available:
        for d in pref.devices: d.use=(d.type=='OPTIX')
        sc.cycles.device='GPU'
except Exception as err: print('Using CPU',err)
sc.render.resolution_percentage=100
sc.render.image_settings.file_format='PNG'
sc.render.image_settings.color_mode='RGB'
sc.render.resolution_x=1080 if quick else 2048
sc.render.resolution_y=1000 if quick else 1900
sc.world=bpy.data.worlds.new('Steel daylight')
sc.world.use_nodes=True
bg=sc.world.node_tree.nodes.get('Background')
bg.inputs[0].default_value=(.44,.55,.72,1)
bg.inputs[1].default_value=.22
sc.view_settings.view_transform='AgX'
sc.view_settings.look='AgX - Medium High Contrast'
sc.view_settings.exposure=-.14
bpy.context.preferences.filepaths.save_version=0

def plain(name,c,r=.45,m=0):
    material=bpy.data.materials.new(name)
    material.use_nodes=True
    shader=material.node_tree.nodes.get('Principled BSDF')
    shader.inputs['Base Color'].default_value=(*c,1)
    shader.inputs['Roughness'].default_value=r
    shader.inputs['Metallic'].default_value=m
    material.diffuse_color=(*c,1)
    return material
base=plain('Vulcanized rubber',(.013,.017,.023),.45,.06)
edge=plain('Titanium chamfer',(.08,.12,.16),.32,.84)
floor=plain('Basalt | seamless',(.009,.013,.021),.88,.09)

def shading(d):
    material=plain(d['name'],(.4,.4,.4))
    material.use_fake_user=True
    material['tile_width_mm']=d['width_mm']
    material['normal_convention']=d['normal']
    material['height_range_mm']=[d['height_min_mm'],d['height_max_mm']]
    nt=material.node_tree
    nodes=nt.nodes
    connect=nt.links.new
    shader=nodes.get('Principled BSDF')
    shader.location=(440,250)
    nodes.get('Material Output').location=(810,220)
    uv=nodes.new('ShaderNodeTexCoord')
    uv.location=(-1080,130)
    textures={}
    for i,role in enumerate(['basecolor','ao','roughness','metallic','normal','emission','height']):
        if role not in d['maps']: continue
        m=d['maps'][role]
        tex=nodes.new('ShaderNodeTexImage')
        tex.image=bpy.data.images.load(str(root/m['path']),check_existing=True)
        tex.image.colorspace_settings.name=m['color_space']
        tex.location=(-760,640-i*309)
        tex.label=role.title()+'  /  '+str(m['bits'])+' bit'
        tex.extension='REPEAT'
        connect(uv.outputs['UV'],tex.inputs['Vector'])
        textures[role]=tex
        if role in ('roughness','metallic','emission'):
            port={'roughness':'Roughness','metallic':'Metallic','emission':'Emission Color'}[role]
            connect(tex.outputs[0],shader.inputs[port])
    mult=nodes.new('ShaderNodeMixRGB')
    mult.blend_type='MULTIPLY'
    mult.location=(-125,445)
    mult.label='Micro-occlusion'
    mult.inputs[0].default_value=.48
    connect(textures['basecolor'].outputs[0],mult.inputs[1])
    connect(textures['ao'].outputs[0],mult.inputs[2])
    connect(mult.outputs[0],shader.inputs['Base Color'])
    norm=nodes.new('ShaderNodeNormalMap')
    norm.location=(-112,-375)
    norm.inputs['Strength'].default_value=.90 if d['id']!='solar-veil' else .84
    norm.space='TANGENT'
    connect(textures['normal'].outputs[0],norm.inputs['Color'])
    connect(norm.outputs[0],shader.inputs['Normal'])
    if 'emission' in textures:
        shader.inputs['Emission Strength'].default_value=d['emission_strength']
    if d['id']=='flight-weave':
        shader.inputs['Sheen Weight'].default_value=.19
        shader.inputs['Sheen Roughness'].default_value=.61
        shader.inputs['Sheen Tint'].default_value=(.85,.55,.42,1)
    # Optional displacement for real-scale subdivided geometry. Swatches use normal detail.
    disp=nodes.new('ShaderNodeDisplacement')
    disp.label='Optional | physical meters'
    disp.location=(-100,-1150)
    disp.inputs['Scale'].default_value=(d['height_max_mm']-d['height_min_mm'])*.001
    disp.inputs['Midlevel'].default_value=-d['height_min_mm']/(d['height_max_mm']-d['height_min_mm'])
    connect(textures['height'].outputs[0],disp.inputs['Height'])
    nodes.active=textures['basecolor']
    return material

def box(name,loc,dims,mat,r):
    bpy.ops.mesh.primitive_cube_add(size=1,location=loc)
    o=bpy.context.object
    o.name=name
    for v in o.data.vertices:
        for i,d in enumerate(dims): v.co[i]*=d
    o.data.materials.append(mat)
    if r:
        mod=o.modifiers.new('Edge radius','BEVEL')
        mod.width=r
        mod.segments=6
        mod.harden_normals=True
        o.modifiers.new('Planar normals','WEIGHTED_NORMAL')
    return o

def swatch(idx,x,y):
    d=items[idx]
    fabric=idx==3
    foil=idx==2
    soft=fabric or foil
    material=shading(d)
    # Rounded top with rolled edges, independent of the mapped micro relief.
    n=173 if soft else 125
    values=np.linspace(-1,1,n,dtype=np.float32)
    s,t=np.meshgrid(values,values)
    a=np.abs(s)
    b=np.abs(t)
    r=.18 if soft else .082
    j=np.maximum(0,a-1+r)
    k=np.maximum(0,b-1+r)
    p=np.sqrt(j*j+k*k)
    u=s-np.sign(s)*j*(1-r/np.maximum(p,r))
    v=t-np.sign(t)*k*(1-r/np.maximum(p,r))
    # Soften the inner tangency of the edge bevel.
    bevel=.187 if soft else .065
    w=np.sqrt(np.maximum(0,np.abs(u)-1+bevel)**2+np.maximum(0,np.abs(v)-1+bevel)**2)
    z=.285-bevel+np.sqrt(np.maximum(0,bevel**2-w*w))
    fall=np.maximum(0,(1-u**4)*(1-v**4))
    if fabric:
        z+=fall*(.095+.037*np.sin((u-v)*5+1.3)+.016*np.sin((u-v)*10+v*2)+.012*np.cos(8*u+6*v))
    if foil:
        z+=fall*(.065+.012*np.cos(u*6+v*4)+.015*np.sin(v*14-u*3)+.008*np.sin(v*21+u*14))
    if not soft:
        z+=.011*fall
    pts=np.stack((u,v,z),axis=2).reshape(-1,3).tolist()
    tiled=np.stack((s*.5+.5,t*.5+.5),axis=2).reshape(-1,2).tolist()
    faces=[]
    for j in range(n-1):
        for i in range(n-1):
            q=j*n+i
            faces.append((q,q+1,q+1+n,q+n))
    topcount=len(faces)
    perimeter=list(range(n-1))+list(range(n-1,n*n-n,n))+list(range(n*n-1,n*n-n,-1))+list(range(n*n-n,0,-n))
    for index in perimeter:
        px,py,pz=pts[index]
        pts.append([px*.998,py*.998,.084])
        tiled.append(tiled[index])
    for i,q in enumerate(perimeter):
        j=(i+1)%len(perimeter)
        faces.append((q,n*n+i,n*n+j,perimeter[j]))
    mesh=bpy.data.meshes.new(d['name']+' | rounded sample')
    mesh.from_pydata(pts,[],faces)
    uv=mesh.uv_layers.new(name='Surface')
    for index,poly in enumerate(mesh.polygons):
        poly.use_smooth=True
        if index>=topcount: poly.material_index=1
        for idxuv in poly.loop_indices: uv.data[idxuv].uv=tiled[mesh.loops[idxuv].vertex_index]
    obj=bpy.data.objects.new(d['name'],mesh)
    obj.location=(x,y,0)
    sc.collection.objects.link(obj)
    obj.data.materials.append(material)
    obj.data.materials.append(edge if not soft else base)
    for name,half,size,level,col,bevel in [('Carrier',.979,.14,.07,base,.047),('Lip',.986,.052,.091,edge,.025)]:
        if soft: half-=.045
        box(d['name']+' | '+name,(x,y,level),(half*2,half*2,size),col,bevel)
    return obj
def aim(o,p):
    o.rotation_euler=(Vector(p)-o.location).to_track_quat('-Z','Y').to_euler()
def light(name,pos,at,power,color,height,width,shape='RECTANGLE'):
    bpy.ops.object.light_add(type='AREA',location=pos)
    o=bpy.context.object
    o.name=name
    o.data.energy=power
    o.data.color=color
    o.data.shape=shape
    o.data.size=width
    if shape=='RECTANGLE': o.data.size_y=height
    aim(o,at)
    return o

box('Sweep',(0,0,-.08),(150,150,.157),floor,0)
objs=[swatch(i,x,y) for i,(x,y) in enumerate([(-1.11,1.11),(1.11,1.11),(-1.11,-1.11),(1.11,-1.11)])]
light('Key | warm',(-3.45,-1.85,5.8),(0,0,0),374,(1,.9,.78),1.68,3.1)
light('Rim | polar',(-1.65,4.8,2.7),(0,0,0),435,(.70,.86,1),.63,4.3)
light('Fill | cool',(4.7,-.65,3.1),(0,0,.1),194,(.79,.88,1),4.2,1.56)
light('Glancing stripe',(-4.8,.5,1.07),(0,0,.08),105,(.96,.85,.70),4.2,.44)
bpy.ops.object.camera_add(location=(1.95,-4.12,12.8))
cam=bpy.context.object
cam.name='Studio'
sc.camera=cam
cam.data.type='ORTHO'
cam.data.ortho_scale=5.36
aim(cam,(0,0,.12))
# Set screen horizontal to the projection of the table X axis with a small roll.
cam.rotation_euler.rotate_axis('Z',-.351)
cam.data.clip_end=200
sc.render.filepath='//previews/Studio.png'
for area in bpy.context.screen.areas:
    if area.type=='VIEW_3D':
        sp=area.spaces.active
        sp.region_3d.view_perspective='CAMERA'
        sp.region_3d.view_camera_zoom=7
        sp.overlay.show_overlays=False
        sp.shading.type='MATERIAL'
        sp.shading.use_scene_lights=True
        sp.shading.use_scene_world=True
bpy.ops.object.select_all(action='DESELECT')
bpy.context.view_layer.objects.active=objs[0]
if not quick:
    for im in bpy.data.images:
        if im.source=='FILE':
            im.filepath='//'+Path(im.filepath).relative_to(root).as_posix()
    bpy.ops.wm.save_as_mainfile(filepath=str(root/'Studio.blend'),compress=True,relative_remap=False)
    bpy.ops.wm.open_mainfile(filepath=str(root/'Studio.blend'))
    sc=bpy.context.scene
    cam=sc.camera
    for im in bpy.data.images:
        if im.source=='FILE':
            assert Path(bpy.path.abspath(im.filepath)).is_file(),im.filepath
sc.render.filepath=str(root/('artifacts/proof.png' if quick else 'previews/Studio.png'))
bpy.ops.render.render(write_still=True)

if not quick:
    sc.render.resolution_x=1440
    sc.render.resolution_y=960
    sc.cycles.samples=16
    # Close-ups change the angle of incidence to show the weave and micro scratches.
    for idx,(x,y,z,offset,frame) in enumerate([
        (-.94,1.06,.29,(.92,-1.86,2.64),1.48),
        (.78,1.19,.29,(-1.15,-1.22,1.7),1.08),
        (-1.4,-.855,.35,(1.09,-1.69,2.01),1.1),
        (1.19,-1.14,.38,(1.2,-1.91,2.06),.69)]):
        cam.location=Vector((x,y,z))+Vector(offset)
        aim(cam,(x,y,z))
        cam.data.ortho_scale=frame
        sc.render.filepath=str(root/'previews'/(items[idx]['id']+'.png'))
        bpy.ops.render.render(write_still=True)
