"""Build, verify and install two-file Pixie gameplay packages from the Iris workshop."""
import argparse
import json
import math
import os
from pathlib import Path
import shutil
import struct
import subprocess
import sys
import tempfile
import zipfile

import bundle
import generate
import recipe

ROOT = Path(__file__).resolve().parent
SCHEMA = 'iris-pixie/1'
MODEL, MAPPING = 'gameplay.glb', 'gameplay.json'
ACTIONS = {'Idle', 'Walk', 'Run', 'WalkBack', 'RunBack', 'StrafeLeft', 'StrafeRight',
           'RunStrafeLeft', 'RunStrafeRight', 'SitIdle', 'SitDown', 'StandUp', 'Wave'}
TURNS = {f'Turn{side}{angle}': sign*angle for side,sign in (('Left',-1),('Right',1))
         for angle in (20,45,90,180)}
LIMIT = 64 * 1024**2
PROFILES = ('original', 'play', 'focus', 'crowd')


def require(condition, message):
    if not condition:
        raise ValueError(message)


def engine_files(ident):
    prefix = 'assets/npcs/' + recipe.check_id(ident) + '/'
    return prefix + MODEL, prefix + MAPPING


def archive_name(ident, profile='original'):
    require(profile in PROFILES, 'Unknown Pixie profile')
    suffix = '' if profile == 'original' else '-' + profile
    return recipe.check_id(ident) + '-pixie' + suffix + '.zip'


def worker_python():
    # A clean workshop install already has NumPy in Blender's own interpreter.
    if os.environ.get('IRIS_PYTHON'):
        return str(Path(os.environ['IRIS_PYTHON']).resolve(strict=True))
    home = Path(generate.blender()).parent
    candidates = sorted(home.glob('5.*/python/bin/python.exe'), reverse=True)
    return str(candidates[0]) if candidates else sys.executable


def runtime_facts(data, config):
    require(28 <= len(data) <= LIMIT, 'Invalid model size')
    magic, version, size, n, kind = struct.unpack_from('<4s4I', data)
    require((magic, version, size, kind) == (b'glTF', 2, len(data), 0x4e4f534a)
            and n <= size-28, 'Invalid GLB header')
    doc = json.loads(data[20:20+n])
    length, chunk = struct.unpack_from('<I4s', data, 20+n)
    require(chunk == b'BIN\0' and length == size-n-28 and len(doc['buffers']) == 1
            and 0 <= length-doc['buffers'][0]['byteLength'] <= 3, 'Invalid embedded GLB buffer')
    require('uri' not in doc['buffers'][0] and not doc.get('extensionsRequired'),
            'Expected a self-contained workshop model')
    views = doc['bufferViews']
    for view in views:
        offset = view.get('byteOffset', 0)
        require(view['buffer'] == 0 and 0 <= offset < offset+view['byteLength'] <= length,
                'Invalid buffer view')
    images = []
    for image in doc.get('images', []):
        require('uri' not in image and image['mimeType'] in ('image/png','image/jpeg','image/webp'),
                'Expected an embedded Pixie texture')
        view = views[image['bufferView']]
        start = n+28+view.get('byteOffset', 0)
        images.append(bundle.sha(data[start:start+view['byteLength']]))
    nodes = doc['nodes']
    require(len(doc['skins']) == 1, 'Expected one skin')
    skin = doc['skins'][0]
    names = [nodes[i]['name'] for i in skin['joints']]
    require(len(names) == len(set(names)) == 64 and names[-2:] == ['eye.L', 'eye.R']
            and doc['accessors'][skin['inverseBindMatrices']]['count'] == 64, 'Invalid joint map')
    head = nodes[skin['joints'][names.index('head')]]
    require(set(skin['joints'][-2:]) <= set(head['children']), 'Detached eye joint')
    require(config['eyes']['joints'] == {'left':'eye.L', 'right':'eye.R'}
            and config['eyes']['jointIndices'] == {'eye.L':62, 'eye.R':63}, 'Invalid eye mapping')
    for key in ('yawDegrees','pitchDegrees','gazeYawDegrees','gazePitchDegrees'):
        low, high = config['eyes'][key]
        require(-180 <= low < 0 < high <= 180, 'Invalid gaze range')
    mask = config['masks']['wave']
    require('hand.R' in mask and set(mask) <= set(names) and all(0 < v <= 1 for v in mask.values()),
            'Invalid wave mask')
    require(len(config['seat']['standingRootOffset']) == 3 and
            all(math.isfinite(v) for v in config['seat']['standingRootOffset']), 'Invalid seat offset')
    meshes = doc['meshes']
    require({node['mesh'] for node in nodes if node.get('skin') == 0} == set(range(len(meshes))),
            'Expected skinned geometry')
    weights = sum(len(m.get('weights', [])) for m in meshes)
    require(weights == 21, 'Missing expression channels')
    textured = 0
    for mesh in meshes:
        for prim in mesh['primitives']:
            attrs = prim['attributes']
            require(prim.get('mode',4) == 4 and 'indices' in prim and
                    {'POSITION','NORMAL','JOINTS_0','WEIGHTS_0'} <= attrs.keys() and
                    'JOINTS_1' not in attrs, 'Unsupported skinned primitive')
            tex = doc['materials'][prim['material']].get('pbrMetallicRoughness',{}).get('baseColorTexture')
            if tex is not None:
                require('TEXCOORD_0' in attrs and tex.get('texCoord',0) == 0 and
                        0 <= doc['textures'][tex['index']]['source'] < len(images), 'Invalid base color mapping')
                textured += 1
    animations = doc['animations']
    require(len(animations) == 1+len(config['clips']) and animations[0]['name'] == config['referenceClip']
            and set(config['clips']) == {c['name'] for c in animations[1:]} == ACTIONS | TURNS.keys(),
            'Invalid gameplay clip list')
    for clip in animations:
        name = clip['name']
        require(clip['channels'] and clip['samplers'], 'Empty clip')
        targets = set()
        for ch in clip['channels']:
            target = ch['target']
            require(0 <= ch['sampler'] < len(clip['samplers']) and 0 <= target['node'] < len(nodes),
                    'Invalid animation target')
            targets.add(nodes[target['node']]['name'])
        if name == 'Wave':
            require(targets == set(mask), 'Wave mask does not match channels')
        duration = 0.
        for sampler in clip['samplers']:
            track = doc['accessors'][sampler['input']]
            require(sampler.get('interpolation','LINEAR') in ('LINEAR','STEP')
                    and track['type'] == 'SCALAR' and track['count'] >= 2, 'Unsupported sampler')
            duration = max(duration, track['max'][0])
        if name in ACTIONS or name in TURNS:
            spec = config['clips'][name]
            require(abs(spec['seconds']-duration) < 1e-5 and type(spec['loop']) is bool,
                    'Invalid clip metadata: '+name)
            if name in TURNS:
                curve = spec['rootYawDegrees']
                angle = TURNS[name]
                require(not spec['loop'] and len(curve) == round(duration*30)+1 and curve[0] == 0
                        and curve[-1] == angle and all((b-a)*angle >= 0 for a,b in zip(curve, curve[1:])),
                        'Invalid root motion: '+name)
                for side in ('L','R'):
                    intervals = spec['contactPhases'][side]
                    require(intervals and all(0 <= a < b <= 1 for a,b in intervals),
                            'Invalid foot contacts: '+name)
    return dict(bytes=len(data), sha256=bundle.sha(data), meshes=len(meshes), joints=len(names),
                morphWeights=weights, clips=len(animations), embeddedImages=images,
                texturedPrimitives=textured)


def validate(data, mapping):
    cfg = json.loads(mapping)
    model, _ = engine_files(cfg['id'])
    require(cfg['schema'] == SCHEMA and cfg['asset'] == MODEL and cfg['model'] == model,
            'Invalid gameplay mapping')
    require(cfg['runtime'] == runtime_facts(data, cfg), 'Gameplay GLB or metadata changed')
    return cfg


def contents(archive):
    with zipfile.ZipFile(archive) as z:
        files = z.infolist()
        require(len(files)==2 and files[0].file_size <= LIMIT and files[1].file_size <= 128*1024
                and all(e.compress_type in (0,8) and not e.flag_bits & 1 for e in files),
                'Invalid Pixie archive')
        mapping = z.read(files[1])
        ident = json.loads(mapping)['id']
        require(tuple(z.namelist()) == engine_files(ident), 'Invalid archive paths')
        data = z.read(files[0])
        return validate(data, mapping), data, mapping


def verify(path):
    return contents(path)[0]


def _bake(work, spec, original, source, digest):
    ident = spec['id']
    cmd = [worker_python(), '-I', '-B', str(ROOT/'pixie/build.py'), str(source), str(work), digest]
    run = subprocess.run(cmd, text=True, capture_output=True, timeout=240,
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if run.returncode:
        raise RuntimeError('Gameplay bake failed: '+(run.stderr or run.stdout)[-800:])
    data = (work/MODEL).read_bytes()
    cfg = json.loads((work/MAPPING).read_bytes())
    require(cfg['source']['sha256'] == digest == bundle.sha(source.read_bytes()), 'Source changed during bake')
    cfg.update(id=ident, schema=SCHEMA, model=engine_files(ident)[0],
               recipeSHA256=original['recipeSHA256'], markers=original['markers'])
    cfg['runtime'] = runtime_facts(data, cfg)
    if spec.get('reference'):
        from sunburst_source import EXPECTED
        require(cfg['runtime']['embeddedImages'] == [EXPECTED] and cfg['runtime']['texturedPrimitives'] == 4,
                'Sunburst texture is missing or changed')
    temp = work/archive_name(ident)
    with zipfile.ZipFile(temp, 'w') as z:
        for member, content in zip(engine_files(ident), (data,bundle.compact(cfg))):
            info = zipfile.ZipInfo(member)
            info.create_system = 3
            info.external_attr = 0o100644 << 16
            z.writestr(info,content,compress_type=zipfile.ZIP_DEFLATED,compresslevel=7)
    require(verify(temp) == cfg, 'Verification failed before publication')
    return temp


def _optimize(work, archive, profile):
    cfg = verify(archive)
    dest = work/'optimized'
    script = ROOT/'optimization/optimize.py'
    require(script.is_file() and shutil.which('node'), 'A otimização local requer Node.js e a pasta optimization do estúdio.')
    cmd = [worker_python(), '-I', '-B', str(script), '--profile', profile, '--archive', str(archive),
           '--output', str(dest)]
    run = subprocess.run(cmd, text=True, capture_output=True, timeout=240,
                         creationflags=getattr(subprocess,'CREATE_NO_WINDOW',0))
    if run.returncode:
        raise RuntimeError('Gameplay optimization failed: '+(run.stderr or run.stdout)[-800:])
    candidate = dest/archive_name(cfg['id'])
    result = verify(candidate)
    for key in ('bytes', 'sha256'):
        result['runtime'].pop(key)
        cfg['runtime'].pop(key)
    require(result == cfg, 'Optimization changed the gameplay mapping')
    return candidate


def export(actor, profile='original'):
    actor = Path(actor).resolve(strict=True)
    ident = recipe.check_id(actor.name)
    output = actor/archive_name(ident, profile)
    base = actor/archive_name(ident)
    source = actor/'actor.glb'
    for path in (actor/'recipe.json', actor/(ident+'.zip'), source, base, output):
        require(not path.is_symlink() and (not path.exists() or path.is_file()), 'Expected a regular actor file')
    spec = recipe.load(actor/'recipe.json')
    original = bundle.verify(actor/(ident+'.zip'))
    digest = bundle.sha(source.read_bytes())
    require(spec['id'] == original['id'] == ident and original['recipeSHA256'] == bundle.sha(bundle.compact(spec))
            and original['asset']['sha256'] == digest, 'The selected actor differs from its verified study')
    with tempfile.TemporaryDirectory(prefix='.pixie-', dir=actor) as tmp:
        work = Path(tmp)
        if profile != 'original' and base.exists():
            cfg = verify(base)
            require(cfg['id'] == ident and cfg['source']['sha256'] == digest and
                    cfg['recipeSHA256'] == original['recipeSHA256'], 'Existing gameplay archive differs from the study')
            temp = base
        else:
            temp = _bake(work, spec, original, source, digest)
        if profile != 'original':
            temp = _optimize(work, temp, profile)
        require(digest == bundle.sha(source.read_bytes()), 'Source changed during export')
        require(not output.is_symlink(), 'Output must be a regular file')
        if output.exists():
            existing = verify(output)
            require(existing['id'] == ident and existing['source']['sha256'] == digest,
                    'Existing export belongs to a different actor or source')
        os.replace(temp, output)
    return output


def install(archive, project):
    """Publish a validated pair. Never unpack arbitrary paths from a ZIP."""
    cfg, data, mapping = contents(archive)
    root = Path(project).resolve(strict=True)
    require((root/'CMakeLists.txt').is_file(), 'Select the Pixie game project root')
    base = root
    for name in ('assets','npcs'):
        base = base/name
        require(not base.is_symlink() and not os.path.isjunction(base), 'Refusing linked asset folder')
        base.mkdir(exist_ok=True)
        require(base.resolve() == base, 'Unexpected asset folder')
    target = base/cfg['id']
    require(not target.is_symlink() and not os.path.isjunction(target), 'Refusing linked actor folder')
    if target.exists():
        require(target.is_dir() and {f.name for f in target.iterdir()} == {MODEL,MAPPING}
                and all(f.is_file() and not f.is_symlink() for f in target.iterdir())
                and (target/MODEL).read_bytes() == data and (target/MAPPING).read_bytes() == mapping,
                'Destination has different files. Keep the old actor and use another identifier.')
        return target
    with tempfile.TemporaryDirectory(prefix='.iris-', dir=base) as tmp:
        staged = Path(tmp)/cfg['id']
        staged.mkdir()
        (staged/MODEL).write_bytes(data)
        (staged/MAPPING).write_bytes(mapping)
        validate((staged/MODEL).read_bytes(), (staged/MAPPING).read_bytes())
        staged.rename(target)
    return target


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    sub = parser.add_subparsers(dest='command', required=True)
    for command in ('export','verify','install'):
        p = sub.add_parser(command)
        p.add_argument('path', type=Path, help='Actor directory for export, otherwise the gameplay ZIP')
        if command=='export':
            p.add_argument('--profile', choices=PROFILES, default='original',
                           help='Local geometry profile. Original keeps the unmodified gameplay mesh.')
        if command=='install':
            p.add_argument('--project', required=True, type=Path)
    args = parser.parse_args()
    archive = export(args.path, args.profile) if args.command=='export' else args.path
    manifest = verify(archive)
    report = dict(archive=str(archive), archiveSHA256=bundle.sha(archive.read_bytes()),
                  files=engine_files(manifest['id']), runtime=manifest['runtime'])
    if args.command=='install':
        report['installed'] = str(install(archive,args.project))
    print(json.dumps(report, indent=2))
