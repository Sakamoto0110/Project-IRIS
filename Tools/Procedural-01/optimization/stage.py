"""Stage or verify a separate Lumen DevOps build from optimize.py --bridge output.

    python -B stage.py --variants trials/first --dry-run
    python -B stage.py --variants trials/first --output <new-directory>
    python -B stage.py --variants trials/first --verify <staged-directory>

The distribution remains local and private. Only manifest files are copied.
No optimizer report, benchmark executable or workshop file ships with the game.
"""
import argparse
import hashlib
import json
import ntpath
from pathlib import Path, PureWindowsPath
import shutil
import struct
import sys
import tempfile

sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import pixie_export

MANIFEST = 'pixie-test-build.json'
DEFAULT = Path.home() / 'dev/Lumen/build/iris-0.8.0.0/DevOps'
STUDY = 'NPC-2.8-20261229/Depth/Iris-depth'
IRIS = 'iris-gameplay/Iris-gameplay'
VIOLETA = 'violeta-api/gameplay'
ACTORS = (STUDY, IRIS, VIOLETA)
MODELS = {actor: f'assets/npcs/{actor}.glb' for actor in ACTORS}
IRIS_MAP = f'assets/npcs/{IRIS}.json'
VIOLETA_MAP = f'assets/npcs/{VIOLETA}.json'
REPLACE = {*MODELS.values(), VIOLETA_MAP}
is_reserved = getattr(ntpath, 'isreserved', lambda part: PureWindowsPath(part).is_reserved())


def require(ok, message):
    if not ok:
        raise ValueError(message)


def unique_keys(pairs):
    obj = dict(pairs)
    require(len(obj) == len(pairs), 'Duplicate JSON key')
    return obj


def read(path):
    return json.loads(path.read_bytes(), object_pairs_hook=unique_keys)


def regular(root, name):
    """Accept only canonical relative package paths, including on Windows."""
    path = root
    for part in name.split('/'):
        require(part and part[-1] not in '. ' and not is_reserved(part)
                and not any(ord(c) < 32 or c in '<>:"\\|?*' for c in part),
                f'Unsafe package path {name!r}')
        path = path / part
        require(not path.is_symlink() and not getattr(path, 'is_junction', lambda: False)(),
                f'Linked package path {path}')
    require(path.is_file() and path.resolve(strict=True).is_relative_to(root), f'Invalid file {path}')
    return path


def fingerprint(path):
    digest = hashlib.sha256()
    with path.open('rb') as stream:
        for chunk in iter(lambda: stream.read(1024 * 1024), b''):
            digest.update(chunk)
    return path.stat().st_size, digest.hexdigest()


def validate_mapping(base, variants, stats):
    # The study is a 62-joint reference. Its authored digest remains in the
    # gameplay mapping even when the runtime study is a geometry derivative.
    mapping = regular(variants, IRIS_MAP)
    require(mapping.read_bytes() == (base / IRIS_MAP).read_bytes(), 'Iris mapping changed')
    iris = read(mapping)
    require(iris['asset'] == 'Iris-gameplay.glb' and iris['source']['path'] == MODELS[STUDY]
            and iris['source']['sha256'] == stats[STUDY]['before'], 'Wrong Iris study provenance')
    old = None
    for root in (base, variants):
        pixie_export.runtime_facts((root / MODELS[IRIS]).read_bytes(), iris)
        cfg = pixie_export.validate((root / MODELS[VIOLETA]).read_bytes(), (root / VIOLETA_MAP).read_bytes())
        require(cfg['model'] == MODELS[VIOLETA], 'Unexpected Violeta model')
        for key in ('bytes', 'sha256'):
            del cfg['runtime'][key]
        require(old is None or old == cfg, 'Violeta mapping or texture changed')
        old = cfg
        data = (root / MODELS[STUDY]).read_bytes()
        magic, version, size, count, kind = struct.unpack_from('<4s4I', data)
        require((magic, version, size, kind) == (b'glTF', 2, len(data), 0x4e4f534a)
                and count <= size - 28, 'Bad Iris study header')
        study = json.loads(data[20:20+count])
        require(len(study['skins']) == 1 and len(study['skins'][0]['joints']) == 62
                and len(study['animations']) == 1 and study['animations'][0]['name'] == iris['referenceClip']
                and sum(len(m.get('weights', [])) for m in study['meshes']) == 21,
                'Unexpected Iris study rig')


def plan(base, variants):
    doc = read(regular(base, MANIFEST))
    require((doc['format'], doc['version'], doc['profile'], doc['distributionClass']) ==
            ('pixie-test-build', 1, 'local-development', 'local-private')
            and doc['development'] is True and doc['player'] == 'Lumen.exe'
            and doc['project'] == 'Lumen.pixie', 'Expected a private Lumen DevOps build')
    stats = read(regular(variants, 'stats.json'))
    require(set(stats) == set(ACTORS), 'Expected exactly three actors from optimize.py --bridge')
    inputs = {}
    seen = {MANIFEST.casefold()}
    entries = {}
    for row in doc['files']:
        name = row['path']
        require(name.casefold() not in seen, f'Duplicate manifest path {name}')
        seen.add(name.casefold())
        src = regular(base, name)
        require(fingerprint(src) == (row['size'], row['sha256']), f'Stale DevOps file {name}')
        inputs[name] = src
        entries[name] = row
    require(entries['Lumen.exe']['role'] == 'player' and entries['Lumen.pixie']['role'] == 'project'
            and entries['pixie.dll']['role'] == 'runtime', 'Incomplete DevOps package')
    project = read(inputs['Lumen.pixie'])
    require(entries[project['startScene']]['role'] == 'scene', 'Missing start scene')
    for name in REPLACE | {IRIS_MAP}:
        require(entries[name]['role'] == 'asset', f'Invalid asset role for {name}')
    for actor, name in MODELS.items():
        row, info = entries[name], stats[actor]
        require((row['size'], row['sha256']) == (info['bytes'], info['before']),
                f'Optimizer input does not match DevOps for {name}')
    for name in REPLACE:
        src = regular(variants, name)
        size, sha = fingerprint(src)
        if name.endswith('.glb'):
            info = stats[name[len('assets/npcs/'):-4]]
            require((size, sha) == (info['outputBytes'], info['after']), f'Stale optimizer output {name}')
        entries[name].update(size=size, sha256=sha)
        inputs[name] = src
    validate_mapping(base, variants, stats)
    return doc, inputs


def verify(root, expected):
    require(read(regular(root, MANIFEST)) == expected, 'Staged manifest differs from verified inputs')
    names = {row['path'] for row in expected['files']} | {MANIFEST}
    actual = {p.relative_to(root).as_posix() for p in root.rglob('*') if not p.is_dir()}
    require(actual == names, f'Unexpected or missing package files {sorted(actual ^ names)}')
    for row in expected['files']:
        path = regular(root, row['path'])
        require(fingerprint(path) == (row['size'], row['sha256']), f'Stale staged file {path}')


def stage(dst, doc, inputs):
    require(not dst.exists() and not dst.is_symlink(), f'Use a new destination, found {dst}')
    dst.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(prefix='.iris-stage-', dir=dst.parent) as tmp:
        root = Path(tmp) / 'package'
        for name, src in inputs.items():
            target = root / name
            target.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(src, target)
        (root / MANIFEST).write_text(json.dumps(doc, indent=2) + '\n', encoding='utf-8')
        verify(root, doc)
        root.rename(dst)


def main():
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument('--base', type=Path, default=DEFAULT)
    parser.add_argument('--variants', type=Path, required=True, help='Directory containing stats.json and assets/')
    mode = parser.add_mutually_exclusive_group(required=True)
    mode.add_argument('--dry-run', action='store_true', help='Validate all inputs without writing files')
    mode.add_argument('--output', type=Path, help='Create a new package directory')
    mode.add_argument('--verify', type=Path, help='Check an existing derivative against both inputs')
    args = parser.parse_args()
    try:
        base, variants = args.base.resolve(strict=True), args.variants.resolve(strict=True)
        doc, inputs = plan(base, variants)
        if args.output:
            require(not args.output.is_symlink(), 'Destination must not be a link')
            dst = args.output.resolve()
            require(not any(dst.is_relative_to(p) for p in (base, variants)), 'Destination inside an input tree')
            stage(dst, doc, inputs)
            print('Staged', dst)
        if args.verify:
            verify(args.verify.resolve(strict=True), doc)
            print('Verified', args.verify)
        print(f'Validated {len(inputs)} manifest files and {len(ACTORS)} actor variants')
    except (OSError, ValueError, TypeError, IndexError, KeyError, struct.error) as exc:
        parser.error(str(exc))


if __name__ == '__main__':
    main()
