"""Evaluate deterministic tileable surfaces, export lossless data maps and QA."""
from pathlib import Path
import numpy as np
import hashlib, struct, sys, zlib, time, json, gc
from surface import F, sat
ROOT=Path(__file__).resolve().parents[1]
CATALOG={
 'titan-shell':('Titan Shell','titan','shell',17,['ceramic','enamel','panel','metal','emissive']),
 'bridge-rail':('Bridge Rail','titan','rail',39,['steel','deck','rubber','emissive']),
 'solar-veil':('Solar Veil','foil','blanket',61,['thermal','foil','gold']),
 'flight-weave':('Flight Weave','textile','build',73,['textile','woven','suit'])
}
def chunk(k,data):
    return struct.pack('>I',len(data))+k+data+struct.pack('>I',zlib.crc32(k+data)&0xffffffff)
def png(a,bits=8):
    """Encode numerical sample buffers. No source textures are used."""
    a=np.asarray(a)
    h,w=a.shape[:2]
    c=1 if a.ndim==2 else a.shape[-1]
    data=np.rint(sat(a)*((1<<bits)-1)).astype('>u2' if bits==16 else 'u1')
    bpp=c*(bits//8)
    raw=np.ascontiguousarray(data).view('u1').reshape(h,-1)
    pred=np.empty((h,w*bpp+1),dtype='u1')
    pred[:,0]=1
    pred[:,1:1+bpp]=raw[:,:bpp]
    pred[:,1+bpp:]=raw[:,bpp:]-raw[:,:-bpp]
    return (b'\x89PNG\r\n\x1a\n'+chunk(b'IHDR',struct.pack('>IIBBBBB',w,h,bits,0 if c==1 else 2,0,0,0))
            +chunk(b'IDAT',zlib.compress(pred.tobytes(),5))+chunk(b'IEND',b''))
def slopes(z,width):
    step=width/len(z)
    u=(np.roll(z,1,1)-np.roll(z,-1,1))/(2*step)
    v=(np.roll(z,-1,0)-np.roll(z,1,0))/(2*step)
    inv=1/np.sqrt(1+u*u+v*v)
    return np.stack((u*inv,v*inv,inv),axis=-1)*.5+.5
def edge(a):
    def measure(t):
        boundary=np.abs(t[0]-t[-1]).mean()
        adjacent=np.abs(t[1:]-t[:-1]).mean()
        return [round(float(boundary),6),round(float(adjacent),6)]
    return {'u':measure(a.swapaxes(0,1)),'v':measure(a)}
def bake(key,n):
    start=time.time()
    title,module,fn,seed,tags=CATALOG[key]
    a=getattr(__import__(module),fn)(n,seed)
    mm=float(a.pop('width_mm'))
    h=a['height']
    lo,hi=map(float,(h.min(),h.max()))
    a['normal']=slopes(h,mm)
    a['height']=(h-lo)/(hi-lo)
    out=ROOT/'materials'/key/'PNG'/f'{n//1024}k'
    out.mkdir(parents=True,exist_ok=True)
    preview=ROOT/'artifacts'/'web'
    preview.mkdir(exist_ok=True,parents=True)
    spec={'id':key,'name':title,'seed':seed,'tags':['pbr','scifi']+tags,
          'resolution':n,'width_mm':mm,'height_min_mm':lo,'height_max_mm':hi,
          'normal':'Tangent +Y (OpenGL)','tiling':'Repeat U and V',
          'generator':module+'.py','maps':{}}
    if 'emission' in a: spec['emission_strength']=3.0
    print('BAKE',key,'height mm',round(lo,2),round(hi,2),flush=True)
    for role,v in a.items():
        assert v.shape[:2]==(n,n) and np.isfinite(v).all(),(role,v.shape)
        v=sat(v)
        a[role]=v
        bits=16 if role=='height' else 8
        path=out/f'{key}_{n//1024}k_{role}.png'
        data=png(v,bits)
        path.write_bytes(data)
        m={'path':path.relative_to(ROOT).as_posix(),'color_space':'sRGB' if role in ('basecolor','emission') else 'Non-Color',
            'bits':bits,'sha256':hashlib.sha256(data).hexdigest(),'bytes':len(data),'boundary_vs_interior':edge(v)}
        spec['maps'][role]=m
        print(role, 'MB', round(len(data)/1e6,2),m['boundary_vs_interior'],flush=True)
    def shrink(v):
        div=n//1024
        return v.reshape(1024,div,1024,div,3).mean(axis=(1,3))
    # Secondary samples for a self-contained viewer. Normal vectors are renormalized.
    for role in ('basecolor','normal','orm','emission'):
        if role=='emission' and role not in a: continue
        v=np.stack((a['ao'],a['roughness'],a['metallic']),axis=-1) if role=='orm' else a[role]
        if role in ('basecolor','emission'):
            v=shrink(v**2.2)**(1/2.2)
        elif role=='normal':
            v=shrink(v)*2-1
            v=.5+.5*v/np.linalg.norm(v,axis=2,keepdims=True)
        else: v=shrink(v)
        (preview/(key+'-'+role+'.png')).write_bytes(png(v))
    (ROOT/'artifacts'/(key+'.json')).write_text(json.dumps(spec,indent=2)+'\n',encoding='utf-8')
    print('DONE',key,round(time.time()-start,2),'s',flush=True)

if __name__=='__main__':
    for key in (sys.argv[1:] or CATALOG):
        bake(key,2048)
        gc.collect()
