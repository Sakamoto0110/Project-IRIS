"""Blender-native, front-plane trim sliders and wire-stroke labels."""
from geometry import *
FONT={
 'A':['06 30 66','14 54'],'B':['06 00 40 51 52 43 03','43 54 55 46 06'],
 'C':['61 50 10 01 05 16 56 65'],'D':['06 00 40 61 65 46 06'],
 'E':['60 00 06 66','03 43'],'F':['06 00 60','03 43'],
 'G':['61 50 10 01 05 16 56 65 63 33'],'H':['00 06','03 63','60 66'],
 'I':['10 50','30 36','16 56'],'J':['10 60 65 56 16 05 04'],
 'K':['00 06','60 03 66'],'L':['00 06 66'],'M':['06 00 33 60 66'],
 'N':['06 00 66 60'],'O':['10 50 61 65 56 16 05 01 10'],
 'P':['06 00 50 61 62 53 03'],'Q':['10 50 61 65 56 16 05 01 10','44 66'],
 'R':['06 00 50 61 62 53 03','33 66'],'S':['60 10 01 02 13 53 64 65 56 06'],
 'T':['00 60','30 36'],'U':['00 05 16 56 65 60'],'V':['00 36 60'],
 'W':['00 16 33 56 60'],'X':['00 66','60 06'],'Y':['00 33 60','33 36'],
 'Z':['00 60 06 66'],'+':['03 63','30 36'],'-':['03 63'],' ':[]}
SPAN=54
Y=335
GAP=78
COLS={'R':101,'L':913}
PANEL='08 · Front sliders'
SLOTS=['Grip','Fan','Thumb','Index','Middle','Ring','Little','Blink','Brow']
ROWS={
 'R':SLOTS+['Smile','Open','Tense'],
 'L':SLOTS+['Frown','Round']
}
def key(side,name):return 'Slide.'+name+'.'+side
def guide(side):return 'Panel.'+side

def controls(create):
    for side,x in COLS.items():
        create(guide(side),(x,Y,60),(x,Y-20,60),'ROOT',7,skin=False)
        for j,name in enumerate(ROWS[side]):
            y=Y+j*GAP
            create(key(side,name),(x,y,56),(x,y-26,56),'ROOT',7,skin=False)

def wire(name,segments):
    me=bpy.data.meshes.new(name)
    shape=bpy.data.objects.new(name,me)
    vertices=[];edges=[]
    for line in segments:
        start=len(vertices)
        vertices.extend((x*SCALE,-y*SCALE,0) for x,y in line)
        edges.extend((i,i+1) for i in range(start,len(vertices)-1))
    me.from_pydata(vertices,edges,[]);me.update()
    return shape

def label(text,x,y,size=12):
    scale=size/6
    origin=x-(8*len(text)-2)*scale/2
    return [[(origin+(i*8+int(pt[0]))*scale,y+(int(pt[1])-3)*scale)
            for pt in line.split()] for i,char in enumerate(text) for line in FONT[char]]

def panel(side):
    lines=[]
    for j,name in enumerate(ROWS[side]):
        y=j*GAP
        title=(side+' ' if name in SLOTS else '')+name.upper()
        lines+=label(title,0,y-28,13)
        lines+=[ [(-SPAN,y),(SPAN,y)],[(0,y-7),(0,y+7)] ]
        for s in (-1,1):
            x=s*SPAN
            lines.append([(x,y-6),(x,y+6)])
            lines+=label('+' if s>0 else '-',s*(SPAN+16),y,9)
    return wire('Widget / Rails.'+side,lines)

def set_widgets(rig):
    knob=wire('Widget / Drag',[[(-9,0),(0,-12),(9,0),(0,12),(-9,0)],
                              [(-5,0),(0,-6),(5,0),(0,6),(-5,0)]])
    for side in COLS:
        g=rig.pose.bones[guide(side)]
        g.custom_shape=panel(side)
        g.use_custom_shape_bone_size=False
        g.bone.hide_select=True
        for name in ROWS[side]:
            p=rig.pose.bones[key(side,name)]
            p.custom_shape=knob;p.use_custom_shape_bone_size=False
            p.lock_rotation=(True,)*3;p.lock_location=(False,True,True)
            limit=p.constraints.new('LIMIT_LOCATION')
            limit.name='Signed trim';limit.owner_space='LOCAL';limit.use_transform_limit=True
            for a in ('x','y','z'):
                setattr(limit,'use_min_'+a,True);setattr(limit,'use_max_'+a,True)
                v=SPAN*SCALE if a=='x' else 0
                setattr(limit,'min_'+a,-v);setattr(limit,'max_'+a,v)
            bind=p.bone
            bind.color.custom.normal=(.95,.63,.27) if side=='R' else (.24,1.,.75)
            bind.color.custom.select=(1,.95,.42)

def add_trim(mapping,name,side,symbol):
    mapping[symbol]=(key(side,name),'LOC_X')
    return f'({symbol}*{1/(SPAN*SCALE):.8f})'
