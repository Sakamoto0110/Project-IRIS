"""Create separate, ordinary GLB 2.0 variants of Iris workshop actors and the reference study."""
from pathlib import Path
import argparse
import base64
import contextlib
import hashlib
import json
import shutil
import subprocess
import tempfile
import sys
import zipfile

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent))
from pixie.glb import Glb
import pixie_export

ACTORS = ('violeta-api/gameplay', 'iris-gameplay/Iris-gameplay')
STUDY = 'NPC-2.8-20261229/Depth/Iris-depth'
REALTIME = ('focus', 'play', 'crowd')
# The tolerances are meshoptimizer's local absolute error metric, not pixel guarantees.
PROFILES = {
    'close': {},
    'game': {'04': (.38, .00036), '05': (.42, .00030), '07': (.63, .00026),
             '09': (.68, .00024), '12': (.68, .00028)},
    'distance': {'03': (.42, .00055), '04': (.19, .0009), '05': (.21, .00080),
                 '06': (.56, .00055), '07': (.37, .00065), '08': (.58, .00048),
                 '09': (.40, .00055), '12': (.40, .00060)},
    # Families come from the workshop, never from the character identifier.
    # Keep facial surfaces exact for play and focus. Crowd samples the morph fields.
    'focus': {'03': (.60, .00028), '04': (.38, .00028), '05': (.42, .00023),
              '06': (.56, .00033), '07': (.42, .00032), '08': (.44, .00032),
              '09': (.49, .00032), '10': (.58, .00031), '11': (.46, .00032),
              '12': (.46, .00038)},
    'play': {'03': (.29, .00080), '04': (.145, .0012), '05': (.17, .0011),
             '06': (.35, .00072), '07': (.24, .00095), '08': (.28, .00093),
             '09': (.23, .0010), '10': (.33, .00076), '11': (.21, .00092),
             '12': (.24, .0012)},
    'crowd': {'01': (.21, .00068), '02': (.24, .00026),
              '03': (.14, .0016), '04': (.075, .0022), '05': (.09, .0019),
              '06': (.22, .0014), '07': (.13, .0019), '08': (.16, .0017),
              '09': (.12, .0019), '10': (.19, .00145), '11': (.11, .0019),
              '12': (.14, .0021)}
}


def surface_policy(profile, family, material):
    settings = PROFILES[profile].get(family)
    if not settings or profile not in REALTIME:
        return settings
    name = material.get('name', '').lower().split('/')[-1].strip()
    # Accent tubes can be thinner than the geometric error of the underlying
    # surface. Preserve short highlights and avoid folding trim into the fabric.
    if family in ('04', '05') and any(x in name for x in ('honey', 'glint', 'light', 'edge')):
        return None if profile == 'focus' else ((.62, .00024) if profile == 'play' else (.28, .00058))
    if profile == 'play':
        if family in ('04', '05'):
            return (.21, .00058) if family == '04' else (.26, .00049)
        if family == '11':
            return (.44, .00032) if 'lace' in name else (.27, .00056)
        if any(x in name for x in ('seam', 'trim', 'edge', 'shine', 'welt')):
            return (.40, .00043)
        if family == '09' and 'baseColorTexture' in material.get('pbrMetallicRoughness', {}):
            return (.30, .0006)
    if profile == 'focus' and ('lace' in name or 'seam' in name):
        return (.69, .00018)
    return settings


def encode(a):
    return base64.b64encode(a.tobytes()).decode('ascii')


@contextlib.contextmanager
def simplifier():
    with subprocess.Popen(['node', str(HERE / 'simplify.mjs')], stdin=subprocess.PIPE,
                          stdout=subprocess.PIPE, text=True, encoding='ascii') as worker:
        try:
            yield worker
        finally:
            worker.stdin.close()
            if worker.wait(timeout=15):
                raise RuntimeError('Mesh simplifier failed')


def reduce_indices(worker, arrays, ix, settings, realtime=False, deltas=()):
    keep, tolerance = settings
    # Encode each joint as its own continuous weight field. Joint indices themselves
    # must never be interpolated as a scalar attribute.
    joints = arrays['JOINTS_0']
    w = arrays['WEIGHTS_0']
    bones = np.unique(joints[w > 0])
    if w.dtype != np.float32:
        raise ValueError('Unexpected joint weights')
    if len(bones) > 29:
        return ix, 0.  # Avoid approximating a high-dimensional skin palette.
    data = [arrays['NORMAL']]
    weights = [0.0012 if realtime else 0.0015] * 3
    if 'TEXCOORD_0' in arrays:
        # Preserve gradients of the original texture projection across folds.
        # The worker also locks all open edges, including UV island boundaries.
        data.append(arrays['TEXCOORD_0'])
        weights.extend([.28, .28])
    if len(bones) > 1:
        data += [np.sum(np.where(joints == b, w, 0), axis=1, keepdims=True) for b in bones]
        weights += [0.07] * len(bones)
    # Facial layers can share positions at rest and differ when animated.
    # Project the complete displacement field onto its leading directions so
    # even ten simultaneous expression channels fit the worker's 32 columns.
    if deltas:
        field = np.hstack(deltas).astype(float)
        field -= field.mean(axis=0)
        values, vectors = np.linalg.eigh(field.T @ field)
        axes = np.flatnonzero(values > 1e-16)
        if len(weights) >= 32:
            return ix, 0.
        if axes.size:
            basis = vectors[:, axes[-(32-len(weights)):]]
            data.append(field @ basis)
            weights.extend([1.] * basis.shape[1])
    if len(weights) > 32:
        return ix, 0.
    job = dict(positions=encode(arrays['POSITION'].astype('<f4')), indices=encode(ix.astype('<u4')),
               attributes=encode(np.hstack(data).astype('<f4')), weights=weights,
               target=max(32, int(len(ix) // 3 * keep)), tolerance=tolerance)
    worker.stdin.write(json.dumps(job) + '\n')
    worker.stdin.flush()
    response = json.loads(worker.stdout.readline())
    reduced = np.frombuffer(base64.b64decode(response['indices']), dtype='<u4')
    if len(reduced) % 3 or not 0 < len(reduced) <= len(ix) or max(reduced) >= len(arrays['POSITION']):
        raise ValueError('Invalid index reduction')
    return reduced, response['error']


def weld(arrays, ix):
    # Group by the complete binary record. A seam, crease or different influence
    # requires a distinct vertex even if the positions are identical.
    keys = np.hstack([np.ascontiguousarray(a).view(np.uint8) for a in arrays.values()])
    keys = keys.view(np.dtype((np.void, keys.shape[1]))).ravel()
    _, first, inv = np.unique(keys, return_index=True, return_inverse=True)
    if len(first) == len(keys):
        return arrays, ix
    order = np.argsort(first)
    remap = np.argsort(order)[inv.ravel()]
    return {k: a[first[order]] for k, a in arrays.items()}, remap[ix]


def compact(g):
    # Discard only orphaned accessors and views, retaining sparse morphs, all
    # animation samples and embedded images. No extension-based compression.
    j = g.json
    refs = []
    for m in j['meshes']:
        for p in m['primitives']:
            refs.append((p, 'indices'))
            for d in [p['attributes'], *p.get('targets', [])]:
                refs.extend((d, k) for k in d)
    refs.extend((s, 'inverseBindMatrices') for s in j['skins'])
    for clip in j['animations']:
        refs.extend((s, k) for s in clip['samplers'] for k in ('input', 'output'))
    ids = sorted({d[k] for d, k in refs})
    new = {i: n for n, i in enumerate(ids)}
    j['accessors'] = [j['accessors'][i] for i in ids]
    for d, k in refs:
        d[k] = new[d[k]]
    refs = list(j.get('images', []))
    for a in j['accessors']:
        if 'bufferView' in a:
            refs.append(a)
        if 'sparse' in a:
            refs.extend([a['sparse']['indices'], a['sparse']['values']])
    blob, views, mapping = bytearray(), [], {}
    for i in sorted({d['bufferView'] for d in refs}):
        src = j['bufferViews'][i]
        if src['buffer'] or 'extensions' in src:
            raise ValueError('Only ordinary single-buffer views are supported')
        begin = src.get('byteOffset', 0)
        blob.extend(b'\0' * (-len(blob) % 4))
        mapping[i] = len(views)
        views.append({**src, 'byteOffset':len(blob)})
        blob.extend(g.bin[begin:begin + src['byteLength']])
    for d in refs:
        d['bufferView'] = mapping[d['bufferView']]
    j['bufferViews'], g.bin = views, blob


def transform(source, dest, profile, worker):
    g = Glb(source)
    if (len(g.joints), len(g.json['animations'])) not in ((64, 22), (62, 1)):
        raise ValueError('Expected an Iris gameplay rig or the original study')
    realtime = profile in REALTIME
    rows = []
    for mesh in g.json['meshes']:
        family = mesh['name'].split(' ')[0]
        row = dict(mesh=mesh['name'], triangles=0, vertices=0, outputTriangles=0, outputVertices=0, error=0)
        for p in mesh['primitives']:
            attrs = p['attributes']
            idx = g.read(p['indices']).ravel()
            size = g.json['accessors'][attrs['POSITION']]['count']
            row['vertices'] += size
            row['triangles'] += len(idx)//3
            mat = g.json['materials'][p['material']]
            textured = 'texture' in json.dumps(mat).lower()
            settings = surface_policy(profile, family, mat)
            morphs = p.get('targets', [])
            adjust_face = (profile == 'crowd' and family in ('01', '02') and not textured
                           and all(set(t) == {'POSITION'} for t in morphs)
                           and 'TEXCOORD_0' not in attrs)
            if (morphs and not adjust_face) or (textured and not (realtime and settings)):
                row['outputVertices'] += size
                row['outputTriangles'] += len(idx)//3
                continue
            arrays = {k:g.read(v) for k,v in attrs.items() if textured or k != 'TEXCOORD_0'}
            fields = {'POSITION','NORMAL','JOINTS_0','WEIGHTS_0'}
            if textured:
                fields.add('TEXCOORD_0')
            if set(arrays) != fields or p.get('mode',4) != 4:
                raise ValueError('Unexpected primitive layout')
            deltas = [g.read(t['POSITION']) for t in morphs]
            if morphs:
                ix = idx  # No welding across different facial displacements.
            else:
                arrays, ix = weld(arrays, idx)
            if settings and len(ix) >= 600:
                ix, err = reduce_indices(worker, arrays, ix, settings, realtime, deltas)
                row['error'] = max(row['error'], err)
            used, inverse = np.unique(ix, return_inverse=True)
            if len(used) != size or len(idx) != len(ix) or len(attrs) != len(arrays):
                p['attributes'] = {k:g.append(a[used], g.json['accessors'][attrs[k]]['type'],
                                              k == 'POSITION', 34962) for k, a in arrays.items()}
                p['indices'] = g.append(inverse.reshape(-1,1).astype(idx.dtype), 'SCALAR', target=34963)
                for target, delta in zip(morphs, deltas):
                    target['POSITION'] = g.append(delta[used], 'VEC3', bounds=True)
            row['outputTriangles'] += len(ix)//3
            row['outputVertices'] += len(used)
        rows.append(row)
    compact(g)
    dest.parent.mkdir(parents=True, exist_ok=True)
    g.save(dest)
    return rows

def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def build(base, output, profile, actors=ACTORS):
    from check import verify
    if output.exists() or output.resolve().is_relative_to(base.resolve()):
        raise ValueError('Use a new destination outside the input tree')
    out = {}
    with simplifier() as worker:
        for actor in actors:
            source = base / (actor + '.glb')
            target = output / 'assets/npcs' / (actor + '.glb')
            rows = transform(source, target, profile, worker)
            mapping = target.with_suffix('.json')
            workshop = actor not in ('iris-gameplay/Iris-gameplay', STUDY)
            if workshop:
                cfg = pixie_export.validate(source.read_bytes(), source.with_suffix('.json').read_bytes())
                if actor != cfg['id'] + '/gameplay':
                    raise ValueError('The mapping belongs to another actor')
                cfg['runtime'] = pixie_export.runtime_facts(target.read_bytes(), cfg)
                mapping.write_text(json.dumps(cfg, ensure_ascii=False, separators=(',',':')), encoding='utf8')
            elif actor != STUDY:
                shutil.copyfile(source.with_suffix('.json'), mapping)
            # Never publish a variant that fails structural or deformation checks.
            verify(source, target, profile)
            if workshop:
                zpath = output / (cfg['id'] + '-pixie.zip')
                with zipfile.ZipFile(zpath, 'x', compression=zipfile.ZIP_DEFLATED) as z:
                    for f in (target, mapping):
                        entry = zipfile.ZipInfo(f.relative_to(output).as_posix())
                        z.writestr(entry, f.read_bytes(), compress_type=zipfile.ZIP_DEFLATED)
                pixie_export.verify(zpath)
            summary = {k:sum(r[k] for r in rows) for k in ('triangles','vertices','outputTriangles','outputVertices')}
            print(actor, summary, flush=True)
            out[actor] = dict(**summary, bytes=source.stat().st_size, outputBytes=target.stat().st_size,
                              before=digest(source), after=digest(target), profile=profile, meshes=rows)
    (output/'stats.json').write_text(json.dumps(out, ensure_ascii=False, indent=2), encoding='utf8')


if __name__ == '__main__':
    parser = argparse.ArgumentParser(description=__doc__)
    group = parser.add_mutually_exclusive_group()
    group.add_argument('--input', type=Path, default=Path.home()/'dev/Lumen/assets/npcs')
    group.add_argument('--archive', type=Path, help='Verified workshop gameplay ZIP for one actor')
    parser.add_argument('--profile', choices=PROFILES, default='play')
    parser.add_argument('--actor', action='append', help='Workshop actor ID in the input NPC root. Repeat to select several.')
    parser.add_argument('--bridge', action='store_true', help='Include all three actors, including the 62-joint original.')
    parser.add_argument('--output', type=Path, required=True)
    args = parser.parse_args()
    if sum(map(bool, (args.archive, args.actor, args.bridge))) > 1:
        parser.error('Select one of --archive, --actor or --bridge')
    if args.archive:
        cfg, model, mapping = pixie_export.contents(args.archive)
        with tempfile.TemporaryDirectory(prefix='iris-lod-') as temp:
            base = Path(temp)
            pair = base / cfg['id']
            pair.mkdir()
            (pair / 'gameplay.glb').write_bytes(model)
            (pair / 'gameplay.json').write_bytes(mapping)
            build(base, args.output, args.profile, [cfg['id'] + '/gameplay'])
    else:
        actors = (*ACTORS, STUDY) if args.bridge else ACTORS
        if args.actor:
            actors = list(dict.fromkeys(pixie_export.recipe.check_id(name) + '/gameplay' for name in args.actor))
        build(args.input, args.output, args.profile, actors)
