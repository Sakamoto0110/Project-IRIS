"""Build one pilot in a fresh Blender process. No network or source writes."""
import argparse, json, sys, time
from pathlib import Path
sys.dont_write_bytecode=True
SCRIPTS=Path(__file__).resolve().parent
ROOT=SCRIPTS.parent
PROC=ROOT.parents[1]/'Procedural-01'
sys.path[:0]=[str(SCRIPTS),str(PROC/'generator'),str(PROC)]
import bpy
import geometry as g

def write(path,doc):
    path.write_text(json.dumps(doc,ensure_ascii=False,indent=2)+'\n',encoding='utf8')

def main():
    cli=argparse.ArgumentParser()
    cli.add_argument('sex',choices=['female','male'])
    cli.add_argument('directory',type=Path)
    cli.add_argument('--deliver',action='store_true')
    cli.add_argument('--test',action='store_true')
    cli.add_argument('--option')
    cli.add_argument('--views',nargs='+',default=['front','turn','side','back'])
    cli.add_argument('--size',type=int,default=960)
    args=cli.parse_args(sys.argv[sys.argv.index('--')+1:])
    out=args.directory.resolve()
    out.mkdir(exist_ok=True,parents=True)
    sex=args.sex
    spec=json.loads((PROC/'recipes/iris.json').read_text('utf8'))
    spec.update(id='iris-'+sex,seed=0,hair='#A24E3D',eyes='#578bc7',fur='#A14F3C',
                skin='#ffdac4',top='#F7F6FF',bottom='#F8F7FD',heightCm=170.625)
    cohort=json.loads((ROOT/'artifacts/measurements.json').read_text('utf8'))['pilots'][sex]
    fit=dict(cohort['median'])
    if args.option:
        from presets import variant
        fit=variant(cohort,args.option)
    g.measurements(spec)
    import pilot_body, pilot_head, build, character, skeleton, delivery, motion, startup, ink, layout
    pilot_body.set_layout(sex,fit,cohort['auxiliaryMedian'])
    name='Iris • '+sex.title()
    scene=build.setup()
    scene.name=name
    geo=build.collection('01 • '+name)
    camera=build.scene_tools(scene,build.collection('03 • Studio'))
    character.palette(spec)
    heads=pilot_head.make(spec,sex)
    # Scale the face, ear roots and keyed expression deltas together.
    chin=max(v.y for v in heads[0].pts)
    k=(fit['chinY']-100)/(chin-100)
    def head_fit(v):
        f=1+(k-1)*g.smooth(470,315,v.y)
        return g.V((508+(v.x-508)*(1+.47*(f-1)),100+(v.y-100)*f,v.z*(1+.52*(f-1))))
    for surf in heads:
        surf.pts=[head_fit(v) for v in surf.pts]
        for items in surf.shapes.values():
            for i,v in items.items():items[i]=head_fit(v)
    body=pilot_body.assemble(sex,fit)
    tail=pilot_body.tail()
    surfaces=heads+body+[tail]
    rig=skeleton.create(build.collection('02 • Rig'))
    rig.name=name+' • Controls'
    rig.data.name=name+' • Skeleton'
    objects=[s.build(geo,rig) for s in surfaces]
    orig_pose=motion.pose_data
    def pose(name):
        result=orig_pose(name)
        for key,value in list(result['target'].items()):
            if key.startswith('IK.Foot.'):
                result['target'][key]=(value[0],value[1]+44,value[2]+7)
        if name in ('Neutral','Blink'):
            for s,side in layout.SIDES:
                result['target']['IK.Hand.'+side]=layout.ARM[side][2]
        return result
    motion.pose_data=pose
    if args.test:
        skeleton.install_face(rig,objects)
        motion.configure(rig,'Neutral')
        bpy.context.view_layer.update()
    else:
        skeleton.finish(scene,rig,objects,None)
    scene.frame_set(1)
    record={'sex':sex,'controls':cohort['controlCount'],'heightCm':spec['heightCm'],'fit':fit,
            'option':args.option,'units':'A09 front projection, distances in author units. Depth inferred.',
            'triangles':sum(len(p.vertices)-2 for o in objects for p in o.data.polygons),
            'joints':sum(b.use_deform for b in rig.data.bones),'bones':len(rig.data.bones),
            'morphs':sum(len(o.data.shape_keys.key_blocks)-1 for o in objects if o.data.shape_keys),
            'hair':'auburn wolf cut','eyes':'blue and amber','outfit':'white tank and boxer briefs' if sex=='male' else 'white cotton two-piece set'}
    scene['Calibration']=json.dumps(record,ensure_ascii=False)
    write(out/'fit.json',record)
    print('Built',record,flush=True)
    if args.deliver:
        assert not args.test
        doc=delivery.export_glb(scene,rig,out/'actor.glb')
        assert len(doc['skins'])==1 and len(doc['skins'][0]['joints'])==62
        assert sum(len(m.get('weights',[])) for m in doc['meshes'])==21
        assert len(doc['animations'])==1
    ink.setup(scene,4 if args.test else 8,.83 if args.test else 1.02)
    def aim(view,size):
        build.aim(scene,camera,view,size)
        if view!='face':camera.data.ortho_scale*=1.055
        else:camera.data.ortho_scale*=1.17
    for view in args.views:
        kind,frame=('turn',35) if view=='wave' else ('turn',231) if view=='bend' else (view,1)
        scene.frame_set(frame)
        aim(kind,args.size if kind!='face' else min(args.size,680))
        scene.render.filepath=str(out/(view+'.png'))
        bpy.ops.render.render(write_still=True)
    if args.deliver:
        scene.frame_set(1)
        aim('front',1536)
        import calibrate
        calibrate.capture(scene,rig,out)
        from controls import save
        save(out,rig,scene,record,surfaces,objects)
    print('Pilot completed',sex,flush=True)
main()
