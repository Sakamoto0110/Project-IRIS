"""Verify the offline texture handoff from Studio to the actor."""
import hashlib
import json
import os
import struct
from pathlib import Path

DIRECTORY=Path(__file__).resolve().parent/'reference/Sunburst'
SOURCE=Path(os.environ.get('IRIS_SUNBURST', DIRECTORY/'violeta-amethyst-up-2x-tta.png')).resolve()
EXPECTED='dd11dc2fc981dc246744978a762ad5e8923d405dc674b949d181b25a7618d388'

def source():
    if hashlib.sha256(SOURCE.read_bytes()).hexdigest()!=EXPECTED:
        raise ValueError('The fitted uniform requires the matching Sunburst source')
    return SOURCE

def verify_texture(data):
    length=struct.unpack_from('<I',data,12)[0]
    doc=json.loads(data[20:20+length])
    used=[]
    for mesh in doc['meshes']:
        for p in mesh['primitives']:
            m=doc['materials'][p['material']].get('pbrMetallicRoughness',{})
            tex=m.get('baseColorTexture')
            if tex is None: continue
            im=doc['images'][doc['textures'][tex['index']]['source']]
            view=doc['bufferViews'][im['bufferView']]
            start=28+length+view.get('byteOffset',0)
            image=data[start:start+view['byteLength']]
            if image!=source().read_bytes() or 'TEXCOORD_0' not in p['attributes']:
                raise ValueError('Reference changed in export or missing UVs')
            used.append(mesh['name'])
    if len(set(used))!=4:raise ValueError('Expected the jacket, both sleeves and pleated skirt. Found '+repr(used))
    return {'source':'reference/Sunburst/'+SOURCE.name,'sha256':EXPECTED,
            'upscale':{'model':'realesr-animevideov3','scale':2,'tta':True},
            'imageBytes':source().stat().st_size,'texturedMeshes':sorted(set(used)),
            'method':'Calibrated garment UVs. One embedded Studio upscale. No online calls during compilation.'}
