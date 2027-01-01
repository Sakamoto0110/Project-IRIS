"""Build the offline release viewer from verified matched renders."""
from pathlib import Path
from hashlib import sha256
import json

ROOT = Path(__file__).resolve().parents[1] / 'release'


def read(path):
    return json.loads(path.read_bytes())


def collect():
    output = {}
    for folder in ('play', 'focus', 'crowd', 'styles'):
        base = ROOT / folder / 'views'
        for actor, summary in read(base / 'summary.json').items():
            path = base / actor
            original = read(path / 'reference/render.json')
            variant = read(path / 'candidate/render.json')
            if summary['ref'] != original['sha256'] or summary['candidate'] != variant['sha256']:
                raise ValueError('Unexpected geometry')
            views = {}
            for entry in summary['comparisons']:
                name = entry['id']
                for side,metadata in [('reference', original), ('candidate', variant)]:
                    data = (path / side / (name+'.png')).read_bytes()
                    if sha256(data).hexdigest() != metadata['views'][name]['pngHash']:
                        raise ValueError('Mismatched render')
                a, b = (item['views'][name] for item in [original,variant])
                if any(a[k] != b[k] for k in ('center','poseHash','width','height','tilt','yaw','zoom')):
                    raise ValueError('Mismatched comparison')
                views[name] = [entry['silhouetteIoU'],entry['meanAbsoluteError'],a['width'],a['height']]
            record = output.setdefault(actor, {})
            record['play' if folder == 'styles' else folder] = dict(path=path.relative_to(ROOT).as_posix(),
                  a=summary['before'], b=summary['after'], views=views)
    return output


if __name__ == '__main__':
    records = collect()
    template = Path(__file__).with_name('review.html.in').read_text(encoding='utf8')
    (ROOT / 'index.html').write_text(template.replace('__REPORT__',json.dumps(records)), encoding='utf8')
    print(sum(len(x['views']) for item in records.values() for x in item.values()), 'paired views')
