"""Read-only geometric checks on evaluated 3D motion."""
from geometry import *
from layout import *
from motion import SEQUENCE
import json

def report(scene,rig,meshes,path,full=False):
    poses=[]
    frame0=scene.frame_current
    frames=list(range(1,scene.frame_end+1)) if full else [f for f,_ in SEQUENCE]
    pb=rig.pose.bones
    def angle(a,b):
        return m.degrees(a.angle(b))
    limits={}
    for frame in frames:
        scene.frame_set(frame)
        row={'frame':frame,'name':dict(SEQUENCE).get(frame,'')}
        for s,side in SIDES:
            for origin,middle,eff,ctrl,pole in [('upper','fore','hand','Hand','Elbow'),('thigh','calf','foot','Foot','Knee')]:
                a,b,c,t=(pb[k+'.'+side] for k in [origin,middle,eff,'IK.'+ctrl])
                err=(b.tail-t.head).length/SCALE
                reach=((t.head-a.head).length-a.length-b.length)/SCALE
                # Longitudinal axis flexion. Roll is independent of this measure.
                midangle=angle(a.vector,b.vector)
                lift=angle(b.vector,c.vector)
                row[ctrl+'.'+side]=[round(err,4),round(reach,3),round(midangle,2),round(lift,2)]
                for key,val in [('reach',reach),('error',err),('flex',midangle),('lift',lift)]:
                    tag=ctrl+' '+key
                    if tag not in limits or limits[tag][0]<val:limits[tag]=(val,frame,side)
        if frame in [35,63,73]:
            basis=rig.pose.bones['hand.R'].matrix
            inv=basis.inverted()
            for f in FINGERS:
                ss=[pb[f+'.'+str(i)+'.R'] for i in [1,2,3]]
                coords=[tuple(round(x/SCALE,1) for x in inv@v) for v in [ss[0].head,*[p.tail for p in ss]]]
                row[f]=coords
        poses.append(row)
    scene.frame_set(frame0)
    path.write_text(json.dumps({'limits':limits,'poses':poses},indent=2))
    print('Motion limits',limits)
