"""Optional cel finish derived entirely from the skinned 3D geometry.
No image textures or external tools are required in the saved file."""
import sys,json,argparse
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
import build

def cel_surface(mat,key=(-.33,-.85,.45),variant=0):
    name=mat.name.split(' / ')[-1]
    base=rgb(palette[name])
    # The original A09 drawing has restrained, warm shadows. Keep the most
    # delicate components flat and the main cotton and hair planes directional.
    if name in ('skin','skin shade','skin glow','nails','blush') or name.startswith('cheek'):
        shade=(.85,.65,.58);shadow=(.67,.48,.43)
        steps=(-.42,-.37,.00,.055,.83,1.00)
    elif name.startswith(('navy','teal')):
        shade=(.56,.59,.63);shadow=(.39,.4,.48)
        steps=(-.55,-.51,.23,.267,.80,1.05)
    elif name.startswith('hair'):
        shade=(.66,.54,.56);shadow=(.39,.29,.31)
        steps=(-.5,-.47,.10,.14,.745,.99)
    elif name.startswith(('eye','tongue','lash','pupil','brow','sclera','white','mouth','lips','teeth')):
        shade=(.97,.96,.965);shadow=(.94,.93,.94)
        steps=(-.62,-.59,.03,.085,.95,1.00)
    else:
        shade=(.7,.65,.67);shadow=(.52,.46,.51)
        steps=(-.4,-.33,.15,.25,.8,1.0)
    nt=mat.node_tree
    nt.nodes.clear()
    def node(kind,x,y,label):
        n=nt.nodes.new(kind)
        n.location.x=x;n.location.y=y;n.label=label
        return n
    def link(out,inp):nt.links.new(out,inp)
    src=node('ShaderNodeNewGeometry',-780,150,'Surface direction')
    dot=node('ShaderNodeVectorMath',-560,135,'Soft key')
    dot.operation='DOT_PRODUCT';dot.inputs[1].default_value=V(key).normalized()
    link(src.outputs['Normal'],dot.inputs[0])
    compress=node('ShaderNodeMath',-357,128,'Remap hemisphere')
    compress.operation='MULTIPLY_ADD'
    compress.inputs[1].default_value=.5;compress.inputs[2].default_value=.5
    link(dot.outputs['Value'],compress.inputs[0])
    ramp=node('ShaderNodeValToRGB',-120,140,'Dusk / shadow / base / light')
    link(compress.outputs[0],ramp.inputs[0])
    ramp.color_ramp.interpolation='LINEAR'
    rs=ramp.color_ramp.elements;rs.remove(rs[1])
    def tone(q):return tuple(min(1.,base[j]*q[j]) for j in range(3))+(1.,)
    tones=[shadow,shade,tuple(v*1.03 for v in shade),(.955,.95,.947),(1.,1.,1.),(1.05,1.055,1.06)]
    for i,(t,q) in enumerate(zip(steps,tones)):
        v=(t+1)*.5
        e=rs[0] if i==0 else rs.new(min(1,v))
        e.position=min(1,v);e.color=tone(q)
    emit=node('ShaderNodeEmission',200,140,'Cel color')
    link(ramp.outputs['Color'],emit.inputs[0])
    out=node('ShaderNodeOutputMaterial',440,140,'Printed finish')
    link(emit.outputs[0],out.inputs['Surface'])

def outline(scene,thickness=1.1):
    scene.render.use_freestyle=True
    scene.render.line_thickness_mode='ABSOLUTE'
    conf=scene.view_layers[0].freestyle_settings
    conf.use_culling=True
    conf.crease_angle=m.radians(130)
    lines=conf.linesets[0] if len(conf.linesets) else conf.linesets.new('Ink')
    lines.select_by_edge_types=True
    lines.select_silhouette=True
    lines.select_border=True
    lines.select_crease=False
    lines.select_external_contour=True
    lines.select_material_boundary=False
    lines.select_edge_mark=False
    lines.select_contour=False
    if not lines.linestyle:lines.linestyle=bpy.data.linestyles.new("A09 ink")
    line=lines.linestyle
    line.color=rgb('39232b')[:3];line.alpha=.92;line.thickness=thickness
    line.caps='ROUND'
    line.use_chaining=True
    # These raised paint layers should keep their own color without an extra outline.
    lines.select_by_face_marks=True
    lines.face_mark_negation='EXCLUSIVE'
    lines.face_mark_condition='ONE'
    silent={'hair glint','hair light','hair honey','hair edge','hair amber','skin edge','skin glow',
            'nails','skin shade','teal light','teal seam','teal shade','navy seam','navy shade'}
    for ob in list(scene.objects):
        if ob.type!='MESH' or not ob.data.materials:continue
        mats=[mat.name.split(' / ')[-1] for mat in ob.data.materials]
        keep=[(s in silent or s.startswith('cheek') or ob.name.startswith('02')) for s in mats]
        attr=ob.data.attributes.get('freestyle_face') or ob.data.attributes.new('freestyle_face','BOOLEAN','FACE')
        attr.data.foreach_set('value',[keep[p.material_index] for p in ob.data.polygons])
        ob.data.update()

def setup(scene,samples=8,thickness=1.12):
    build.engine(scene,'CYCLES',samples)
    scene.view_settings.exposure=0.
    scene.cycles.max_bounces=0
    scene.cycles.use_denoising=False
    scene.cycles.use_adaptive_sampling=False
    for mat in bpy.data.materials:
        if mat.name.startswith('Iris / '):cel_surface(mat)
    if thickness:outline(scene,thickness)

def main():
    p=argparse.ArgumentParser()
    p.add_argument('--publish',action='store_true')
    p.add_argument('--save',action='store_true')
    p.add_argument('--render',default='')
    p.add_argument('--height',type=int,default=900)
    p.add_argument('--samples',type=int,default=8)
    p.add_argument('--stroke',type=float,default=1.1)
    p.add_argument('--demo',action='store_true')
    p.add_argument('--engine',default='CYCLES')
    opts=p.parse_args(sys.argv[sys.argv.index('--')+1:])
    root=OUT if opts.publish else PROOFS
    bpy.ops.wm.open_mainfile(filepath=str(root/('Iris-depth.blend' if opts.demo else 'Iris-pose.blend')),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    setup(scene,opts.samples,opts.stroke)
    if opts.engine=='EEVEE':
        build.engine(scene,'EEVEE',opts.samples)
        scene.view_settings.exposure=0.
    if opts.save:
        bpy.context.preferences.filepaths.save_version=0
        bpy.ops.wm.save_as_mainfile(filepath=str(root/'Iris-cel.blend'),compress=True)
    for view in opts.render.split(',') if opts.render else []:
        kind,frame=view.split(':')
        scene.frame_set(int(frame))
        build.render(scene,scene.camera,kind,(OUT/'renders' if opts.publish else root)/('ink-'+kind+'-'+frame+'.png'),opts.height)

if __name__=='__main__':main()
