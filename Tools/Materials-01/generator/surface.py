"""Periodic fields, signed distances and layered physical surface channels."""
import numpy as np
F=np.float32
pi=np.pi

def sat(a):
    return np.clip(a,0,1)

def smooth(lo,hi,x):
    v=sat((x-lo)/(hi-lo))
    return v*v*(3-2*v)

def cover(d,r=.42):
    return smooth(r,-r,d)

def wrap(x,k):
    return (x+k*.5)%k-k*.5

def mix(a,b,t):
    return a+(b-a)*t

def rect(x,y,w,h,c=0):
    # Chamfered plate. Coordinates and half-extents in design units.
    u,v=np.abs(x)-w,np.abs(y)-h
    return np.maximum(np.maximum(u,v),(u+v+c)*.70710678)

def roundrect(x,y,w,h,r):
    a,b=np.abs(x)-w+r,np.abs(y)-h+r
    return np.sqrt(np.maximum(a,0)**2+np.maximum(b,0)**2)+np.minimum(np.maximum(a,b),0)-r

def circle(x,y):
    return np.sqrt(x*x+y*y)

def ramp(d,w):
    return smooth(0,-w,d)

class Fields:
    def __init__(self,n,seed):
        self.n=n
        self.rng=np.random.default_rng(seed)
        t=(np.arange(n,dtype=F)+.5)*F(1024/n)
        self.x=t[None,:]
        self.y=t[:,None]
    def noise(self,k,l=None,x=None,y=None):
        l=k if l is None else l
        ax=(self.x if x is None else x)*F(k/1024)+F(self.rng.random())
        ay=(self.y if y is None else y)*F(l/1024)+F(self.rng.random())
        i,j=np.floor(ax).astype('i4'),np.floor(ay).astype('i4')
        u,v=(ax-i.astype(F)),(ay-j.astype(F))
        u=u*u*(3-2*u)
        v=v*v*(3-2*v)
        a=self.rng.standard_normal((l,k),dtype=F)
        if ax.size==self.n and ay.size==self.n:
            b=mix(a[:,i[0]%k],a[:,(i[0]+1)%k],u)
            return mix(b[j[:,0]%l,:],b[(j[:,0]+1)%l,:],v)
        return mix(mix(a[j%l,i%k],a[j%l,(i+1)%k],u),
                   mix(a[(j+1)%l,i%k],a[(j+1)%l,(i+1)%k],u),v)
    def fbm(self,k,count=4,p=.57):
        return sum(self.noise(k*2**i)*(p**i) for i in range(count))
    def grain(self):
        return self.rng.standard_normal((self.n,self.n),dtype=F)
    def scratches(self,count,length,thick,angle=None):
        # Local splats on a periodic grid avoid a full texture pass per scratch.
        n=self.n
        dst=np.zeros((n,n),dtype=F)
        for _ in range(count):
            x,y=self.rng.integers(n,size=2)
            a=self.rng.uniform(0,pi) if angle is None else angle+self.rng.normal(0,.08)
            dx,dy=float(np.cos(a)),float(np.sin(a))
            w=self.rng.uniform(.44,1.5)*thick
            l=length*self.rng.uniform(.14,1.1)**2
            ex,ey=int((abs(dx)*l+w)*n/1024)+2,int((abs(dy)*l+w)*n/1024)+2
            i=np.arange(-ex,ex+1)
            j=np.arange(-ey,ey+1)
            xx=i[None,:].astype(F)*F(1024/n)
            yy=j[:,None].astype(F)*F(1024/n)
            u=(xx*dx+yy*dy)/l
            d=xx*dy-yy*dx+F(self.rng.uniform(-1,1))*u*u*.25
            m=sat(1-u*u)*sat(1-np.abs(d)/(w+.18))*self.rng.uniform(.3,1.05)
            ix=np.ix_((y+j)%n,(x+i)%n)
            dst[ix]=np.maximum(dst[ix],m)
        return dst

class Surface:
    def __init__(self,n,color,h,rough,metal,ao=1):
        def arr(v):
            out=np.empty((n,n),dtype=F)
            out[:]=v
            return out
        self.rgb=[arr(c/255.) for c in color]
        self.h,self.r,self.m,self.ao=map(arr,(h,rough,metal,ao))
        self.emit=None
    def layer(self,t,c=None,h=None,r=None,m=None,ao=None,em=None):
        if c is not None:
            for ch,v in zip(self.rgb,c):
                ch+=(v*(1/255.)-ch)*t
        for dest,src in ((self.h,h),(self.r,r),(self.m,m),(self.ao,ao)):
            if src is not None: dest+=(src-dest)*t
        if em is not None:
            if self.emit is None: self.emit=[np.zeros_like(self.h) for _ in range(3)]
            for ch,v in zip(self.emit,em): ch+=(v*(1/255.)-ch)*t
    def tint(self,delta):
        for ch in self.rgb: ch+=delta*(1/255.)
    def finish(self,width):
        out=dict(basecolor=np.stack(self.rgb,axis=-1),height=self.h,roughness=self.r,metallic=self.m,ao=self.ao,width_mm=width)
        if self.emit is not None: out['emission']=np.stack(self.emit,axis=-1)
        return out

def bolt(s,x,y,size,level=0):
    # Machined counterbore, steel ring, inner six-sided drive.
    x=x/size
    y=y/size
    d=circle(x,y)
    a=.41
    u=x*np.cos(a).astype(F)+y*np.sin(a).astype(F)
    v=y*np.cos(a).astype(F)-x*np.sin(a).astype(F)
    hexagon=np.maximum(np.abs(u),.5*np.abs(u)+.8660254*np.abs(v))
    s.layer(cover(d-1.22,.045),[60,67,70],level-.55,.44,.78,.85)
    s.layer(cover(d-1.08,.042),[18,24,30],level-1.6,.52,.69,.51)
    s.layer(cover(d-.91,.035),[147,152,154],level-.38+smooth(.90,.71,d)*.25,.29,.96,.95)
    s.layer(cover(d-.775,.045),[103,111,120],level-.13,.37,.95,.98)
    s.layer(cover(hexagon-.446,.036),[176,174,163],level-.22,.26,.99,.92)
    s.layer(cover(hexagon-.376,.036),[22,26,32],level-1.1,.58,.45,.45)
