"""Low-top canvas shoes with laces, rubber toe caps, piping and heel collars."""
from layout import *

def shoes(s,side):
    x=LEG[side][2][0]
    def bind(pt):
        return mix('foot.'+side,'toes.'+side,smooth(-45,-98,pt.z))
    o=Surface('11 • Canvas shoe.'+side,'canvas',bind)
    o.loft([(1280,x,11,14,17),(1325,x,12,15.8,18.5),(1344,x,13,16.7,19.6),(1360,x,12,18.1,21.6),
       (1372,x,11,18.3,21.9),(1393,x,5,18.4,23)],'skin',N=24,bone=lambda p:mix('calf.'+side,'foot.'+side,smooth(1312,1365,p.y)))
    # Centerline progresses from the back of the heel to the front of the toe.
    # The lower surface stays planar when the shoe is grounded.
    sole=[
      (47,10,1430,11,1425,1395),(40,22,1430,22.4,1425,1378),
      (27,26.8,1430,27,1424,1371),(7,27.6,1430,26,1422,1374),
      (-14,26.9,1430,25.7,1421,1373),(-39,25.9,1430,26.6,1421,1384),
      (-63,28.1,1430,27.9,1425,1400),(-88,32,1431,31,1427,1413),
      (-104,33.6,1433,32.8,1430,1419),(-124,31.7,1436,30.1,1432,1422),
      (-137,27.8,1439,24,1434,1427),(-145,18.4,1442,14,1439,1435),
      (-149,7,1445,4.8,1444,1441)]
    def xx(d):return x+s*(1.4-.05*d)
    profile=catmull(sole,3)
    def bottom(u,d,r,h,kind):
        return (xx(d)+u*r,h,d)
    def volume(style):
        N=28;prev=None;first=None
        for i,(d,w,h,wt,lo,hi) in enumerate(profile):
            row=[]
            for j in range(N):
                a=TAU*j/N
                cs=m.cos(a);sn=m.sin(a)
                if style=='sole':
                    width=w*m.copysign(abs(sn)**.41,sn)
                    ytop=h-2
                    ybase=1463.8-max(0,(-d-113))**2*.0065
                    y=interp(ytop,ybase,.5-.5*m.copysign(abs(cs)**.4,cs))
                else:
                    width=wt*m.copysign(abs(sn)**.84,sn)
                    y=interp(hi,h+10,.5-.5*m.copysign(abs(cs)**.80,cs))
                row.append(o.vert((xx(d)+width,y,d)))
            mat='rubber' if style=='sole' or d<-105 else 'canvas'
            if prev:o.connect(prev,row,mat)
            else:first=row
            prev=row
        o.poly(first,'canvas dark' if style=='upper' else 'rubber')
        o.poly(prev,'rubber')
    volume('sole')
    volume('upper')
    for a in (-1,1):
        o.tube([(xx(d)+a*w,h+6.5,d,.94) for d,w,h,*_ in profile],'sole',N=7,steps=1,profile=(0,1,0))
        o.tube([(xx(d)+a*w,h+1.5,d,.81) for d,w,h,*_ in profile],'canvas dark',N=7,steps=1,profile=(0,1,0))
    for d,w,h in [(-149.1,.9,1446.5),(-149.1,.93,1451.5)]:
        o.tube([(xx(d)+i,h,d,w) for i in (-7,0,7)],'canvas dark' if h<1450 else 'sole',N=8,steps=2,profile=(0,1,0))
    # Cropped U-shaped trim at the ankle opening.
    rim=[]
    for j in range(36):
        a=TAU*j/36
        d=11-29*m.cos(a)
        h=1375-5*m.cos(a)+1.5*m.sin(a)
        rim.append((xx(d)+23.8*m.sin(a),h,d,2.25))
    o.tube(rim,'canvas dark',N=8,steps=1,loop=True,profile=(0,1,0))
    tongue=[(xx(d),h,d,w,3.6) for d,h,w in [(-10,1367,12),(-20,1363,14),
            (-37,1379,17),(-55,1391,18),(-77,1404,18),(-93,1412,16),(-104,1419,10)]]
    o.tube(tongue,'canvas hi',N=14,steps=3)
    # Eyelets and crossed laces over a raised tongue.
    pairs=[]
    for i,(d,h) in enumerate([(-24,1363),(-36,1374),(-50,1384),(-64,1394),(-79,1404),(-94,1411)]):
        row=[]
        for a in (-1,1):
            p=V((xx(d)+a*(15.6-.35*i),h+.7,d))
            row.append(p)
            o.ball(p,(2.9,2.25,2.4),'canvas dark',N=10,L=6)
            o.ball(p+V((0,-1,-.8)),(1.65,1.45,1.65),'lace shade',N=10,L=6)
        pairs.append(row)
    for i,(p,q) in enumerate(zip(pairs,pairs[1:])):
        for a in range(2):
            u,v=p[a],q[1-a]
            o.tube([(*u,1.76),(*(u.lerp(v,.43)+V((0,-4-a,-1.8))),1.75),(*v,1.67)],
                   'lace',N=8,steps=4,profile=(0,1,0))
    c=xx(-30)
    o.ball((c,1361,-31),(5.2,4.1,3.1),'lace')
    for a in (-1,1):
        o.tube([(c+a*u,h,d,r) for u,h,d,r in [(0,1363,-33,1.8),(17,1361,-32,1.76),
            (25,1365,-31,1.8),(25,1375,-38,1.8),(16,1376,-43,1.7),(3,1364,-34,1.9)]],'lace',N=7)
        o.tube([(c+a*u,h,d,r) for u,h,d,r in [(0,1362,-33,1.7),(8,1371,-47,1.65),
            (18,1385,-59,1.5),(19,1390,-63,1.3)]],'lace',N=7)
    return o
