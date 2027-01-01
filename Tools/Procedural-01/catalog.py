"""Resolve the supported blazer outfit and identities from actual Studio catalog rows."""
import argparse, hashlib, json
from pathlib import Path
from recipe import ROOT, save, validate
SOURCE = Path.home()/'dev/CatgirlsWorkspace/CatgirlsStudio/data/catalogs'
COPY = ROOT/'recipes/catalog-source.json'
# Keep only the participating options. Dotted keys are paths in the source JSON.
ROWS = [
 ('2.75/roupa/female.json', 'slots.full', 'blazer'),
 ('2.75/roupa/female.json', 'slots.legs', 'thighwhite thighstripe'),
 ('2.75/roupa/female.json', 'vars.hairAccessory', 'starpins'),
 ('2.75/roupa/both.json', 'slots.feet', 'loafers'),
 ('2.75/personagem/both.json','vars.species','catgirl'),
 ('2.75/personagem/both.json','vars.hairColor','silver black ash honey platinum navy chestnut lavender ginger rosegold b275-graphite'),
 ('2.75/personagem/both.json','vars.hairStyle','bob pixie ponytail braids'),
 ('2.75/personagem/both.json','vars.eyeColor','violet amethyst emerald blue amber gray'),
 ('2.75/personagem/both.json','vars.ears','match'),
 ('2.75/personagem/both.json','vars.tail','thin fluffy'),
 ('2.75/personagem/both.json','vars.faceMark','notset'),
 ('2.75/corpo/both.json','vars.height','average tall petite'),
 ('2.75/corpo/both.json','vars.build','slender average'),
 ('2.5/modelo.json','lists.colors','lightgray purple lavender charcoal black white')
]

def extract(path):
    rows = {}
    sources = {}
    for rel,field,identifiers in ROWS:
        data=(path/rel).read_bytes()
        sources[rel]=hashlib.sha256(data).hexdigest()
        block=json.loads(data.decode('utf-8-sig'))
        for key in field.split('.'): block=block[key]
        available={item['id']:item for item in block}
        rows[field]={'file':rel,'items':{key:available[key] for key in identifiers.split()}}
    return {'catalog':'2.75','selection':'female + both','sourceSHA256':sources,'rows':rows}

def actor(name='violeta',hair='silver',style='ponytail',eyes='violet',height=171,build=.96,
          face=1.,eyeSize=1.04,earSize=1.,tail=1.,seed=652):
    catalog=json.loads(COPY.read_text(encoding='utf-8'))
    picks={'slots.full':'blazer','slots.legs':'thighstripe','slots.feet':'loafers',
           'vars.species':'catgirl','vars.hairStyle':style,'vars.hairColor':hair,
           'vars.eyeColor':eyes,'vars.ears':'match','vars.tail':'thin','vars.faceMark':'notset',
           'vars.height':'tall' if height>175 else 'petite' if height<164 else 'average',
           'vars.build':'slender' if build<1 else 'average'}
    if style=='ponytail': picks['vars.hairAccessory']='starpins'
    selected={key:catalog['rows'][key]['items'][value] for key,value in picks.items()}
    colors=catalog['rows']['lists.colors']['items']
    item=selected['slots.full']
    r=validate({'id':name,'seed':seed,'outfit':item['id'],'hairStyle':selected['vars.hairStyle']['id'],
        'hair':selected['vars.hairColor']['hex'],'fur':selected['vars.hairColor']['hex'],
        'eyes':selected['vars.eyeColor']['hex'],'skin':'#F9C8AB',
        'top':colors['charcoal']['hex'],'bottom':colors['charcoal']['hex'],'accent':colors['purple']['hex'],
        'heightCm':height,'build':build,'faceWidth':face,'eyeSize':eyeSize,'earSize':earSize,'tailLength':tail})
    # Preserve the exact source item and report the requested exception separately.
    trace={'catalog':catalog['catalog'],'selected':selected,'palette':colors,
           'sourceSHA256':catalog['sourceSHA256'],
           'wear':item['en'].format(main=colors['charcoal']['en'],accent=colors['purple']['en']),
           'requestedOverride':{'item':'thighstripe','change':'Reverse the two original cuff colors.',
                                'sock':'white','stripes':'black','count':2},
           'rendering':'Procedural model of an adult. Dimensions and the base skin shader are rig settings.'}
    return r,trace

if __name__=='__main__':
    parser=argparse.ArgumentParser()
    parser.add_argument('--refresh',type=Path,metavar='CATALOGS')
    args=parser.parse_args()
    if args.refresh: save(COPY,extract(args.refresh))
    print(json.dumps(actor()[0],indent=2))
