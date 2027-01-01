from pathlib import Path
from collections import Counter
import hashlib, sys
from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from offline import inputs, read

args = inputs('final')
stage, root = args.stage, args.root

data=read(stage/'validated.json')
complete=args.final
checks=Counter()
unique={}
warnings=[]
expected=set()
if complete:
 assert len(list((stage/'sent').glob('*.txt')))==140
for f in data['fields']:
 d=root/f['label']
 for option in f['entries'][1:]:
  checks['all']+=1
  task=f"{checks['all']:03}-{f['field']}-{option['id']}"
  p=d/'manifests'/(task+'.json')
  fail=d/'Failed'/(task+'.json')
  if complete: assert (stage/'sent'/(task+'.txt')).is_file(),task
  if fail.is_file():
   assert not p.exists()
   rec=read(fail)
   assert rec['id']==task and rec['selection']==option['selection']
   assert fail.read_text('utf8').startswith('{"error"')
   checks[rec['code']]+=1
   continue
  if not p.exists():
   if complete: raise RuntimeError(task)
   continue
  for up in (False,True):
   id=task+('-up-2x-tta' if up else '')
   manifest=d/'manifests'/(id+'.json')
   if not complete and not manifest.exists():continue
   record=read(manifest)
   assert record['id']==id and record['selection']==option['selection'] and record['prompt']==option['preview']
   assert record['isolation']['field']==f['field'] and record['isolation']['option']==option['id']
   assert record['batch']['item']==checks['all']
   assert record['kind']==('upscale' if up else 'generate')
   assert record['file']==('upscaled/' if up else 'originals/')+id+'.png'
   if up:
    assert record['parent']==task and record['sourceSize']=='1024x1536' and record['upscale']=={'scale':2,'tta':True} and record['transport']=='realesrgan'
   png=d/record['file']
   expected.add(png)
   assert not png.is_symlink() and png.resolve()==png and png.stat().st_nlink==1
   size=(2048,3072) if up else (1024,1536)
   key=hashlib.sha256(png.read_bytes()).hexdigest()
   assert record['imageSha256']==key
   if key in unique: warnings.append((id,'duplicate',unique[key]))
   unique[key]=id
   with Image.open(png) as img:
    assert img.size==size and img.format=='PNG' and 'A' in img.getbands(),id
    img.verify()
   if up:
    with Image.open(png) as img:
     alpha=img.getchannel('A')
     assert alpha.getextrema()==(0,255),id
     hist=alpha.histogram()
     coverage=sum(hist[128:])/(size[0]*size[1])
     assert 0.02<coverage<0.91,id
     if any(max(alpha.crop(box).getextrema())>31 for box in [(0,0,2048,1),(0,3071,2048,3072),(0,0,1,3072),(2047,0,2048,3072)]):
      warnings.append((id,'edge'))
   checks['upscaled' if up else 'original']+=1
if complete:
 actual=set(root.glob('*/*/*.png'))
 assert expected==actual,actual.symmetric_difference(expected)
 assert not list(root.rglob('*.pending'))
 assert checks['original']==checks['upscaled']
 assert len(unique)==len(expected)
 assert len(list(root.glob('*/manifests/*.json')))==len(expected)
 assert checks['original']+len(list(root.glob('*/Failed/*.json')))==140
 assert not list((stage/'enhance/pending').glob('*'))
 with (root/'index.html').open('r',encoding='utf8') as h: page=h.read()
 assert 'data:image' not in page.lower()
for home in [root.parents[1]/'Sunburst',stage]:
 for candidate in home.rglob('*.png'):
  if candidate.stat().st_size<300000:continue
  digest=hashlib.sha256(candidate.read_bytes()).hexdigest()
  if digest in unique:warnings.append((unique[digest],'outside copy',candidate.name))
print('All checks passed', dict(checks), 'unique',len(unique),'flags:', warnings)
