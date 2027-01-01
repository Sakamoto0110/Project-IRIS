"""Export the offline authoring files only. Exclude session and provider logs."""
import argparse
import sys
import re
from pathlib import Path
from zipfile import ZipFile, ZIP_DEFLATED
from hashlib import sha256
ROOT=Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))
from sunburst_source import source
docs = ROOT.parents[1] if (ROOT.parents[1]/'Violeta.md').is_file() else Path.home()/'dev/.Iris'
texture='reference/Sunburst/violeta-amethyst-up-2x-tta.png'
parts=['Abrir Iris.cmd','app.py','bundle.py','catalog.py','generate.py','recipe.py','sunburst_source.py']
parts.extend('recipes/'+name+'.json' for name in ('catalog-source','iris','lyra','mika','sol','violeta','violeta-api'))
parts.extend(['pixie_export.py', 'optimization/optimize.py', 'optimization/check.py',
              'optimization/simplify.mjs', 'optimization/stage.py',
              'optimization/vendor/meshoptimizer/meshopt_simplifier.js',
              'optimization/vendor/meshoptimizer/package.json',
              'optimization/vendor/meshoptimizer/LICENSE.md'])
for pattern in ('pixie/*.py','generator/*.py','generator/viewer/*.js','generator/viewer/*.html',
                'generator/viewer/*.css','studio/*.html','studio/*.css','studio/*.js'):
    parts.extend(str(p.relative_to(ROOT).as_posix()) for p in sorted(ROOT.glob(pattern)))
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--output',type=Path,default=ROOT/'Iris-Workshop.zip')
parser.add_argument('--docs', type=Path, default=docs)
parser.add_argument('--lumen', type=Path, default=Path.home()/'dev/Lumen')
options=parser.parse_args()
archive=options.output
DOC=options.docs/'Violeta.md'
actors=options.lumen/'cmake/IrisActors.cmake'
notice=options.lumen/'LICENSE'
iris_notice=options.docs/'LICENSE'
image=source()
inputs=[ROOT/path for path in parts]+[DOC, options.docs/'PixieExport.md', options.docs/'Geometry.md', actors, notice, iris_notice, image]
for item in inputs:
    if not item.is_file():
        parser.error(f'Missing local input: {item}')
def standalone(text):
    """Keep links only to documents and helpers present in the archive."""
    links={'Violeta.md':'README.md', 'Geometry.md':'Geometry.md',
           '../Lumen/cmake/IrisActors.cmake':'cmake/IrisActors.cmake'}
    def replace(match):
        label, path = match.groups()
        if path.startswith('https://github.com/Sakamoto0110/Lumen/blob/') and path.endswith('/cmake/IrisActors.cmake'):
            return f'[{label}](cmake/IrisActors.cmake)'
        return f'[{label}]({links[path]})' if path in links else label
    return re.sub(r'\[([^]]+)\]\(([^)]+)\)',replace,text)


with ZipFile(archive,'w',compression=ZIP_DEFLATED,compresslevel=7) as z:
    for path in parts:z.write(ROOT/path,'Iris-Workshop/'+path)
    z.write(image,'Iris-Workshop/'+texture)
    z.writestr('Iris-Workshop/README.md',standalone(DOC.read_text(encoding='utf-8')))
    handoff=DOC.with_name('PixieExport.md').read_text(encoding='utf-8')
    z.writestr('Iris-Workshop/PixieExport.md',standalone(handoff))
    geometry=DOC.with_name('Geometry.md').read_text(encoding='utf8').split('## Historical geometry study')[0]
    geometry=standalone(geometry)
    geometry=geometry.replace('Run `python -B optimization/quality/review.py` and `python -B optimization/quality/audit.py` to recheck the recorded release.', 'The release gallery, test harness and game package are available separately in the original workshop.')
    z.writestr('Iris-Workshop/Geometry.md',geometry)
    z.write(actors,'Iris-Workshop/cmake/IrisActors.cmake')
    z.write(iris_notice,'Iris-Workshop/LICENSE')
    z.write(notice,'Iris-Workshop/LICENSE-Lumen.txt')
with ZipFile(archive) as z:
    assert z.testzip() is None and len(z.namelist())==len(set(parts))+7
print(archive,archive.stat().st_size,sha256(archive.read_bytes()).hexdigest())
