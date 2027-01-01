"""Offline generation coverage, with deliberate cross-pairing and boundary cases."""
import concurrent.futures
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from catalog import actor
from generate import generate, ROOT
import recipe
MATRIX=[
 ('dalia','black','braids','amber',152,.90,.93,.9,.8,.75,513),
 ('astra','chestnut','pixie','emerald',188,1.12,1.07,1.1,1.2,1.2,337),
 ('teia','lavender','bob','amethyst',159,1.07,.99,.93,1.06,1.11,88),
 ('nia','honey','ponytail','blue',170,.91,1.02,1.03,.92,1.16,109),
 ('aura','platinum','pixie','amber',172,1.09,1.03,1.06,.83,.96,112),
 ('mavi','navy','braids','gray',166,.95,1.04,.95,1.08,.86,832),
 ('noa','rosegold','ponytail','emerald',173,1.02,.94,1.10,1.03,1.08,51),
 ('lina','ginger','bob','blue',168,1.0,1.05,.96,.97,.95,736),
 ('helia','ash','pixie','gray',162,.97,1.01,1.06,.87,1.16,110)
]
def run(params):
    spec,trace=actor(*params)
    out=ROOT/'evidence'/'variants'
    if (out/spec['id']).exists():
        assert recipe.load(out/spec['id']/'recipe.json')==spec
        return spec['id']+' exists'
    return str(generate(spec,out,progress=lambda stage: None,quick=True,origin=trace))

if __name__=='__main__':
    with concurrent.futures.ThreadPoolExecutor(max_workers=2) as jobs:
        for result in jobs.map(run,MATRIX):print(result,flush=True)
