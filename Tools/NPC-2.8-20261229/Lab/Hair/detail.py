"""Optional geometric threads. Each is a closed taper with individual curl,
root and tip. Bind to the adjacent guide pair with a small phase offset so
the tips spread slightly during movement. Sampling order is deterministic.
"""
from geometry import *
from chains import bind
from random import Random
from bisect import bisect_right

class Threads:
    def __init__(self):
        self.sources=[]
        self.base=0
    def mark(self,mesh,curve,axes,first,N):
        self.base+=1
        if len(curve)>=10 and max(q[1] for q in curve)>187 and max(q[3] for q in curve)>=4.4:
            self.sources.append((mesh,curve,axes,first,N))
    def layer(self,count):
        rng=Random(1963)
        # Prefer the widest locks, but also put a few fine strands around
        # the smaller temples. Sample uniformly in strand density space.
        possible=[]
        for mesh,curve,axes,first,N in self.sources:
            info=mesh.skin[first+(len(curve)-1)*N]
            bindings=[x for x in info if x.startswith('Hair.')]
            if not bindings:continue
            group=int(bindings[0].split('.')[1])
            possible.append((mesh,curve,axes,first,N,group))
        for i in range(count):
            if i%len(possible)==0:rng.shuffle(possible)
            mesh,curve,axes,first,N,group=possible[i%len(possible)]
            front=group>=16 and group<=20
            # Fine flanking ribbons occasionally separate from the central
            # mass. Only a small fraction of the full set catches direct light.
            s=-1 if rng.random()<.5 else 1
            p=rng.random()
            far=p<.11
            spread=s*(rng.uniform(.55,1.02) if p<.67 else rng.uniform(.05,.65))
            lift=rng.uniform(.9,2.8) if not far else rng.uniform(2.5,6.25)
            reach=rng.uniform(1.4,7.3) if not far else rng.uniform(6.4,13.5)
            if front:reach*=.52;lift*=.57
            start=rng.uniform(.065,.4)
            end=rng.uniform(.86,1.012) if far or p<.68 else rng.uniform(.70,.94)
            width=rng.uniform(.38,.95) if i<190 else rng.uniform(.15,.56)
            if i>=800:width*=.70
            if i>=2200:width*=.76
            phase=rng.uniform(-PI,PI)
            twist=rng.uniform(-.15,.15)
            tone=rng.random()
            if far:mat='hair side' if tone<.75 else 'hair shadow'
            elif tone<.05:mat='hair amber'
            elif tone<.44:mat='hair'
            elif tone<.84:mat='hair side'
            else:mat='hair shadow'
            center=[]
            for j in range(11):
                t=j/10
                f=interp(start,end,t)*(len(curve)-1)
                k=max(0,min(int(f),len(curve)-2));u=f-k
                c=V(curve[k][:3]).lerp(V(curve[k+1][:3]),u)
                axis=axes[k][0].lerp(axes[k+1][0],u).normalized()
                normal=axes[k][1].lerp(axes[k+1][1],u).normalized()
                w=interp(curve[k][3],curve[k+1][3],u)
                depth=interp(curve[k][4],curve[k+1][4],u)
                arch=m.sin(t*PI)
                v=unit(spread+.165*m.sin(t*5.3+phase)+twist*t,-1,1)
                z=m.sqrt(1-v*v)
                sideways=reach*s*t*t*(.58+.53*m.sin(PI*t*1.55-1.2))
                out=(depth*z*(.72+.28*z)-1.4*(1-t)**3+lift*arch**2)
                pos=c+axis*(w*v+sideways)+normal*out
                if far:pos+=V((0,4*(t**3),0))
                radius=.044+width*arch**.6*(1-t**5)
                center.append((*pos,radius,max(.04,radius*.56)))
            src=len(mesh.pts)
            mesh.tube(center,mat,N=4,steps=1,profile=tuple(axes[1][0]))
            bind(mesh,src,group)
            # Different overlap widths produce individual tip follow-through
            # without adding bones to the animation or any per-thread CPU cost.
            fade=rng.uniform(.025,.19)
            adj=(group+1 if group<11 else group-1) if group<=11 else {12:14,13:15,14:21,15:22,16:14,17:15,18:19,19:20,20:19}.get(group,group)
            for index in range(src,len(mesh.pts)):
                q=mesh.skin[index]
                if len(q)==1 and 'Hair.%02d.B'%group in q:
                    mesh.skin[index]=mix(q,'Hair.%02d.A'%(adj if far else group),fade)
        return self.base+6+9+3
