from layout import *
from mathutils import Matrix

def arm_hand(s,side):
    hand=Hand(s,side)
    root,elbow,wrist=ARM[side]
    fore='fore.'+side
    upper='upper.'+side
    palm='hand.'+side
    def bind(v):
        return segment_weights(v.y,[(527,upper),(596,fore),(730,fore),(770,palm)])
    o=Surface('10 • Arm and hand.'+side,'skin',bind)
    a,b,c=root[0],elbow[0],wrist[0]
    contour=[(400,a,4,16.3,17.5),(422,a,8,22.2,24.2),(456,a,10,25.4,27.4),
        (490,a-s*1,14,23,25),(522,interp(a,b,.45),17,20.3,22.3),
        (546,interp(a,b,.77),20,19.4,20.6),(563,b,22,20.2,21),
        (582,b+s*3,22,21.8,22.3),(612,b+s*8,17,24.3,24.8),
        (637,b+s*14,10,22.5,23.2),(676,b+s*22,3,17.6,19.2),
        (716,b+s*29,-5,14,15.8),(742,c,-10,12.9,15.3),(751,c,-11,13.6,15.6),
        (762,c,-11,12.3,15.7),(770,c-s*1,-11,11.1,15.8)]
    o.loft(contour,N=28)
    profile=catmull(contour,3)
    for arc in [[(553,-.10,.11),(564,-.34,2.2),(575,-.44,.08)],
                [(568,-.21,.12),(572,-.40,1.25),(579,-.53,.08)]]:
        trail=[]
        for h,angle,radius in catmull(arc,3):
            center,depth,rx,ry=interpolate_at(profile,h)
            trail.append((center+s*m.sin(angle)*rx,h,depth-m.cos(angle)*ry-.12,radius,.26))
        o.tube(trail,'skin shade',N=6,steps=1,profile=(1,0,0))
    # Volar palm and wrist pad. Local x across the digits, local z toward the palm.
    def palm_shape(v,a):
        u,h,w=v
        # Thenar pad belongs to the same surface.
        w+=3.15*max(0,-m.cos(a))*m.exp(-((u-9)/9)**2-((h-30)/12)**2)
        return hand(u,h,w)
    o.loft([(-6,0,0,13.5,10.5),(2,0,0,15.4,12.6),(11,1,0,17,12.2),
        (22,1,.1,20.2,12.6),(37,1.9,0,22.6,12.8),(46,.5,.3,22.8,11.7),
        (52,.4,.7,22.1,10),(57,1,.85,18.4,7.7),(61,3,.7,10,5)],
        N=28,exponent=.88,bone=palm,deform=palm_shape)
    # Articulated tapered phalanges. Skin weighting blends either side of each joint.
    for finger,radius in zip(FINGERS,[5.78,5.9,5.47,4.85,7.35]):
        thumb=finger=='thumb'
        bones=[hand.phalanx(finger,n) for n in [1,2,3]]
        a,b,c,d=hand.world_joints(finger)
        def extend(x,y,t):return x.lerp(y,t)
        entries=[
          (extend(a,b,-.31),1.26),(extend(a,b,-.12),1.11),(a,1.04),
          (extend(a,b,.34),.99),(extend(a,b,.76),.93),(b,.975),
          (extend(b,c,.21),.925),(extend(b,c,.68),.885),(c,.87),
          (extend(c,d,.3),.834),(extend(c,d,.63),.782),(extend(c,d,.8),.708),
          (extend(c,d,.94),.49),(d,.13)]
        anchors=[(0,palm),(3,bones[0]),(4,bones[0]),(6,bones[1]),(7,bones[1]),(9,bones[2])]
        def finger_skin(v,t):
            return segment_weights(t*(len(entries)-1),anchors)
        o.tube([(*p,radius*w,radius*w*.97) for p,w in entries],'skin',finger_skin,N=12,
             steps=2,profile=hand.across,tag='param')
        tangent=(d-c).normalized()
        outer=hand.across if thumb else -hand.palm
        across=tangent.cross(outer).normalized();outer=across.cross(tangent).normalized()
        rot=Matrix((across,tangent,outer)).transposed()
        nail=extend(c,d,.57)+outer*(radius*.755)
        o.ball(nail,(radius*.53,radius*.72,radius*.145),'nails',bones[2],N=12,L=8,rot=rot)
        o.ball(nail+tangent*(radius*.37)+outer*(radius*.135),(radius*.33,radius*.088,radius*.084),
               'skin glow',bones[2],N=9,L=6,rot=rot)
    return o
