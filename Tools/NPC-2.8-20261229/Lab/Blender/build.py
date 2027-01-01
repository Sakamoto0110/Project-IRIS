"""Build a packed, planar, native Blender puppet from the local Iris atlas."""
import json
import math
from pathlib import Path

import bpy
from mathutils import Vector

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
ART = ROOT / "artifacts"
OUT = ART / "Blender"
SPRITES = ART / "fragments"
FACE = ART / "face" / "overlays"
HAND = ART / "hands"
ATLAS = json.loads((SPRITES / "atlas.json").read_text(encoding="utf-8-sig"))
HANDS = json.loads((HAND / "manifest.json").read_text(encoding="utf-8-sig"))
PARTS = ATLAS["parts"]
STAGE = ROOT / "upscaled" / "Stage.png"
WIDTH, HEIGHT = ATLAS["stage"]
UNIT = .01
SIDES = ("R", "L")
EXPRESSIONS = ("neutral", "smile", "happy", "laughing", "wink", "curious", "shy",
               "smug", "skeptical", "determined", "angry", "sad", "worried",
               "startled", "sleepy", "blink")
VISEMES = ("rest", "A", "E", "I", "O", "U", "F", "L", "M")
PRESETS = ["original"] + list(dict.fromkeys(p["preset"] for p in HANDS["assets"]))
TAIL = [(602, 711), (660, 723), (711, 676), (718, 619), (709, 566), (731, 524), (768, 509)]
BLUE = (.17, .80, 1.0)
GOLD = (1.0, .63, .15)
GREEN = (.22, 1.0, .62)
PURPLE = (.94, .39, 1.0)
PEACH = (1.0, .43, .25)
SCENE = bpy.context.scene
RIG = None
POINTERS = {}
BONE_GROUPS = {}
STYLES = {}
CHAINS = []
WIDGETS = {}
IMAGES = {}


def world(p):
    return Vector(((p[0] - WIDTH / 2) * UNIT, (HEIGHT / 2 - p[1]) * UNIT, 0))


def origin(name):
    return tuple(PARTS[name]["origin"])


def side(base, s):
    return f"{base}.{s}"


def bone_group(name):
    if name not in BONE_GROUPS:
        BONE_GROUPS[name] = RIG.data.collections.new(name)
    return BONE_GROUPS[name]


def bone(name, a, b=None, parent=None, *, group="01  Body", color=GREEN,
         shape="ring", translate=False, rotate=True, inherit=True, connected=False):
    edit = RIG.data.edit_bones.new(name)
    edit.head = world(a)
    edit.tail = world(b or (a[0], a[1]-36))
    edit.align_roll(Vector((0, 0, 1)))
    if parent:
        edit.parent = RIG.data.edit_bones[parent]
        edit.use_connect = connected
    edit.use_inherit_rotation = inherit
    edit.inherit_scale = 'NONE'
    edit.use_deform = True
    bone_group(group).assign(edit)
    POINTERS[name] = a
    STYLES[name] = (group, shape, color, translate, rotate)
    return name


def make_chain(s, kind, start, middle, end, anchor, pole_dx):
    arm = kind == "arm"
    prefix = "Wrist" if arm else "Ankle"
    group = "02  Arms and hands" if arm else "03  Legs and feet"
    col = BLUE if s == "R" else GOLD
    target = bone(side(prefix, s), end, parent="Root", group=group, color=col,
                  shape="target", translate=True)
    pole = bone(side("Elbow" if arm else "Knee", s), (middle[0]+pole_dx, middle[1]+(35 if arm else 0)),
                parent="Root", group=group, color=PEACH, shape="pole",
                translate=True, rotate=False)
    defs = ["Upper", "Forearm", "Hand"] if arm else ["Thigh", "Shin", "Foot"]
    parent = anchor
    for i, (a,b) in enumerate(zip([start,middle],[middle,end])):
        parent = bone(side("DEF-"+defs[i],s), a, b, parent=parent, group="90  Mechanism",
                      shape=None, rotate=False, inherit=False, connected=i==1)
    bone(side("DEF-"+defs[2],s), end, parent=parent, group="90  Mechanism",
         shape=None, rotate=False, inherit=False, connected=True)
    CHAINS.append((s,anchor,target,pole,start,middle,end,defs))


def armature():
    global RIG
    ad = bpy.data.armatures.new("Iris | pose controls")
    RIG = bpy.data.objects.new("Iris • A09",ad)
    GROUPS["rig"].objects.link(RIG)
    RIG.show_in_front = True
    ad.display_type = 'STICK'
    ad.show_names = False
    bpy.context.view_layer.objects.active = RIG
    RIG.select_set(True)
    bpy.ops.object.mode_set(mode="EDIT")
    bone("Root",(507,1485),shape="root",translate=True)
    bone("Hips",origin("hips"),parent="Root",shape="hips",translate=True)
    bone("Torso",origin("top"),parent="Hips",shape="chest")
    bone("Head",origin("hairFace"),parent="Torso",shape="head",color=PURPLE)
    for s in SIDES:
        suffix = 1 if s=="R" else -1
        col=BLUE if s=="R" else GOLD
        shoulder, elbow, wrist = [origin(n+s) for n in ("upper","fore","hand")]
        hip, knee, ankle = [origin(n+s) for n in ("thigh","shin","foot")]
        shoulder_ctrl=bone(side("Shoulder",s),shoulder,parent="Torso",
                           group="02  Arms and hands", color=col, shape="shoulder",
                           translate=True, rotate=False)
        make_chain(s,"arm",shoulder,elbow,wrist,shoulder_ctrl,suffix*66)
        bone(side("Sleeve",s),origin("sleeve"+s), parent=side("DEF-Upper",s),
             group="02  Arms and hands",color=col,shape="sleeve")
        bone(side("Ear",s),origin("ear"+s),parent="Head",group="04  Ears and tail",
             color=PURPLE,shape="ear")
        leg_anchor=bone(side("MCH-Hip",s),hip,parent="Hips",group="90  Mechanism",
                        shape=None,rotate=False)
        make_chain(s,"leg",hip,knee,ankle,leg_anchor,suffix*43)
    parent="Hips"
    for j,(a,b) in enumerate(zip(TAIL,TAIL[1:])):
        parent=bone(f"Tail.{j+1:02d}",a,b,parent=parent,group="04  Ears and tail",
                    color=PURPLE,shape={0:"tailRoot",1:"tailBend"}.get(j,"tail"),connected=j>0)
    bpy.ops.object.mode_set(mode="OBJECT")
    BONE_GROUPS["90  Mechanism"].is_visible=False
    for name,(group,shape,col,move,rot) in STYLES.items():
        pb=RIG.pose.bones[name]
        pb.rotation_mode="XYZ"
        pb.lock_location=(not move,not move,True)
        pb.lock_rotation=(True,True,not rot)
        pb.lock_rotation_w=True
        pb.lock_scale=(True,True,True)
        pb.bone.hide_select = not shape
        if shape:
            pb.custom_shape=widget(shape)
            pb.use_custom_shape_bone_size=False
            pb.custom_shape_wire_width=2.4 if shape in ("root","target") else 1.75
            pb.bone.color.palette='CUSTOM'
            pb.bone.color.custom.normal=col
            pb.bone.color.custom.select=(1.,.90,.32)
            pb.bone.color.custom.active=(1.,1.,1.)
            pb.color.palette='CUSTOM'
            pb.color.custom.normal=col
            pb.color.custom.select=(1.,.90,.32)
            pb.color.custom.active=(1.,1.,1.)
    for data in CHAINS:
        solve(*data)
    make_properties()


def ellipse(rx,ry,x=0,y=0,n=48):
    return [(x+rx*math.cos(math.tau*i/n),y+ry*math.sin(math.tau*i/n)) for i in range(n+1)]


def widget(name):
    if name in WIDGETS:
        return WIDGETS[name]
    outlines = {
        "root": [[(-75,0),(-52,19),(-52,10),(52,10),(52,19),(75,0),(52,-19),
                  (52,-10),(-52,-10),(-52,-19),(-75,0)],[(0,-19),(0,19)]],
        "hips": [ellipse(75,24),[(-84,0),(-75,0)],[(75,0),(84,0)]],
        "chest": [[(-61,122),(-79,176),(-64,191),(64,191),(79,176),
                   (61,122),(-61,122)],[(0,122),(0,105)]],
        "head": [ellipse(142,132,0,99),[(-14,-33),(0,-45),(14,-33)]],
        "target": [ellipse(28,28),[(-8,-27),(0,-42),(8,-27)],
                   [(-38,0),(-24,0)],[(24,0),(38,0)],[(0,24),(0,38)]],
        "pole": [[(-14,0),(0,18),(14,0),(0,-18),(-14,0)],[(0,-5),(0,5)],[(-5,0),(5,0)]],
        "shoulder": [[(-18,-14),(18,-14),(18,14),(-18,14),(-18,-14)]],
        "sleeve": [[(-17,-54),(-22,-67),(0,-77),(22,-67),(17,-54),(-17,-54)]],
        "ear": [[(-23,-9),(0,32),(23,-9),(-23,-9)]],
        "tailRoot": [ellipse(12,12,0,11),[(0,23),(0,29)]],
        "tailBend": [ellipse(12,12,0,25),[(0,1),(0,13)]],
        "tail": [ellipse(13,13),[(0,13),(0,21)]]
    }[name]
    verts=[];edges=[]
    for line in outlines:
        offset=len(verts)
        verts.extend((x*UNIT,y*UNIT,0) for x,y in line)
        edges.extend((offset+k,offset+k+1) for k in range(len(line)-1))
    mesh=bpy.data.meshes.new("WGT-"+name)
    mesh.from_pydata(verts,edges,[])
    ob=bpy.data.objects.new(mesh.name,mesh)
    GROUPS["shapes"].objects.link(ob)
    ob.hide_render=True
    WIDGETS[name]=ob
    return ob


def driver(owner,path,expression,variables,index=-1):
    fc=owner.driver_add(path,index)
    d=fc.driver
    d.type="SCRIPTED"
    for key,info in variables.items():
        v=d.variables.new()
        v.name=key
        kind,bone_name,value=info
        v.type=kind
        t=v.targets[0]
        t.id=RIG
        if kind=="TRANSFORMS":
            t.bone_target=bone_name
            t.transform_type=value
            t.transform_space="WORLD_SPACE"
        elif kind in {"LOC_DIFF","ROTATION_DIFF"}:
            t.bone_target=bone_name
            v.targets[1].id=RIG
            v.targets[1].bone_target=value
        elif kind=="SINGLE_PROP":
            t.data_path=RIG.pose.bones[bone_name].path_from_id()+'["'+value+'"]'
    d.expression=expression
    if not d.is_simple_expression:
        raise RuntimeError("Unsupported driver expression "+expression)
    return fc


def solve(s,anchor,target,pole,start,middle,end,defs):
    """Exact two-link IK on the stage, using only built-in simple expressions."""
    a=(world(middle)-world(start)).length
    b=(world(end)-world(middle)).length
    params={"d":("LOC_DIFF",anchor,target)}
    for key,ob in (("s",anchor),("t",target),("p",pole)):
        for axis in "xy":
            params[key+axis]=("TRANSFORMS",ob,"LOC_"+axis.upper())
    sign="(1 if (tx-sx)*(py-sy)>(ty-sy)*(px-sx) else -1)"
    for j,(src,dst,l1,l2,op) in enumerate(((start,middle,a,b,"+"),(middle,end,b,a,"-"))):
        dv=world(dst)-world(src)
        rest=math.atan2(dv.y,dv.x)
        cosine=f"(d*d+({l1*l1-l2*l2:.12g}))/({2*l1:.12g}*max(d,0.000001))"
        expr=f"atan2(ty-sy,tx-sx){op}{sign}*acos(max(-1,min(1,{cosine})))-({rest:.12g})"
        driver(RIG.pose.bones[side("DEF-"+defs[j],s)],"rotation_euler",expr,params,2)
    follow=RIG.pose.bones[side("DEF-"+defs[2],s)].constraints.new("COPY_ROTATION")
    follow.name="Follow target orientation"
    follow.target=RIG
    follow.subtarget=target
    follow.target_space='WORLD'
    follow.owner_space='WORLD'


def prop(bone_name,key,value,options=None,description=""):
    owner=RIG.pose.bones[bone_name]
    owner[key]=value
    ui=owner.id_properties_ui(key)
    if options:
        text=" · ".join(f"{i} {n}" for i,n in enumerate(options))
        ui.update(default=value,min=0,max=len(options)-1,description=text)
    else:
        ui.update(default=value,description=description)
    owner.property_overridable_library_set('["'+key+'"]',True)


def make_properties():
    prop("Root","Backdrop",False,description="Render the packed environment when available.")
    prop("Head","Expression",0,EXPRESSIONS)
    prop("Head","Speech",0,VISEMES)
    for s in SIDES:
        prop("Head","Blink."+s,False,description="Close this eye independently of the expression.")
    for s in SIDES:
        p=side("Wrist",s)
        prop(p,"Pose",0,PRESETS)
        prop(p,"Palm",False,description="Show the palm in hand poses 1–12.")
        prop(p,"Front",False,description="Bring the forearm and hand in front of the body.")

GROUPS = {}
MATERIALS = {}


def scene_setup():
    bpy.ops.wm.read_factory_settings(use_empty=True)
    global SCENE
    SCENE=bpy.context.scene
    SCENE.name="Iris · 2.8"
    SCENE.unit_settings.system='NONE'
    for key,title in [("rig","01  Pose controls"),("body","02  A09 body"),("hands","03  Hand library"),
                      ("face","04  Facial expressions"),("scene","05  Stage"),("shapes","90  Widgets")]:
        group=bpy.data.collections.new(title)
        SCENE.collection.children.link(group)
        if key!="rig":
            group.hide_select=True
        if key=="shapes":
            group.hide_render=True
            group.hide_viewport=True
        GROUPS[key]=group
    cam=bpy.data.cameras.new("Portrait • orthographic")
    cam.type='ORTHO'
    cam.ortho_scale=HEIGHT*UNIT
    cam.clip_start=.1;cam.clip_end=100
    cam.passepartout_alpha=.82
    camera=bpy.data.objects.new("A09 camera",cam)
    camera.location=(0,0,30)
    GROUPS["scene"].objects.link(camera)
    SCENE.camera=camera
    SCENE.render.engine='BLENDER_EEVEE'
    SCENE.eevee.taa_render_samples=16
    SCENE.render.filter_size=.88
    SCENE.eevee.taa_samples=8
    SCENE.eevee.use_shadows=False
    SCENE.eevee.use_raytracing=False
    SCENE.render.use_motion_blur=False
    SCENE.render.film_transparent=True
    SCENE.render.image_settings.file_format="PNG"
    SCENE.render.image_settings.color_mode='RGBA'
    SCENE.render.image_settings.color_depth='8'
    SCENE.render.resolution_x=WIDTH*2
    SCENE.render.resolution_y=HEIGHT*2
    SCENE.render.resolution_percentage=100
    SCENE.render.fps=24
    SCENE.render.dither_intensity=0
    SCENE.render.filepath="//renders/Iris_"
    SCENE.view_settings.view_transform='Standard'
    SCENE.view_settings.look='None'
    SCENE.view_settings.exposure=0
    SCENE.view_settings.gamma=1
    SCENE.world=bpy.data.worlds.new("Stage preview")
    SCENE.world.color=(.035,.052,.065)
    SCENE.frame_start=1
    SCENE.frame_end=120
    bpy.context.preferences.filepaths.save_version=0


def material(src,expected):
    if src in MATERIALS:
        return MATERIALS[src]
    image=bpy.data.images.load(str(src),check_existing=False)
    if tuple(image.size)!=expected:
        raise ValueError(f"{src.name} resolution {tuple(image.size)} ≠ {expected}")
    image.alpha_mode='STRAIGHT'
    image.colorspace_settings.name="sRGB"
    image.pack()
    image.filepath="//packed/"+src.name
    IMAGES[src]=image
    mat=bpy.data.materials.new("Ink • "+src.stem)
    mat.surface_render_method='BLENDED'
    mat.use_transparency_overlap=False
    mat.use_backface_culling=False
    mat.use_transparent_shadow=False
    tree=mat.node_tree
    tree.nodes.clear()
    def node(kind,x,y):
        n=tree.nodes.new(kind)
        n.location=(x,y)
        return n
    img=node("ShaderNodeTexImage",-580,80)
    img.image=image
    img.extension='CLIP'
    img.interpolation='Closest'
    img.label=src.name
    em=node("ShaderNodeEmission",-200,80)
    transparent=node("ShaderNodeBsdfTransparent",-200,230)
    blend=node("ShaderNodeMixShader",40,110)
    out=node("ShaderNodeOutputMaterial",260,110)
    tree.links.new(img.outputs["Color"],em.inputs["Color"])
    tree.links.new(img.outputs["Alpha"],blend.inputs[0])
    tree.links.new(transparent.outputs[0],blend.inputs[1])
    tree.links.new(em.outputs[0],blend.inputs[2])
    tree.links.new(blend.outputs[0],out.inputs["Surface"])
    MATERIALS[src]=mat
    return mat


def tail_weights(x,y):
    # Project each vertex onto the rest curve and blend across adjacent bends.
    best=(float('inf'),0)
    for i,(a,b) in enumerate(zip(TAIL,TAIL[1:])):
        vx=b[0]-a[0];vy=b[1]-a[1]
        t=max(0,min(1,((x-a[0])*vx+(y-a[1])*vy)/(vx*vx+vy*vy)))
        d=(x-a[0]-vx*t)**2+(y-a[1]-vy*t)**2
        best=min(best,(d,i+t))
    p=max(0,min(len(TAIL)-2,best[1]-.5))
    j=int(p)
    t=p-j
    w=t*t*(3-2*t)
    weights={f"Tail.{j+1:02d}":1-w}
    if w>0:
        weights[f"Tail.{j+2:02d}"]=w
    return weights



def smooth(a,b,x):
    t=min(1,max(0,(x-a)/(b-a)))
    return t*t*(3-2*t)


def shirt_weights(x,y):
    # Carry the shirt seam part way around the shoulder as the sleeve turns.
    s='R' if x<506 else 'L'
    amount=.84*smooth(67,117,abs(x-506))*(1-smooth(8,89,abs(y-360)))
    return {"Torso":1-amount,side("DEF-Upper",s):amount}


def thigh_weights(s):
    def weights(x,y):
        amount=smooth(708,835,y)
        return {"Hips":1-amount,side("DEF-Thigh",s):amount}
    return weights


def contour(key,x,y):
    """Round the terminal edge of each source strip in mesh space."""
    s=key[-1]
    def round_end(joint,k,radius):
        cx,cy=origin(joint+s)
        t=max(0,(y-cy)*k/radius)
        return cx+(x-cx)*math.sqrt(max(.001,1-min(1,t*t)))
    if key.startswith("upper"):
        x=round_end("fore",1,19)
    elif key.startswith("fore"):
        x=round_end("fore",-1,19)
        x=round_end("hand",1,12)
    elif key.startswith("shin"):
        x=round_end("shin",-1,29)
        x=round_end("foot",1,20)
    elif key.startswith("thigh"):
        x=round_end("shin",1,29)
    return x,y


def solid(name,rgb):
    if name in MATERIALS:
        return MATERIALS[name]
    mat=bpy.data.materials.new("Seam • "+name)
    mat.surface_render_method='BLENDED'
    tree=mat.node_tree
    tree.nodes.clear()
    shader=tree.nodes.new("ShaderNodeEmission")
    shader.inputs["Color"].default_value=tuple(((c/255+.055)/1.055)**2.4 for c in rgb)+(1.,)
    shader.location=(-250,0)
    out=tree.nodes.new("ShaderNodeOutputMaterial")
    tree.links.new(shader.outputs[0],out.inputs[0])
    MATERIALS[name]=mat
    return mat


def joint(s,part,bind,z,rad,rgb,outline,label):
    cx,cy=origin(part+s)
    count=56
    rings=([rad-.95,rad] if outline else [rad])
    verts=[tuple(world((cx+radius*math.cos(i*math.tau/count),cy-radius*math.sin(i*math.tau/count))))
           for radius in rings for i in range(count)]
    faces=[tuple(range(count))]
    if outline:
        for i in range(count):
            j=(i+1)%count
            faces.append((i,count+i,count+j,j))
    mesh=bpy.data.meshes.new("Joint • "+label+"."+s)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    mesh.materials.append(solid(label,rgb))
    if outline:
        mesh.materials.append(solid(label+" • line",outline))
        for p in list(mesh.polygons)[1:]:
            p.material_index=1
    obj=bpy.data.objects.new(mesh.name,mesh)
    GROUPS["body"].objects.link(obj)
    obj.location.z=z
    obj.hide_select=True
    obj.visible_shadow=False
    vg=obj.vertex_groups.new(name=side(bind,s))
    vg.add(list(range(len(verts))),1,'REPLACE')
    obj.modifiers.new("Iris | deform","ARMATURE").object=RIG
    return obj

def sprite(name,src,rect,depth,binding=None,bucket="body",scale=2,weights=None,part="",uv_box=(0,0,1,1)):
    x,y,w,h=rect
    nx,ny=(32,42) if weights else (1,1)
    if part.startswith(("upper","fore","shin","thigh")):
        nx,ny=14,max(36,int(h/3))
    verts=[];faces=[];coords=[];weighted=[];rounded=[]
    u0,v0,u1,v1=uv_box
    for j in range(ny+1):
        for i in range(nx+1):
            px=x+w*i/nx;py=y+h*j/ny
            verts.append(tuple(world((px,py))))
            if part.startswith(("upper","fore","shin","thigh")):
                rounded.append(world(contour(part,px,py)))
            coords.append((u0+(u1-u0)*i/nx,v1-(v1-v0)*j/ny))
            if weights:
                weighted.append(weights(px,py))
            if not (i and j):
                continue
            q=j*(nx+1)+i
            faces.append((q-nx-2,q-1,q,q-nx-1))
    mesh=bpy.data.meshes.new(name)
    mesh.from_pydata(verts,[],faces)
    mesh.update()
    uv=mesh.uv_layers.new(name="A09")
    for loop in mesh.loops:
        uv.uv[loop.index].vector=coords[loop.vertex_index]
    ob=bpy.data.objects.new(name,mesh)
    GROUPS[bucket].objects.link(ob)
    ob.location.z=depth
    ob.hide_select=True
    ob.visible_shadow=False
    ob["A09_Rect"]=list(rect)
    if rounded:
        # A native corrective shape key preserves the neutral cut line. It
        # rounds only bent joints and survives reopening without scripts.
        ob.shape_key_add(name="A09",from_mix=False)
        key=ob.shape_key_add(name="Bend • round end",from_mix=False)
        for v,co in zip(key.data,rounded):
            v.co=co
        s=part[-1]
        a,b=("Upper","Forearm") if part.startswith(("upper","fore")) else ("Thigh","Shin")
        amount="(bend-0.16)/0.67" if a=="Upper" else "(bend-0.06)/0.16"
        driver(key,"value","max(0,min(1,"+amount+"))",
               {"bend":("ROTATION_DIFF",side("DEF-"+a,s),side("DEF-"+b,s))})
    if binding and not weights:
        ob["Attachment"]=binding
        vg=ob.vertex_groups.new(name=binding)
        vg.add(list(range(len(verts))),1,"REPLACE")
    elif weights:
        vertex_groups={}
        for i,items in enumerate(weighted):
            for key,amount in items.items():
                if key not in vertex_groups:
                    vertex_groups[key]=ob.vertex_groups.new(name=key)
                vertex_groups[key].add([i],amount,"REPLACE")
    if binding or weights:
        mod=ob.modifiers.new("Iris | deform","ARMATURE")
        mod.object=RIG
        mod.use_vertex_groups=True
        mod.use_bone_envelopes=False
        mod.use_deform_preserve_volume=False
    mesh.materials.append(material(src,(round(w*scale),round(h*scale))))
    return ob


def custom(name,key):
    return ("SINGLE_PROP",name,key)


def visibility(ob,expr,variables):
    driver(ob,"hide_render",expr,variables)
    driver(ob,"hide_viewport",expr,variables)


def fore_depth(ob,s):
    z=ob.location.z
    driver(ob,"location",f"{z:.5f} + (0.55 if front else 0)",
           {"front":custom(side("Wrist",s),"Front")},2)



def contact_shadow(s,label,rx,ry,baseline,strength,depth):
    """A contact ellipse follows each shoe only when the room is enabled."""
    mat=bpy.data.materials.new("Contact • "+label+"."+s)
    mat.surface_render_method="BLENDED"
    mat.use_transparent_shadow=False
    tree=mat.node_tree
    tree.nodes.clear()
    def node(kind,x,y):
        n=tree.nodes.new(kind)
        n.location=(x,y)
        return n
    uv=node("ShaderNodeTexCoord",-940,130)
    dist=node("ShaderNodeVectorMath",-745,130)
    dist.operation='DISTANCE'
    dist.inputs[1].default_value=(.5,.5,0)
    tree.links.new(uv.outputs["UV"],dist.inputs[0])
    fade=node("ShaderNodeMapRange",-535,130)
    fade.interpolation_type='SMOOTHSTEP'
    fade.inputs[1].default_value=0
    fade.inputs[2].default_value=.5
    fade.inputs[3].default_value=1
    fade.inputs[4].default_value=0
    tree.links.new(dist.outputs["Value"],fade.inputs[0])
    opacity=node("ShaderNodeMath",-300,130)
    opacity.operation="MULTIPLY"
    tree.links.new(fade.outputs[0],opacity.inputs[0])
    foot=side("DEF-Foot",s)
    variables={"height":("TRANSFORMS",foot,"LOC_Y"),"angle":("TRANSFORMS",foot,"ROT_Z")}
    expression=f"{strength}*max(0,min(1,1-(height+5.68+1.21*(1-cos(angle)))*1.45))"
    driver(opacity.inputs[1],"default_value",expression,variables)
    transparent=node("ShaderNodeBsdfTransparent",-70,-25)
    color=node("ShaderNodeEmission",-70,-155)
    color.inputs["Color"].default_value=(.14,.068,.044,1)
    blend=node("ShaderNodeMixShader",160,50)
    tree.links.new(opacity.outputs[0],blend.inputs[0])
    tree.links.new(transparent.outputs[0],blend.inputs[1])
    tree.links.new(color.outputs[0],blend.inputs[2])
    out=node("ShaderNodeOutputMaterial",370,50)
    tree.links.new(blend.outputs[0],out.inputs["Surface"])
    mesh=bpy.data.meshes.new("Contact • "+label+"."+s)
    corners=((-1,-1),(1,-1),(1,1),(-1,1))
    mesh.from_pydata([(x*rx*UNIT,y*ry*UNIT,0) for x,y in corners],[],[(0,1,2,3)])
    mesh.update()
    coords=mesh.uv_layers.new(name="Contact")
    for i,(x,y) in enumerate(corners):
        coords.uv[i].vector=((1+x)/2,(1+y)/2)
    mesh.materials.append(mat)
    ob=bpy.data.objects.new(mesh.name,mesh)
    GROUPS["scene"].objects.link(ob)
    ob.location=(0,(HEIGHT/2-baseline)*UNIT,depth)
    ob.hide_select=True
    ob.visible_shadow=False
    offset=-.044 if s=="R" else .028
    driver(ob,"location",f"x+({offset})+1.13*sin(angle)",
           {"x":("TRANSFORMS",foot,"LOC_X"),"angle":("TRANSFORMS",foot,"ROT_Z")},0)
    visibility(ob,"not enabled",{"enabled":custom("Root","Backdrop")})


def draw_layers():
    order=("tail","footR","footL","shinR","shinL","thighR","thighL","hips",
           "upperR","upperL","foreR","foreL","handR","handL","top","sleeveR","sleeveL",
           "earR","earL","hairFace")
    bone_map={"top":"Torso","hairFace":"Head","hips":"Hips","tail":None}
    for key in ("upper","fore","hand","shin","thigh","foot","sleeve","ear"):
        prefix={"upper":"DEF-Upper","fore":"DEF-Forearm","hand":"DEF-Hand","shin":"DEF-Shin",
                "thigh":"DEF-Thigh","foot":"DEF-Foot","sleeve":"Sleeve","ear":"Ear"}[key]
        for s in SIDES:
            bone_map[key+s]=side(prefix,s)
    for j,key in enumerate(order):
        part=PARTS[key]
        s=key[-1]
        weights={"tail":tail_weights,"top":shirt_weights}.get(key)
        if key.startswith("thigh"):
            weights=thigh_weights(s)
        ob=sprite("A09 • "+key,SPRITES/part["file"],part["rect"],.02*j,
                  bone_map[key],scale=ATLAS["scale"],weights=weights,part=key)
        if key.startswith(("fore","hand")):
            fore_depth(ob,s)
        if key.startswith("hand"):
            visibility(ob,"pose!=0",{"pose":custom(side("Wrist",s),"Pose")})
    for s in SIDES:
        joint(s,"fore","DEF-Forearm",.154,19.5,(248,197,164),(65,37,30),"Elbow")
        joint(s,"shin","DEF-Shin",.049,33,(60,64,93),(26,28,49),"Knee")
        ob=joint(s,"hand","DEF-Hand",.197,13,(249,200,172),(65,37,30),"Wrist")
        fore_depth(ob,s)
    view=HANDS["viewport"]
    for asset in HANDS["assets"]:
        s=asset["side"]
        wrist=side("Wrist",s)
        k=PRESETS.index(asset["preset"])
        x,y=origin("hand"+s)
        ux,uy=view["wrist"]
        rect=(x-ux,y-uy,view["width"],view["height"])
        name=f"Hand.{s} • {k:02d} "+asset["preset"]+(" • palm" if asset["palm"] else " • back")
        ob=sprite(name,HAND/asset["png"],rect,.24 if s=='R' else .26,side("DEF-Hand",s),
                  "hands",HANDS["pngScale"])
        fore_depth(ob,s)
        visibility(ob,f"pose!={k} or palm!={int(asset['palm'])}",
                   {"pose":custom(wrist,"Pose"),"palm":custom(wrist,"Palm")})
    for prop_name,names,prefix,z in (("Expression",EXPRESSIONS,"",.40),("Speech",VISEMES,"speech-",.42)):
        for k,label in enumerate(names):
            if k==0:
                continue
            src=FACE/(prefix+label+".png")
            ob=sprite(f"{prop_name} • {k:02d} {label}",src,(432,160,160,128),z,"Head","face")
            visibility(ob,f"value!={k}",{"value":custom("Head",prop_name)})
    # Reuse the blink texture once per eye, with disjoint UV halves. Mouth
    # replacements get an exact A09 patch to clear earlier expression paint.
    for i,s in enumerate(SIDES):
        ob=sprite(f"Blink.{s}",FACE/"blink.png",(432+80*i,160,80,128),.413,
                  "Head","face",uv_box=(i*.5,0,(i+1)*.5,1))
        visibility(ob,"not closed",{"closed":custom("Head","Blink."+s)})
    hx,hy,hw,hh=PARTS["hairFace"]["rect"]
    x,y,w,h=(484,256,51,26)
    uv_box=((x-hx)/hw,1-(y+h-hy)/hh,(x+w-hx)/hw,1-(y-hy)/hh)
    ob=sprite("Speech • clear mouth",SPRITES/"hairFace.png",(x,y,w,h),.416,
              "Head","face",uv_box=uv_box)
    visibility(ob,"value==0",{"value":custom("Head","Speech")})
    if STAGE.is_file():
        ob=sprite("Stage • backdrop",STAGE,(0,0,WIDTH,HEIGHT),-1,bucket="scene")
        for s in SIDES:
            contact_shadow(s,"soft",77,17,1459,.25,-.86)
            contact_shadow(s,"sole",47,8,1461,.45,-.79)
        visibility(ob,"not enabled",{"enabled":custom("Root","Backdrop")})



# Deliberate hold keys make a pose shelf. They avoid unrequested interpolation
# between opposite sides of a pole, an especially important choice for flat IK.
POSES = {
    1: dict(label="Neutral"),
    24: dict(label="Greeting", head=-8, torso=3, expression="happy", ears=(9,-7),
             tail=(8,-5,6,-12,4,3),
             R=((178,344),-159,"wave",True,False,(270,636)),
             L=((679,742),4,"original",False,False,(642,571))),
    48: dict(label="Peace", head=8,torso=-4,expression="wink",ears=(5,-14),
             tail=(-13,4,20,5,-9,-3),
             R=((401,650),42,"fist",False,True,(228,501)),
             L=((779,350),-169,"peace",True,False,(774,531)),
             ankleL=((704,1289),-12,(804,1021))),
    72: dict(label="Explain",head=-5,torso=-2,expression="curious",speech="A",ears=(-10,7),
             tail=(12,-9,6,9,-20,4),
             R=((139,522),-95,"point",False,False,(302,622)),
             L=((827,541),118,"open",True,False,(672,629))),
    96: dict(label="Good",head=7,torso=2,expression="smile",blink="R",ears=(6,-4),
             tail=(7,6,-2,-10,8,-4),
             R=((232,450),-96,"thumb",True,True,(371,603)),
             L=((671,664),-50,"fist",True,True,(841,527)),
             ankleR=((305,1318),-4,(479,1014)),
             ankleL=((622,1330),6,(534,1014))),
    120: dict(label="Reset")
}


def pose_shelf():
    scene=SCENE
    rig=RIG
    pbs=rig.pose.bones

    def place(name,pos):
        x0,y0=POINTERS[name]
        pbs[name].location=((pos[0]-x0)*UNIT,(y0-pos[1])*UNIT,0)

    def angle(name,degrees):
        pbs[name].rotation_euler.z=math.radians(degrees)

    anim_props={"Head":["Expression","Speech","Blink.R","Blink.L"]}
    for s in SIDES:
        anim_props[side("Wrist",s)]=["Pose","Palm","Front"]
    for frame,spec in POSES.items():
        scene.timeline_markers.new(spec["label"],frame=frame)
        for name,(_,shape,_,_,_) in STYLES.items():
            if shape:
                pbs[name].location=(0,0,0)
                pbs[name].rotation_euler=(0,0,0)
        angle("Head",spec.get("head",0))
        angle("Torso",spec.get("torso",0))
        pbs["Head"]["Expression"]=EXPRESSIONS.index(spec.get("expression","neutral"))
        pbs["Head"]["Speech"]=VISEMES.index(spec.get("speech","rest"))
        for i,turn in enumerate(spec.get("tail",[])):
            angle(f"Tail.{i+1:02d}",turn)
        for i,s in enumerate(SIDES):
            wrist=side("Wrist",s)
            pbs["Head"]["Blink."+s]=s in spec.get("blink","")
            angle(side("Ear",s),spec.get("ears",(0,0))[i])
            target,rot,pose,palm,front,pole=spec.get(s,(POINTERS[wrist],0,"original",False,False,POINTERS[side("Elbow",s)]))
            place(wrist,target)
            angle(wrist,rot)
            pbs[wrist]["Pose"]=PRESETS.index(pose)
            pbs[wrist]["Palm"]=palm
            pbs[wrist]["Front"]=front
            place(side("Elbow",s),pole)
            if "ankle"+s in spec:
                target,rot,pole=spec["ankle"+s]
                place(side("Ankle",s),target)
                angle(side("Ankle",s),rot)
                place(side("Knee",s),pole)
        for name,(_,shape,_,move,rotate) in STYLES.items():
            if not shape:
                continue
            pb=pbs[name]
            if move:
                for index in (0,1):
                    pb.keyframe_insert("location",index=index,frame=frame,group=name)
            if rotate:
                pb.keyframe_insert("rotation_euler",index=2,frame=frame,group=name)
            for key in anim_props.get(name,()):
                pb.keyframe_insert('["'+key+'"]',frame=frame,group=name)
    action=rig.animation_data.action
    action.name="Iris | held pose examples"
    action.use_fake_user=True
    for layer in action.layers:
        for strip in layer.strips:
            for bag in strip.channelbags:
                for curve in bag.fcurves:
                    for point in curve.keyframe_points:
                        point.interpolation='CONSTANT'
    scene.frame_set(1)
    bpy.context.view_layer.update()


def workspace():
    bpy.context.view_layer.objects.active=RIG
    RIG.select_set(True)
    bpy.ops.object.mode_set(mode='POSE')
    for pb in RIG.pose.bones:
        pb.select = False
    active=RIG.pose.bones["Wrist.R"]
    active.select=True
    RIG.data.bones.active=active.bone
    for screen in bpy.data.screens:
        if not screen.name.startswith("Layout"):
            continue
        for area in screen.areas:
            space=area.spaces.active
            if area.type=="VIEW_3D":
                space.region_3d.view_perspective='CAMERA'
                space.region_3d.view_camera_zoom=6
                space.region_3d.view_camera_offset=(0,0)
                space.shading.type="MATERIAL"
                space.shading.use_scene_world=True
                space.overlay.show_floor=False
                space.overlay.show_axis_x=False
                space.overlay.show_axis_y=False
                space.overlay.show_cursor=False
                space.overlay.show_relationship_lines=False
                space.overlay.show_bones=True
                space.show_gizmo_navigate=False
                space.show_region_ui=True
            elif area.type=="PROPERTIES":
                try:
                    space.context="BONE"
                except TypeError:
                    space.context="OBJECT"


def main():
    OUT.mkdir(exist_ok=True)
    scene_setup()
    armature()
    draw_layers()
    pose_shelf()
    SCENE.frame_set(1)
    bpy.context.view_layer.update()
    workspace()
    guide=(HERE/"Guide.md").read_text(encoding="utf-8")
    bpy.data.texts.new("START HERE • Iris").write(guide)
    (OUT/"README.md").write_text(guide,encoding="utf-8")
    for s,anchor,target,pole,start,middle,end,defs in CHAINS:
        pb=RIG.pose.bones
        print("IK",target,"middle",tuple(round(v,4) for v in pb[side("DEF-"+defs[0],s)].tail),
              "expected",tuple(round(v,4) for v in world(middle)),
              "tip error",(pb[side("DEF-"+defs[1],s)].tail-pb[target].head).length/UNIT,flush=True)
    print("Packed images",len(IMAGES),"objects",len(SCENE.objects),flush=True)
    bpy.ops.wm.save_as_mainfile(filepath=str(OUT/"Iris.blend"),compress=True,relative_remap=False)


if __name__=="__main__":
    main()
