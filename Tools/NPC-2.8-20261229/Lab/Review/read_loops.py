"""Read-only independent APNG decoder and timing check for local proofs."""
from pathlib import Path
from hashlib import sha256
import json
from PIL import Image

root = Path(__file__).resolve().parents[2]
loops = root / 'artifacts' / 'exports' / 'Loops'
proof = root / 'artifacts' / 'benchmarks' / 'Actor'
spec = json.loads((loops / 'index.json').read_text(encoding='utf8'))
summary = []
assert len(spec['loops']) == 8
for row in spec['loops']:
    clip = row['id']
    frame_hashes = json.loads((proof / (clip + '-frames.json')).read_text())
    with Image.open(loops / (clip + '.png')) as src:
        assert src.is_animated and src.n_frames == 120 and src.size == (512,768)
        assert src.info.get('loop') == 0
        matched, duration, clipped = 0, 0, 0
        for i in range(src.n_frames):
            src.seek(i)
            rgba = src.convert('RGBA')
            duration += src.info.get('duration', 0)
            digest = sha256(rgba.tobytes()).hexdigest()
            matched += int(digest == frame_hashes[i])
            x,y,r,b = rgba.getbbox()
            clipped += int(x <= 0 or y <= 0 or r == src.width or b == src.height)
        summary.append(dict(id=clip, matched=matched, seconds=round(duration/1000,4), clipped=clipped, count=src.n_frames))
        print(clip, matched, clipped, round(duration,2))
(proof / 'decoded.json').write_text(json.dumps(summary, indent=2), encoding='utf8')
assert all(x['count'] == x['matched'] == 120 and x['clipped'] == 0 and abs(x['seconds'] - 5) < 0.001 for x in summary)
