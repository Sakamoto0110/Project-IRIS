"""Cross-check screen-space targets and wrist centerlines without using UI readouts."""
from math import dist,sin,cos,radians,atan2,degrees
from compare_initial import earlier,FRAMES,OUT,META,json

result={}
for name,frames,dx,dy in (('initial',earlier,107,69),('revised',FRAMES,114,59)):
    errors=[]
    bends=[]
    for f in frames.values():
        x,y,a=f["pos"]
        t=radians(a)
        for side,n in (("R",-1),("L",1)):
            g=f["geometry"][side]
            wx,wy=g["wrist"]
            ex,ey=g["elbow"]
            target=(x+n*dx*cos(t)-dy*sin(t), y+n*dx*sin(t)+dy*cos(t))
            err=2*dist((wx,wy),target)
            errors.append(err)
            assert abs(err-2*f["drift"]["hand"][side])<1e-8
            ux,uy=wx-ex,wy-ey
            vx,vy=cos(radians(g["hand"])),sin(radians(g["hand"]))
            bend=abs(degrees(atan2(ux*vy-uy*vx,ux*vx+uy*vy)))
            assert abs(bend-g["axisChange"])<1e-8
            bends.append(bend)
    result[name]={"wrist_targets":len(errors),"maximum_error_export_px":max(errors),
                  "peak_centerline_change_degrees":max(bends),"checks_above_one_px":sum(v>1 for v in errors)}
assert not META["errors"] and not META["network"]
assert len(FRAMES)==63
(OUT/"IndependentChecks.json").write_text(json.dumps(result,indent=2)+"\n",encoding="utf-8")
print(result)
