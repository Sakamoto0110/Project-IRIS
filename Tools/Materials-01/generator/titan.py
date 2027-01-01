"""Enamel maintenance shell and brushed bridge rail, measured in millimeters."""
from surface import *

def shell(n,seed=17):
    g=Fields(n,seed)
    x,y=g.x,g.y
    X,Y=x-512,y-512
    cast=g.fbm(9,5)
    grit=g.noise(401)+g.grain()*.7
    chips=g.fbm(143,4)+g.noise(51)*.63+grit*.27
    score=g.scratches(860,38,.44)+g.scratches(145,63,.65,.32)
    s=Surface(n,[93,105,113],-4,.42,.93)
    a=wrap(x-512,1024)
    b=wrap(y-512,1024)
    out=rect(a,b,493,493,79)
    # The peripheral skin wraps around the service panel.
    s.layer(cover(out),[25,35,44],-7,.61,.27,.5)
    s.layer(cover(out+7),[158,164,161],-4,.32,.9,.9)
    s.layer(cover(out+12),[45,56,66],-3,.39,.83,.96)
    s.layer(cover(out+26),[9,17,22],-7,.75,.1,.42)
    d=rect(X,Y,453,452,83)
    rim=ramp(d,6)
    s.layer(cover(d),[173,174,161],-4+rim*3.75,.32,.96,.75+.25*rim)
    face=d+7
    s.layer(cover(face),[210,210,193],0,.385,.035,1)
    # Orange stripe, pinline, segmented warning markings.
    mask=cover(face+2)
    orange=cover(np.abs(x-252)-62)*mask
    s.layer(orange,[212,74,20],.11,.405,.03)
    s.layer(cover(np.abs(x-178)-4)*mask,[239,140,40],.07,.37,.01)
    s.layer(cover(np.abs(x-249)-41)*mask,[231,91,23],.14,.405,.03)
    s.layer(cover(np.abs(x-249)-33)*cover(np.abs(y-870)-66)*cover(np.abs(wrap(y+x*.54,38))-9),[47,49,46],.19,.42,.03)
    # Industrial stencil from strokes with two deliberate stencil breaks.
    z=roundrect(x-225,y-235,19,42,11)
    zero=cover(np.abs(z)-6)*(1-cover(np.abs(y-235)-3))
    seven=np.maximum(cover(rect(x-280,y-193,20,6)),cover(rect(x-294+(y-196)*.324,y-235,6,44)))
    s.layer(np.maximum(zero,seven)*mask,[245,229,198],.21,.42,.02)
    # Chamfered graphite insert with removable cover and recessed vent stack.
    d2=rect(x-610,y-482,233,287,47)
    def groove(t,w=1.25):
        s.layer(cover(np.abs(t)-w-2),[157,160,148],-.24,.42,.32,.93)
        s.layer(cover(np.abs(t)-w),[36,41,43],-1.32,.55,.22,.57)
    groove(d2,2)
    s.layer(cover(d2+3.1),[193,196,185],-.25,.41,.06,.99)
    s.layer(cover(rect(x-609,y-347,181,97,22)),[172,175,164],-.48,.39,.25,.93)
    s.layer(cover(rect(x-609,y-347,178,94,20)),[201,202,187],-.26,.36,.06,1)
    louvers=roundrect(x-609,wrap(y-347,28),153,8,6)
    clip=cover(np.abs(y-347)-71)
    s.layer(clip*cover(louvers-2),[121,129,127],-.96,.37,.71,.82)
    s.layer(clip*cover(louvers),[24,33,38],-3.2,.64,.41,.4)
    s.layer(clip*cover(louvers+1)*cover(2-wrap(y-347,28)),[62,73,77],-1.84,.34,.83,.77)
    # Pressed reinforcement, keyed handle, status glass.
    band=rect(x-609,y-613,188,98,23)
    s.layer(cover(band),[68,79,83],-1,.35,.79,.92)
    s.layer(cover(band+4),[26,39,47],-4,.58,.19,.64)
    s.layer(cover(band+13),[44,58,67],-2,.43,.61,.94)
    h=rect(x-610,y-607,111,31,11)
    s.layer(cover(h),[9,17,24],-6,.52,.17,.48)
    s.layer(cover(rect(x-610,y-594,120,16,9)),[120,132,137],-2,.31,.97,.85)
    s.layer(cover(rect(x-610,y-591,116,12,7)),[89,98,102],-.65,.34,.91,1)
    s.layer(cover(rect(x-610,y-589,72,3)),[218,98,28],-.56,.44,.12)
    t=cover(rect(x-609,y-671,101,5,2))*cover(np.abs(wrap(x-609,22))-8.5)
    s.layer(t,[106,221,204],-1.86,.22,.09,1,em=[83,250,231])
    # Edge stencils, serial strips, alignment marks.
    ink=[45,54,53]
    for v in [153,875]:
        s.layer(cover(rect(x-640,y-v,187,1.45)),ink,.046,.47,.025)
    s.layer(cover(rect(x-534,y-134,81,8))*cover(np.abs(wrap(x+y*.57,15))-3.9),ink,.06,.44,.05)
    s.layer(cover(rect(x-692,y-842,131,9))*cover(np.abs(wrap(x,13))-3),ink,.06,.44,.05)
    s.layer(cover(rect(x-494,y-842,43,9)),[214,77,20],.07,.37,.01)
    s.layer(cover(rect(x-717,y-132,94,6))*cover(np.cos(x*.82)+np.sin(x*.33),.16),ink,.06,.44,.05)
    for px,py in ((115,819),(115,205),(909,819),(909,205)):
        bolt(s,x-px,y-py,14)
    # Opposite corners of the two removable covers use mirrored screws.
    bolt(s,np.abs(x-610)-186,np.abs(y-482)-235,10,-.25)
    bolt(s,np.abs(x-609)-159,y-614,8,-2)
    bolt(s,np.abs(wrap(x,1024)),np.abs(wrap(y,1024)),25,-4)
    # Shared flaking paint and surface damage fields.
    exposed=np.minimum(np.abs(face),np.minimum(np.abs(d2),np.abs(band)))
    wear=cover(exposed-2.15-2.1*chips,.65)*mask
    wear=np.maximum(wear,smooth(2.72,3.61,chips+cast*.31)*mask)
    wear=np.maximum(wear,cover(np.abs(louvers)-chips*.61)*clip)
    wear*=smooth(.6,.1,s.m)
    s.layer(wear,[126,131,128],s.h-.19,.28,.91)
    s.layer(smooth(.41,.95,score)*mask,[144,147,143],s.h-.09,.33,.76)
    dirt=sat((.75+cast*.44)*np.exp(-exposed/12))
    s.tint(cast*3.8+grit*3-28*dirt+score*22+wear*chips*8)
    s.r+=cast*.032+grit*.028+chips*.013+dirt*.092+score*.13
    s.h+=.016*cast+.016*grit-.063*score+.009*chips
    s.ao-=dirt*.11
    return s.finish(980.)

def rail(n,seed=39):
    g=Fields(n,seed)
    x,y=g.x,g.y
    X=np.abs(x-512)
    brush=g.noise(1650,8)+g.noise(791,26)*.64
    grit=g.grain()
    cloud=g.fbm(6,6)
    pit=g.fbm(102,4)+grit*.23
    chips=g.fbm(88,3)+g.noise(452)*.28
    scratches=g.scratches(700,71,.56,pi/2)+g.scratches(540,38,.48)
    s=Surface(n,[54,65,72],-5,.62,.68,.83)
    # Twin stainless runner strips. Polished contact lanes run parallel to Y.
    u=X-319
    grooved=np.abs(u)
    s.layer(cover(grooved-62),[13,22,24],-9,.69,.54,.48)
    s.layer(cover(grooved-49),[90,93,93],-4,.36,.96,.81)
    s.layer(cover(grooved-46),[40,48,54],-3.4,.46,.71,.91)
    track=cover(grooved-32)
    contact=smooth(20,8,grooved+brush*2.2)
    s.layer(track,[124,134,143],-1.2+1.19*smooth(32,24,grooved)-.15*contact,.32,.965,1)
    s.layer(contact,[194,193,186],r=.19,m=.99)
    s.tint(track*(brush*14+scratches*47))
    # Rubber-backed tread inserts with directional micro-knurl.
    grip=rect(x-512,wrap(y-256,512),227,242,43)
    outer=rect(wrap(x,1024),wrap(y,512),118,242,34)
    plate=np.minimum(grip,outer)
    s.layer(cover(plate-9),[14,21,26],-5,.63,.45,.41)
    s.layer(cover(plate),[73,87,98],-2.55+2.25*ramp(plate,7),.41,.87,.97)
    s.layer(cover(plate+7),[46,58,65],-.27,.46,.62,.98)
    patch=rect(x-512,wrap(y-256,512),175,183,31)
    tread=cover(patch+6)
    s.layer(cover(patch),[12,20,25],-2.2,.71,.33,.68)
    s.layer(tread,[29,36,41],-.55,.72,.03,.96)
    diamond=np.maximum(np.abs(wrap(X+y,22)),np.abs(wrap(X-y,22)))
    dots=cover(diamond-7.4)*tread
    s.layer(dots,[54,63,65],-.57+1.04*smooth(8,4,diamond),.56,.08,.99)
    s.ao-=tread*.13*(1-dots)
    # Recessed cyan transit beacons plus thin, worn amber warning paint.
    slot=roundrect(X-198,wrap(y-256,512),16,135,15)
    s.layer(cover(slot),[16,26,30],-3,.42,.56,.75)
    pulse=cover(slot+7)*cover(np.abs(wrap(y-256,32))-12)
    s.layer(pulse,[66,204,234],-1.7,.27,.14,1,em=[25,189,245])
    stripe=cover(np.abs(X-394)-9)*cover(outer+3)
    warn=cover(np.abs(X-441)-29)*cover(outer+7)*cover(np.abs(wrap(y-X*.72,1024/14))-17)
    paint=sat(stripe+warn)*smooth(2,1.04,chips+.64*pit)
    s.layer(paint,[234,152,40],s.h+.08,.48,.04)
    # Distributed port screws and stamped rib strips either side of each partition.
    bolt(s,X-185,np.abs(wrap(y-256,512))-197,14,-.33)
    bolt(s,X-438,np.abs(wrap(y,512))-188,13,-.35)
    split=roundrect(x-512,wrap(y,512),111,5,4)
    s.layer(cover(split),[108,113,107],-2.8,.34,.95,.84)
    s.layer(cover(split+2),[48,58,63],-2,.46,.72,.82)
    # Wear at plate edges and tread crests shares height and microsurface masks.
    a=np.minimum(np.abs(plate+5),np.abs(patch-1))
    nick=smooth(1.5,.38,a*.58-chips*.9)
    s.layer(nick,[153,160,154],s.h-.21,.32,.96)
    grime=sat(.48+.25*cloud+.19*pit)*smooth(.95,.35,s.ao)
    s.tint(4.4*cloud+4*pit+grit*3+28*scratches-26*grime)
    s.h+=.02*pit+.009*grit+.014*brush*track-.09*scratches
    s.r+=cloud*.039+grit*.027+.017*brush+.12*scratches+.11*grime
    s.ao-=grime*.12
    return s.finish(720.)
