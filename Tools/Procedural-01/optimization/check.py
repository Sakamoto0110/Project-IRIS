"""Check semantic preservation in a complete Iris GLB variant, independently of its preview."""
from pathlib import Path
import argparse
import copy
import json
import numpy as np
from optimize import Glb, digest, pixie_export, REALTIME, STUDY, surface_policy, weld

def check(ok, label):
    if not ok:
        raise ValueError(label)


def immutable(g):
    j = copy.deepcopy(g.json)
    for key in ['accessors', 'bufferViews', 'buffers', 'meshes']:
        del j[key]
    def payload(k):
        return g.read(k).tobytes()
    for skin in j['skins']:
        skin['inverseBindMatrices'] = payload(skin['inverseBindMatrices'])
    for a in j['animations']:
        for s in a['samplers']:
            for key in ('input','output'):
                s[key] = payload(s[key])
    for im in j.get('images',[]):
        view = g.json['bufferViews'][im.pop('bufferView')]
        start = view.get('byteOffset',0)
        im['bytes'] = g.bin[start:start+view['byteLength']]
    return j


def edges(g,p):
    ix = g.read(p['indices']).ravel()
    check(ix.size%3 == 0, 'Triangles required')
    attr = {key:g.read(i) for key,i in p['attributes'].items()}
    check(max(ix) < len(attr['POSITION']), 'Index out of range')
    for key,a in attr.items():
        check(len(a)==len(attr['POSITION']) and np.isfinite(a).all(), 'Attribute '+key)
    return ix, attr


def records(attributes, fields):
    raw = np.hstack([np.ascontiguousarray(attributes[k]).view(np.uint8) for k in sorted(fields, key=str)])
    return raw.view(np.dtype((np.void, raw.shape[1]))).ravel()


def boundary(tris):
    directed = np.concatenate((tris[:, :2], tris[:, 1:], tris[:, (2, 0)]))
    edges, count = np.unique(np.sort(directed, axis=1), axis=0, return_counts=True)
    return edges[count == 1]


def geometry(u, ix, v, iy, tag):
    # Match entire vertices. Every surviving position keeps its own UV, normal
    # and bone palette, even at a seam with multiple coincident records.
    full, orig = weld({k:u[k] for k in v}, ix)
    keys = records(full, v)
    order = np.argsort(keys)
    subset = records(v, v)
    loc = np.searchsorted(keys[order], subset)
    check(np.all(loc < len(order)), 'New vertex data '+tag)
    remap = order[loc]
    check(np.array_equal(keys[remap], subset), 'Attribute drift '+tag)
    check(np.array_equal(boundary(orig.reshape(-1,3)), boundary(remap[iy].reshape(-1,3))),
          'Open edge changed '+tag)


def verify(source, dest, profile):
    a, b = Glb(source), Glb(dest)
    check(immutable(a)==immutable(b), 'Rig, clips, material or image content differs')
    for m,n in zip(a.json['meshes'],b.json['meshes'],strict=True):
        tag = m['name']
        check({k:v for k,v in m.items() if k!='primitives'}==
              {k:v for k,v in n.items() if k!='primitives'}, tag)
        for p,q in zip(m['primitives'],n['primitives'],strict=True):
            check(p['material']==q['material'], 'Material reassigned')
            ix,u = edges(a,p)
            iy,v = edges(b,q)
            mat = a.json['materials'][p['material']]
            textured = 'texture' in json.dumps(mat).lower()
            expected = set(u)
            if not textured and not p.get('targets'):
                expected.discard('TEXCOORD_0')
            check(set(v)==expected, 'Unexpected field removal')
            settings = surface_policy(profile, tag.split(' ')[0], mat)
            face_lod = profile == 'crowd' and tag.startswith(('01 ', '02 ')) and not textured
            preserved = not settings or (p.get('targets') and not face_lod) or (textured and profile not in REALTIME)
            for i,(src,dst) in enumerate(zip(p.get('targets',[]),q.get('targets',[]),strict=True)):
                check(src.keys()==dst.keys(), 'Morph set '+tag)
                for k in src:
                    before, after = a.read(src[k]), b.read(dst[k])
                    check(len(after)==len(v['POSITION']) and np.isfinite(after).all(), 'Malformed morph '+tag)
                    if not face_lod:
                        check(before.tobytes()==after.tobytes(), 'Morph payload '+tag)
                    else:
                        check(not np.any(before) or np.any(after),'Empty expression '+tag)
                        u[i,k] = before
                        v[i,k] = after
            check(p.get('mode', 4) == q.get('mode', 4) == 4 and len(iy)>0, 'Invalid geometry')
            if not preserved:
                geometry(u, ix, v, iy, tag)
            if preserved:
                check(len(ix)==len(iy) and all(u[k][ix].tobytes()==v[k][iy].tobytes() for k in v),
                      'Corner attributes differ: '+tag)
            check(len(iy)<=len(ix), 'New triangles')
            tri = v['POSITION'][iy.reshape(-1,3)].astype(float)
            area = np.cross(tri[:,1]-tri[:,0],tri[:,2]-tri[:,0])
            check(np.all(np.sum(area*area,axis=1)>0),'Degenerate '+tag)
    check(np.array_equal(a.inverse_bind(),b.inverse_bind()),'Bind transforms')
    if source.as_posix().endswith(STUDY+'.glb'):
        check(len(b.joints)==62 and len(b.json['animations'])==1, 'Reference rig')
        return
    old = json.loads(source.with_suffix('.json').read_bytes())
    new = json.loads(dest.with_suffix('.json').read_bytes())
    if 'runtime' in old:
        pixie_export.validate(dest.read_bytes(),dest.with_suffix('.json').read_bytes())
        for d in (old,new):
            for key in ('sha256','bytes'):
                del d['runtime'][key]
    check(old==new,'Mapping changed')


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument('output', type=Path)
    parser.add_argument('--input', type=Path,default=Path.home()/'dev/Lumen/assets/npcs')
    args=parser.parse_args()
    for actor, info in json.loads((args.output/'stats.json').read_bytes()).items():
        before=args.input/(actor+'.glb')
        after=args.output/'assets/npcs'/(actor+'.glb')
        check(digest(before)==info['before'] and digest(after)==info['after'], 'Provenance')
        verify(before, after, info['profile'])
        print('PASS', info['profile'], actor)

if __name__=='__main__':
    main()
