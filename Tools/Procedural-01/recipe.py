"""Shared, dependency-free character contract for the studio and Blender."""
import json
import math
import re
from pathlib import Path

ROOT = Path(__file__).resolve().parent
ART = ROOT / 'artifacts'
ID = re.compile('[a-z][a-z0-9-]{1,30}')
RESERVED = set('aux con nul prn'.split()) | {k+str(i) for k in ('com','lpt') for i in range(1,10)}
COLORS = ('hair','eyes','skin','fur','top','bottom','accent')
STYLES = {'hairStyle': ('bob','pixie','ponytail','braids'),
          'outfit': ('casual','flight','varsity','atelier','blazer')}
LIMITS = {'seed': (0,999999), 'heightCm': (152,188), 'build': (.9,1.12),
          'faceWidth': (.93,1.07), 'eyeSize': (.9,1.1), 'earSize': (.8,1.2),
          'tailLength': (.75,1.2)}

def check_id(value):
    if not isinstance(value,str) or not ID.fullmatch(value) or value in RESERVED:
        raise ValueError('Use 2–31 lowercase letters, digits and dashes, starting with a letter.')
    return value

def validate(data):
    if not isinstance(data,dict): raise ValueError('Expected a JSON object')
    keys = {'id', *COLORS, *STYLES, *LIMITS}
    if 'reference' in data:
        keys.add('reference')
        if data['reference']!='violeta-sunburst' or data.get('outfit')!='blazer':
            raise ValueError('The Sunburst uniform requires the blazer family.')
        if any(str(data.get(k)).lower()!=v for k,v in [('top','#4a4a52'),('bottom','#4a4a52'),('accent','#7a4ba3')]):
            raise ValueError('Use the graphite and purple palette for the Sunburst uniform.')
    if keys != set(data): raise ValueError('Missing or unknown fields: '+', '.join(sorted(keys ^ set(data))))
    check_id(data['id'])
    for name in COLORS:
        if not isinstance(data[name],str) or not re.fullmatch('#[0-9a-fA-F]{6}',data[name]):
            raise ValueError(name+' must be an RGB color in #rrggbb format')
    for name,options in STYLES.items():
        if data[name] not in options: raise ValueError(name+' must be one of '+', '.join(options))
    for name,(low,high) in LIMITS.items():
        v=data[name]
        if type(v) not in (int,float) or not low<=v<=high or not math.isfinite(v):
            raise ValueError(f'{name} must be between {low} and {high}')
    if type(data['seed']) is not int: raise ValueError('seed must be an integer')
    return data

def load(path):
    return validate(json.loads(Path(path).read_text(encoding='utf-8-sig')))

def save(path, data):
    Path(path).write_text(json.dumps(data, sort_keys=True, indent=2, ensure_ascii=False)+'\n',encoding='utf-8')
