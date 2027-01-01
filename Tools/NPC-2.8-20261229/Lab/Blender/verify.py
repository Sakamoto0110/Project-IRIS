"""Verify a reopened, packed Iris.blend without evaluating embedded Python."""
import argparse
import json
import math
import sys
from pathlib import Path

import bpy
from mathutils import Vector

OUT=Path(__file__).resolve().parents[2]/"artifacts"/"Blender"
FILE=Path(bpy.data.filepath)
SCENE=bpy.context.scene
RIG=bpy.data.objects["Iris • A09"]
B=RIG.pose.bones
REPORT={}
CASES=((1,"neutral"),(24,"greeting"),(48,"peace"),(72,"explain"),(96,"thumb"),(120,"reset"))
CHAINS=[(f"{a}.{s}",f"{p}.{s}",f"DEF-{upper}.{s}",f"DEF-{lower}.{s}",f"DEF-{tip}.{s}")
        for s in "RL" for a,p,upper,lower,tip in
        (("Wrist","Elbow","Upper","Forearm","Hand"),("Ankle","Knee","Thigh","Shin","Foot"))]
UNIT=.01


def refresh():
    RIG.update_tag()
    bpy.context.view_layer.update()


def set_frame(frame):
    SCENE.frame_set(frame)
    refresh()


def check(test,error):
    if not test:
        raise AssertionError(error)


def before():
    check(FILE.resolve()==(OUT/"Iris.blend").resolve(),"Open Iris.blend first.")
    check(not bpy.context.preferences.filepaths.use_scripts_auto_execute,"Auto execution must stay disabled.")
    check(not bpy.data.libraries,"External library link")
    check(not any(t.use_module for t in bpy.data.texts),"Executable embedded text")
    imgs=[img for img in bpy.data.images if img.source=="FILE"]
    check(len(imgs)==92,"Unexpected number of image assets")
    check(all(im.packed_file and im.packed_file.size>0 and im.size[0]>0 and im.size[1]>0 for im in imgs),"Missing packed image")
    check(all(not Path(bpy.path.abspath(im.filepath)).is_file() for im in imgs),"Test needs to exercise packed data exclusively.")
    check(SCENE.camera.data.type=="ORTHO","Non-orthographic camera")
    check(SCENE.render.film_transparent and SCENE.render.image_settings.color_mode=="RGBA","Expected transparency")
    check(SCENE.view_settings.view_transform=="Standard","Unexpected view transform")
    check(RIG.mode=="POSE" and RIG.data.bones.active.name=="Wrist.R","Startup pose mode")
    check(SCENE.frame_current==1,"Expected neutral on open")
    spaces=[a.spaces.active for a in bpy.context.screen.areas if a.type=="VIEW_3D"]
    check(any(v.region_3d.view_perspective=="CAMERA" and v.overlay.show_bones and v.shading.type=="MATERIAL" for v in spaces),"Saved viewport")
    check(RIG.show_in_front,"Hidden controls")
    controls=[pb for pb in B if pb.custom_shape]
    check(len(controls)==24,"Unexpected number of widgets")
    check(all(not p.bone.hide_select and any(c.is_visible for c in p.bone.collections) for p in controls),"Unselectable pose controls")
    check(len([f for f in SCENE.timeline_markers])==6,"Pose markers")
    check(not RIG.data.collections["90  Mechanism"].is_visible,"Mechanism visible at startup")
    REPORT.update(blender=bpy.app.version_string,file=FILE.name,bytes=FILE.stat().st_size,
                  autoExecution=False,packedImages=len(imgs),externalLibraries=0,
                  poseWidgets=len(controls),bones=len(B),camera="orthographic",
                  resolution=[SCENE.render.resolution_x,SCENE.render.resolution_y],
                  alpha="RGBA",view="Standard",stageDefault=False,
                  verification="Fresh background session with no external texture files loaded")
    # The labelled guide is drawn directly from the saved widget topology.
    widgets={}
    for p in controls:
        mat=RIG.matrix_world@p.matrix
        verts=[]
        for v in p.custom_shape.data.vertices:
            pt=mat@v.co
            verts.append([round(512+pt.x/UNIT,3),round(768-pt.y/UNIT,3)])
        widgets[p.name]=dict(verts=verts,edges=[list(e.vertices) for e in p.custom_shape.data.edges],
                             color=[round(c*255) for c in p.color.custom.normal],
                             translate=not p.lock_location[0],rotate=not p.lock_rotation[2])
    return widgets


def drivers():
    ids=list(bpy.data.objects)+list(bpy.data.shape_keys)+[mat.node_tree for mat in bpy.data.materials if mat.node_tree]
    all_curves=[(obj.name,fc) for obj in ids if obj.animation_data for fc in obj.animation_data.drivers]
    failed=[(name,fc.data_path,fc.driver.expression) for name,fc in all_curves
            if not fc.driver.is_simple_expression or not fc.is_valid or not fc.driver.is_valid]
    check(not failed,"Driver errors "+repr(failed))
    check(len(all_curves)>=220,"Missing driver links")
    REPORT["nativeSimpleDrivers"]=len(all_curves)
    REPORT["driverFailures"]=failed


def tip_error(target,pole,upper,lower,tip):
    a,b,t=B[upper],B[lower],B[tip]
    err=(b.tail-B[target].head).length/UNIT
    check((a.tail-b.head).length/UNIT<.002 and (b.tail-t.head).length/UNIT<.002,
          f"Discontinuous chain {target}")
    check(abs((a.tail-a.head).length-a.bone.length)/UNIT<.002,"Upper length changed")
    check(abs((b.tail-b.head).length-b.bone.length)/UNIT<.002,"Lower length changed")
    check((t.y_axis-B[target].y_axis).length<.001,"Unexpected wrist or shoe orientation")
    return err


def controls():
    cases=[]
    for target,pole,upper,lower,tip in CHAINS:
        set_frame(1)
        length=B[upper].bone.length+B[lower].bone.length
        base=B[upper].head.copy()
        target_rest=B[target].head.copy()
        pole_rest=B[pole].head.copy()
        direction=Vector((.26,-1.,0)).normalized()
        normal=Vector((-direction.y,direction.x,0))
        expected=base+direction*length*.68
        B[target].location=expected-target_rest
        B[target].rotation_euler.z=.41
        points=[]
        for side in [-1,1]:
            B[pole].location=base+direction*(.45*length)+normal*(side*1.35)-pole_rest
            refresh()
            err=tip_error(target,pole,upper,lower,tip)
            check(err<.01,"Target missed "+target)
            lateral=(B[upper].tail-base).dot(normal)
            check(side*lateral>.1,"Unexpected pole side "+target)
            points.append(round(lateral/UNIT,4))
        B[target].location=base+direction*(length+2)-target_rest
        refresh()
        reach=(B[lower].tail-base).length
        check(abs(reach-length)/UNIT<.02,"No reach clamp "+target)
        cases.append(dict(target=target,pole=pole,lateralOffsets=points,
                          reachableErrorPx=round(err,5),maxReachPx=round(reach/UNIT,4)))
    REPORT["ikReversalTests"]=cases
    set_frame(1)
    B["Root"].rotation_euler.z=.05
    B["Root"].location.x=.35
    refresh()
    check(max(tip_error(*c) for c in CHAINS)<.02,"Root transform broke IK")
    set_frame(1)
    REPORT["weightChecks"]={}
    for bone,obj,angle in (("Sleeve.R","sleeveR",.11),("Ear.L","earL",.19),
                           ("Tail.04","tail",.22),("Head","hairFace",.16),
                           ("Torso","top",.12),("Hips","hips",.07)):
        original=bpy.data.objects["A09 • "+obj]
        def vertices():
            mesh=original.evaluated_get(bpy.context.evaluated_depsgraph_get()).data
            return [v.co.copy() for v in mesh.vertices]
        before=vertices()
        B[bone].rotation_euler.z=angle
        refresh()
        after=vertices()
        maximum=max((v-w).length for v,w in zip(before,after))/UNIT
        check(maximum>2,"No deformation "+obj)
        REPORT["weightChecks"][bone]=round(maximum,4)
        set_frame(1)


def visible(prefix):
    result=[]
    for ob in SCENE.objects:
        if not ob.name.startswith(prefix):
            continue
        check(ob.hide_viewport==ob.hide_render,"Different preview and render visibility "+ob.name)
        if not ob.hide_render:
            result.append(ob.name)
    return result


def swaps():
    set_frame(1)
    for s in "RL":
        wrist=B["Wrist."+s]
        for pose in range(13):
            for palm in (False,True):
                wrist["Pose"]=pose
                wrist["Palm"]=palm
                refresh()
                choices=visible("Hand."+s+" •")
                source=visible("A09 • hand"+s)
                check(len(choices)+len(source)==1,"Hand visibility")
                if pose:
                    check(len(choices)==1 and f" • {pose:02d} " in choices[0] and
                          choices[0].endswith("palm" if palm else "back"),"Wrong hand swap")
                else:
                    check(len(source)==1,"Original hand missing")
        wrist["Front"]=True
        refresh()
        check(bpy.data.objects["A09 • fore"+s].location.z>.43,"Forearm could not move forward")
        wrist["Front"]=False
        refresh()
        check(bpy.data.objects["A09 • fore"+s].location.z<.27,"Forearm could not move behind torso")
        set_frame(1)
    for prop,count in (("Expression",16),("Speech",9)):
        for n in range(count):
            B["Head"][prop]=n
            refresh()
            seen=visible(prop+" •")
            check(len(seen)==(0 if n==0 else 2 if prop=="Speech" else 1),f"{prop} {n}")
            if n:
                check(any(f" • {n:02d} " in v for v in seen),"Wrong overlay")
    for mask in range(4):
        for j,s in enumerate("RL"):
            B["Head"]["Blink."+s]=bool(mask&(1<<j))
        refresh()
        check(len(visible("Blink."))==mask.bit_count(),"Blink mismatch")
    set_frame(1)
    for enabled in (True,False):
        B["Root"]["Backdrop"]=enabled
        refresh()
        check(len(visible("Stage •"))==int(enabled) and len(visible("Contact •"))==4*int(enabled),"Backdrop mismatch")
    REPORT["swapsChecked"]={"handStates":52,"expressionStates":16,"speechStates":9,
                            "eyelidCombinations":4,"stageStates":2,"forearmDepthStates":4}


def proofs(write):
    folder=OUT/"renders"
    if write:
        folder.mkdir(exist_ok=True)
    poses=[]
    for frame,name in CASES:
        set_frame(frame)
        errors={c[0]:round(tip_error(*c),6) for c in CHAINS}
        check(max(errors.values())<.02,"Pose IK errors "+str(errors))
        pose={"frame":frame,"name":name,"tipErrorsPx":errors,
              "expression":B["Head"]["Expression"],"speech":B["Head"]["Speech"],
              "hands":[B["Wrist."+s]["Pose"] for s in "RL"]}
        poses.append(pose)
        if write and frame!=120:
            paths=[]
            for backdrop in (False,True):
                B["Root"]["Backdrop"]=backdrop
                refresh()
                file=folder/(f"{frame:03d}-{name}"+("-stage" if backdrop else "")+".png")
                SCENE.render.filepath=str(file)
                bpy.ops.render.render(write_still=True)
                check(file.is_file() and file.stat().st_size>100000,"Missing render")
                paths.append(file.name)
            pose["renders"]=paths
            B["Root"]["Backdrop"]=False
            refresh()
    REPORT["poses"]=poses
    set_frame(1)


def main():
    args=argparse.ArgumentParser()
    args.add_argument("--render",action="store_true")
    cfg=args.parse_args(sys.argv[sys.argv.index("--")+1:] if "--" in sys.argv else [])
    widgets=before()
    controls()
    swaps()
    proofs(cfg.render)
    drivers()
    REPORT["result"]="passed"
    print(json.dumps(REPORT,indent=2))
    if cfg.render:
        (OUT/"validation.json").write_text(json.dumps(REPORT,indent=2)+"\n",encoding="utf-8")
        (OUT/"controls.json").write_text(json.dumps(widgets,ensure_ascii=False)+"\n",encoding="utf-8")


if __name__=="__main__":
    main()
