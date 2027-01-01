"""Validate two staged Blender outputs and publish a compact local comparison."""
import argparse, csv, hashlib, json, shutil, subprocess, sys
from pathlib import Path
sys.dont_write_bytecode=True
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent
ART=ROOT/'artifacts'
sys.path.insert(0,str(ROOT.parents[1]/'Procedural-01'))
import measure, viewer, generate
from presets import variant
from PIL import Image

VIEWS=('front','turn','side','back','face','wave')
SEX=('female','male')
FILES=('pose.blend','actor.glb','pose.html')
def read(path):
    return json.loads(path.read_text('utf-8-sig'))
def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()
def write(path,data):
    path.write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+'\n','utf8')

def native(folders):
    command=[str(generate.blender()),'-b','--factory-startup','-t','4','--python-exit-code','1',
             '--python',str(HERE/'validate_native.py'),'--',*map(str,folders)]
    run=subprocess.run(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
    lines=run.stdout.decode('utf8','replace').splitlines()
    if run.returncode:raise RuntimeError('\n'.join(lines[-20:]))
    return json.loads(next(line for line in lines if line.startswith('IRIS_NATIVE '))[12:])

def inspect(sex,directory,cohort):
    fit=read(directory/'fit.json')
    assert fit['sex']==sex and fit['option'] is None and fit['fit']==cohort['median']
    glb=generate.inspect_glb((directory/'actor.glb').read_bytes())
    triangles=sum(glb['accessors'][p['indices']]['count']//3 for m in glb['meshes'] for p in m['primitives'])
    assert triangles==fit['triangles']
    for name in VIEWS:
        with Image.open(directory/(name+'.png')) as im:
            assert im.mode=='RGBA' and im.size==((680,680) if name=='face' else (1024,1536))
            l,t,r,b=im.getbbox()
            if name!='face':
                assert min(l,t,im.width-r,im.height-b)>2,(name,im.getbbox())
    png=directory/'front.png'
    sample=measure.sample({'png':str(png),'sha256':digest(png)})
    errors={k:None if value is None else round(value-fit['fit'][k],4) for k,value in sample['a09'].items()}
    widths={k:round(errors[k]/fit['fit'][k]*100,3) for k in measure.WIDTHS}
    worst=max(abs(v) for v in widths.values())
    assert worst<3,(sex,widths)
    viewer.build(directory)
    # The neutral head mesh has its own landmark even if a line is too faint to scan.
    head=next(m for m in glb['meshes'] if m['name'].startswith('01 '))
    chin=1465-min(glb['accessors'][p['attributes']['POSITION']]['min'][1] for p in head['primitives'])*800
    assert abs(chin-fit['fit']['chinY'])<.1
    return dict(chinMeshY=round(chin,3),auxiliaryTarget=cohort['auxiliaryMedian'],
                auxiliaryRendered=sample['auxiliary'],visibleProjection=sample['a09'],target=fit['fit'],projectionFlags=sample['flags'],
                renderDelta=errors,widthErrorPercent=widths,maxAbsoluteWidthPercent=worst,
                glb={'skin':1,'joints':62,'facialWeights':21,'frames':292,'triangles':triangles,
                     'channels':len(glb['animations'][0]['channels'])},
                sha256={n:digest(directory/n) for n in (*FILES,*(k+'.png' for k in VIEWS))})

def dashboard(source,sex,report):
    cohort=source['pilots'][sex]
    root,csvname,_,_=measure.SOURCES[sex]
    with (ROOT.parent/root/csvname).open(encoding='utf-8-sig',newline='') as stream:
        labels={int(row['Number']):row for row in csv.DictReader(stream,delimiter=';')}
    samples={r['number']:r for r in source['samples'] if r['sex']==sex}
    assert len(labels)==len(samples)
    options=[]
    for field,choices in cohort['variants'].items():
        for key,study in choices.items():
            n=study['number']
            label=labels[n]
            pair=field+':'+key
            fit=variant(cohort,pair)
            delta={k:round(fit[k]-v,3) for k,v in cohort['median'].items() if fit[k]!=v}
            options.append(dict(group=label['Field'],title=label['Option'],option=pair,
                                reference='../'+samples[n]['png'],change=delta))
    report['selection']={'samples':len(samples),'flagged':sum(bool(v['flags']) for v in samples.values()),
            'controls':cohort['controlCount'],'bodyOptions':len(options),
            'uniqueNonNeutralFits':len({tuple(sorted(v['change'].items())) for v in options if v['change']})}
    # Match the measured image to the 1.055 orthographic camera margin.
    ref=samples[1]
    scale=ref['scale']/1.055
    tx=100*((506-512)/1.055-(ref['centerX']-512)*scale)/1024
    ty=100*((1465-768)/1.055-(ref['soleY']-768)*scale)/1536
    return dict(align=[round(v,6) for v in (tx,ty,scale)],controls=cohort['controlCount'],source='../'+samples[1]['png'],options=options,
                triangles=report['glb']['triangles'],widths=report['widthErrorPercent'])

def main():
    ap=argparse.ArgumentParser(description=__doc__)
    ap.add_argument('female',type=Path)
    ap.add_argument('male',type=Path)
    args=ap.parse_args()
    folders=[args.female.resolve(),args.male.resolve()]
    source=read(ART/'measurements.json')
    check=native(folders)
    results={}
    ui={}
    for sex,folder,proof in zip(SEX,folders,check):
        assert proof['pilot']==sex
        item=inspect(sex,folder,source['pilots'][sex])
        item['native']=proof
        results[sex]=item
        ui[sex]=dashboard(source,sex,item)
    html=(HERE/'review.html').read_text('utf8')
    rendered=html.replace('__PILOTS__',json.dumps(ui,separators=(',',':')).replace('<',r'\u003c'))
    for sex,folder in zip(SEX,folders):
        destination=ART/sex
        for item in ('data','views'):(destination/item).mkdir(exist_ok=True,parents=True)
        for name in FILES:shutil.copyfile(folder/name,destination/name)
        for name in ('controls.json','fit.json'):shutil.copyfile(folder/name,destination/'data'/name)
        for view in VIEWS:shutil.copyfile(folder/(view+'.png'),destination/'views'/(view+'.png'))
        for name,checksum in results[sex]['sha256'].items():
            assert digest((destination if name in FILES else destination/'views')/name)==checksum
    evidence=ROOT/'evidence'
    evidence.mkdir(exist_ok=True)
    write(evidence/'validation.json',dict(
        method='The same scanline estimator is applied to the front render and selected references. Width errors compare the projected clothed silhouette with control medians. A null landmark was not detected. Crown location is approximated. This is an in-sample fit, not 3D ground truth.',
        units='A09 normalized front coordinates. Signed relative width error in percent.',
        pilots=results))
    (ROOT/'index.html').write_text(rendered,'utf8')
    print({k:(v['selection'],v['maxAbsoluteWidthPercent']) for k,v in results.items()})
if __name__=='__main__':main()
