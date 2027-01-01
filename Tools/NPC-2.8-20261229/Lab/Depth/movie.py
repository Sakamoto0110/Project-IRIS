"""Render a synchronized two-angle performance in Blender, using one live armature.
The second view is a linked instance, composited in 3D in front of simple panels.
"""
import sys,json,argparse,time
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parent))
from geometry import *
import build
from mathutils import Matrix,Euler

W,H=2048,1536
LEFT=420;SPLIT=840
RIGHT=(SPLIT+W)/2
PATH=[
 # frame, yaw, pitch, size, lateral nudge, ear y
 (1, 37,3.0,2.31,12,144),
 (12, 27,2.7,2.23,28,144),
 (22, -2,2.3,1.67,111,147),
 (34, -22,1.9,1.87,121,152),
 (57, -9,2.1,1.72,108,137),
 (72, 9,2.5,1.66,112,146),
 (86, 36,4,1.7,110,154),
 (106, 18,3.3,1.58,28,157),
 (117, -5,1.6,1.65,0,154),
 (135, -40,2,.958,0,132),
 (158, -70,3,.958,0,132),
 (180, -105,3,.958,0,132),
 (204, -56,3,.958,0,132),
 (227, -35,6,.975,0,102),
 (240,-23,5,.97,0,102),
 (253, 0,2,.96,0,129),
 (267, 29,3.2,2.00,-45,149),
 (280, 51,3.5,2.41,-17,159),
 (292, 37,3,2.31,12,144)
]

def screen(x,y,d=500):
    return V(((x-LEFT)*SCALE,d*SCALE,(FLOOR-y)*SCALE))

def decorate(scene):
    col=build.collection('Proof • angle labels and stage')
    def flat(color):
        mat=bpy.data.materials.new('Paper '+color)
        mat.diffuse_color=rgb(color)
        mat.use_nodes=True
        nt=mat.node_tree;nt.nodes.clear()
        emit=nt.nodes.new('ShaderNodeEmission')
        emit.inputs[0].default_value=mat.diffuse_color
        out=nt.nodes.new('ShaderNodeOutputMaterial')
        nt.links.new(emit.outputs[0],out.inputs['Surface'])
        return mat
    colors={name:flat(value) for name,value in [('left','FAF5ED'),('right','E3ECE9'),('rule','BCCFCB'),('text','336861'),
            ('dim','716F6A'),('accent','AD6243'),('shadow','E4D9CA')]}
    def patch(points,mat,d):
        me=bpy.data.meshes.new('Stage')
        me.from_pydata([screen(x,y,d) for x,y in points],[],[list(range(len(points)))])
        me.materials.append(colors[mat])
        a=me.attributes.new('freestyle_face','BOOLEAN','FACE')
        a.data[0].value=True;me.update()
        obj=bpy.data.objects.new('Backdrop / '+mat,me)
        col.objects.link(obj)
    def stripe(x,y,width,height,mat='rule',d=1110):patch([(x,y),(x+width,y),(x+width,y+height),(x,y+height)],mat,d)
    stripe(-90,-90,1020,1790,'left',1170)
    stripe(SPLIT,-90,1400,1790,'right',1160)
    stripe(SPLIT-1.5,-20,3,1650)
    for x0,x1 in [(49,245),(565,SPLIT-52),(SPLIT+52,W-49)]:
        stripe(x0,78,x1-x0,2)
    stripe(49,1458,SPLIT-102,2)
    patch([(LEFT+207*m.cos(t*TAU/80),1457+18*m.sin(t*TAU/80)) for t in range(80)],'shadow',1120)
    def title(txt,x,y,size,mat,align='LEFT'):
        curve=bpy.data.curves.new('Caption','FONT')
        curve.body=txt;curve.size=size*SCALE
        curve.align_x=align;curve.align_y='CENTER'
        curve.space_character=1.05
        curve.materials.append(colors[mat])
        obj=bpy.data.objects.new('Caption • '+txt,curve);col.objects.link(obj)
        obj.location=screen(x,y,-1390)
        obj.rotation_euler.x=PI/2
        with bpy.context.temp_override(active_object=obj,object=obj):
            dg=bpy.context.evaluated_depsgraph_get()
            me=bpy.data.meshes.new_from_object(obj.evaluated_get(dg))
        attr=me.attributes.new('freestyle_face','BOOLEAN','FACE')
        attr.data.foreach_set('value',[True]*len(me.polygons))
        target=bpy.data.objects.new('Type • '+txt,me)
        col.objects.link(target)
        target.matrix_world=obj.matrix_world
        bpy.data.objects.remove(obj,do_unlink=True)
    title('IRIS',49,45,41,'accent')
    title('A09   /   FRONT',SPLIT-52,45,29,'dim','RIGHT')
    title('SAME RIG',SPLIT+52,45,36,'text')
    title('INFERRED DEPTH',W-49,45,31,'text','RIGHT')

def stage(scene,height):
    scene.render.resolution_percentage=100
    scene.render.resolution_x=round(height*W/H)
    scene.render.resolution_y=height
    cam=scene.camera
    cam.data.type='ORTHO'
    cam.data.ortho_scale=W*SCALE
    cam.location=screen(W/2,H/2,-4750)
    cam.rotation_euler=(PI/2,0,0)
    scene.render.film_transparent=False
    decorate(scene)
    rig=next(o for o in scene.objects if o.type=='ARMATURE')
    inst=bpy.data.objects.new('Linked view orbit',None)
    scene.collection.objects.link(inst)
    inst.instance_type='COLLECTION'
    inst.instance_collection=next(c for c in bpy.data.collections if 'Geometry' in c.name)
    inst.rotation_mode='XYZ'
    # Orbit about the crown. A separate scale tracks the hand and face motion.
    for f,yaw,pitch,scale,dx,ear in PATH:
        az=m.radians(-yaw)
        rot=Euler((m.radians(pitch),0,az),'ZXY')
        inst.rotation_euler=rot
        inst.scale=(scale,)*3
        anchor=world((506,66,0))
        pivot=screen(RIGHT+dx,ear,0)
        inst.location=pivot-(rot.to_matrix()@anchor)*scale
        for key in ('location','scale','rotation_euler'):
            inst.keyframe_insert(key,frame=f)
    return rig,inst

def encoder(scene,out):
    st=scene.render.image_settings
    st.media_type='VIDEO';st.file_format='FFMPEG';st.color_mode='RGB'
    scene.render.ffmpeg.format='MPEG4'
    scene.render.ffmpeg.codec='H264'
    scene.render.ffmpeg.constant_rate_factor='HIGH'
    scene.render.ffmpeg.ffmpeg_preset='GOOD'
    scene.render.ffmpeg.audio_codec='NONE'
    scene.render.fps=24
    scene.render.use_file_extension=False
    scene.render.filepath=str(out)

def motion(args):
    root=OUT if args.publish else PROOFS
    bpy.ops.wm.open_mainfile(filepath=str(root/'Iris-depth.blend'),load_ui=False,use_scripts=False)
    scene=bpy.context.scene
    if args.engine=='WB':build.engine(scene)
    else:
        assert scene.render.use_freestyle
        scene.cycles.samples=args.samples
        scene.view_layers[0].freestyle_settings.linesets[0].linestyle.thickness=args.stroke
    rig,inst=stage(scene,args.height)
    print('Preview size',scene.render.resolution_x,scene.render.resolution_y,flush=True)
    if args.stills:
        for f in args.stills.split(','):
            scene.frame_set(int(f))
            scene.render.filepath=str(PROOFS/f'movie-{f}.png')
            bpy.ops.render.render(write_still=True)
    if args.movie:
        start=time.monotonic()
        if args.test:scene.frame_end=4
        out=(PROOFS/'encode-test.mp4') if args.test else (root/'Iris-motion.mp4')
        encoder(scene,out)
        @bpy.app.handlers.persistent
        def mark(scene,*a):
            print('Frame',scene.frame_current,'elapsed',round(time.monotonic()-start,2),flush=True)
        bpy.app.handlers.render_post.append(mark)
        bpy.ops.render.render(animation=True)
        bpy.app.handlers.render_post.remove(mark)
        print('Files',[p.name for p in out.parent.glob(out.stem+'*')])
        assert out.is_file(),out
        clip=bpy.data.movieclips.load(str(out))
        print('Movie',out,'duration',clip.frame_duration,'size',tuple(clip.size),'bytes',out.stat().st_size)
        assert clip.frame_duration==scene.frame_end and tuple(clip.size)==(scene.render.resolution_x,scene.render.resolution_y)
        if not args.test:
            (root/'movie.json').write_text(json.dumps({'file':out.name,'fps':scene.render.fps,'frames':clip.frame_duration,
              'width':clip.size[0],'height':clip.size[1],'seconds':clip.frame_duration/scene.render.fps,
              'renderSeconds':time.monotonic()-start,'blender':bpy.app.version_string,'engine':scene.render.engine,
              'samples':scene.cycles.samples,'stereo':False,'orbit':PATH},indent=2))

if __name__=='__main__':
    p=argparse.ArgumentParser()
    p.add_argument('--publish',action='store_true')
    p.add_argument('--movie',action='store_true')
    p.add_argument('--test',action='store_true')
    p.add_argument('--stills',default='')
    p.add_argument('--height',type=int,default=864)
    p.add_argument('--samples',type=int,default=12)
    p.add_argument('--stroke',type=float,default=.96)
    p.add_argument('--engine',choices=['WB','INK'],default='INK')
    motion(p.parse_args(sys.argv[sys.argv.index('--')+1:]))
