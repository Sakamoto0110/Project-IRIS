"""Creased aluminized thermal blanket with amber polyimide and a lapped joint."""
from surface import *

def facet(g,x,y,frequency):
    # A triangular mesh under slight shear gives creased planar folds.
    p=x*F(frequency/1024)
    q=y*F(frequency/1024)
    a=np.floor(p).astype('i4')
    b=np.floor(q).astype('i4')
    u,v=p-a.astype(F),q-b.astype(F)
    table=g.rng.standard_normal((frequency,frequency),dtype=F)
    bl=table[b%frequency,a%frequency]
    tl=table[(b+1)%frequency,a%frequency]
    br=table[b%frequency,(a+1)%frequency]
    tr=table[(b+1)%frequency,(a+1)%frequency]
    return bl+(br-bl)*u+(tl-bl)*v+(bl-br-tl+tr)*np.maximum(u+v-1,0)

def blanket(n,seed=61):
    g=Fields(n,seed)
    x,y=g.x,g.y
    # Gentle warps in the bonded selvage are shared by the foil and the tape.
    a=x+g.noise(3,9)*1.05+g.noise(5,34)*.48
    b=y+g.noise(8,3)*1.15+g.noise(29,7)*.45
    u=wrap(a-109,1024)
    v=wrap(b-162,1024)
    weld=np.minimum(np.abs(u),np.abs(v))
    q=smooth(11,118,weld)
    # Broad compression folds under tension, narrower ridges and broken creases.
    tx=x+g.fbm(6,4)*12.6+g.noise(35)*1.84
    ty=y+g.fbm(5,4)*13.1+g.noise(38)*1.48
    large=g.noise(9,7,tx,ty)
    medium=g.noise(13,16,tx,ty)
    xwarp=x+g.fbm(7,4)*6.2
    ywarp=y+g.fbm(7,4)*7.5
    k1=g.noise(31,22,xwarp,ywarp)
    k2=g.noise(43,28,ywarp+xwarp,xwarp)
    k3=g.noise(74,62,x+large*5.85,y+medium*4.5)
    crease=np.abs(medium+.33*large)
    crinkle=(.79*np.abs(large)+.87*crease+.32*np.abs(k1)+.19*np.abs(k2)-.082*np.abs(k3))
    # Stress radiates away from the captured corner.
    dist=np.sqrt(u*u+v*v)
    tension=(np.sin(37*np.arctan2(v,u)+dist*.024+medium*1.5)+.43*np.sin(67*np.arctan2(v,u)+large*1.7))
    tension*=smooth(315,45,dist)*smooth(16,56,dist)
    micro=g.fbm(117,3)
    grain=g.grain()
    h=(.49+q*.51)*(large*.41-crinkle)+q*2.12+tension*.63+micro*.031
    folds=facet(g,x+large*3+y,y+medium*4,24)
    folds+=.59*facet(g,x-y+medium*2.8,y+large*2.1,34)
    folds+=.21*facet(g,x+large*1.7,y+k2*1.06,56)
    h+=folds*(.9+q*.49)
    tint=large*.25+medium*.32+.18*k3
    s=Surface(n,[219,146,57],h,.218+tint*.036,.96,.984)
    s.rgb[1]+=tint*.062
    s.rgb[2]+=tint*.041
    s.tint(large*3.1+grain*1.85)
    # Compressed edges, metallic tape and dark ripstop reinforcement under it.
    s.h+=smooth(52,30,weld)*.48
    s.layer(cover(weld-27),[139,69,19],h*.31-.57,.295,.84,.91)
    s.layer(cover(weld-23),[242,166,65],h*.29-.24,.22,.94,.99)
    s.layer(cover(weld-19),[99,59,30],h*.18-.32,.32,.6,.87)
    s.layer(cover(weld-15),[37,32,35],h*.13-.37,.42,.32,.86)
    s.layer(cover(weld-10),[197,102,26],h*.21-.12,.28,.86,.96)
    s.layer(cover(weld-7),[232,152,53],h*.18-.02,.27,.93,.96)
    # Small heat welds on each side of the double seam.
    hole=np.minimum(circle(np.abs(u)-12,wrap(b,16)),circle(np.abs(v)-12,wrap(a,16)))
    s.layer(cover(hole-2.1),[177,136,63],h*.19-.22,.34,.77,.92)
    # A few crimped seals cast in brushed alloy.
    anchor=roundrect(wrap(a-109,512),wrap(b-162,512),36,35,11)
    anchor=np.maximum(anchor,weld-44)
    s.layer(cover(anchor),[69,43,25],-.23,.37,.67,.74)
    s.layer(cover(anchor+4),[178,85,23],-.04,.26,.8,.96)
    s.layer(cover(anchor+8),[242,178,72],.11,.24,.94,.99)
    r=circle(wrap(a-109,512),wrap(b-162,512))
    s.layer(cover(r-21)*cover(weld-26),[82,70,59],.24,.33,.93,.91)
    s.layer(cover(r-18)*cover(weld-26),[177,166,144],.41,.25,.98,.95)
    s.layer(cover(r-13)*cover(weld-26),[79,64,53],.21,.4,.81,.84)
    s.layer(cover(r-10)*cover(weld-26),[24,19,16],-1,.52,.25,.47)
    s.ao-=smooth(.32,.02,crease)*.072*q
    s.h+=grain*.004
    s.r+=grain*.007+micro*.014
    return s.finish(475.)
