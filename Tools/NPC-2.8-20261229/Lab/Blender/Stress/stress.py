"""Qualify the packed Iris scene by exercising Blender's evaluated dependency graph."""
import argparse
from collections import Counter, defaultdict
import cmath
import hashlib
import json
import math
from pathlib import Path
import random
import struct
import sys
import time

import bpy

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[2]
SOURCE = ROOT / "artifacts" / "Blender" / "Iris.blend"
OUT = ROOT / "artifacts" / "benchmarks" / "BlenderStress"
COPY = HERE / "cache" / "roundtrip-test.blend"
EXPECTED = "2f5643c8c2b7146491eafa697e209c5a911f8201047c21f39cd9677ad7ef4010"
FILE = Path(bpy.data.filepath).resolve()
SCENE = bpy.context.scene
RIG = bpy.data.objects["Iris • A09"]
B = RIG.pose.bones
CONTROLS = tuple(p.name for p in B if p.custom_shape)
BONES = tuple(p.name for p in B)
OBJECTS = tuple(o for o in SCENE.objects if o.type=="MESH" and not o.name.startswith("WGT-"))
DRIVERS = tuple(fc for data in list(bpy.data.objects)+list(bpy.data.shape_keys)+
                [m.node_tree for m in bpy.data.materials if m.node_tree]
                if data.animation_data for fc in data.animation_data.drivers)
UNIT = .01
VERSION = 1
SEED = 0xA09539
SIDES = "RL"
PROPS = {"Root":("Backdrop",),"Head":("Expression","Speech","Blink.R","Blink.L"),
         "Wrist.R":("Pose","Palm","Front"),"Wrist.L":("Pose","Palm","Front")}
NAMES = ("original","relaxed","open","fist","point","peace","wave","pinch","thumb","ok","call","horns","paw")
EXP = ("neutral","smile","happy","laughing","wink","curious","shy","smug","skeptical","determined",
       "angry","sad","worried","startled","sleepy","blink")
SPEECH = ("rest","A","E","I","O","U","F","L","M")
CHAINS = tuple((a+"."+s,p+"."+s,"DEF-"+upper+"."+s,"DEF-"+lower+"."+s,"DEF-"+tip+"."+s,root+"."+s)
               for s in SIDES for a,p,upper,lower,tip,root in (
                   ("Wrist","Elbow","Upper","Forearm","Hand","Shoulder"),
                   ("Ankle","Knee","Thigh","Shin","Foot","MCH-Hip")))
REST = {n: complex(p.bone.head_local.x,p.bone.head_local.y) for n,p in B.items()}
LENGTH = {n: abs(complex(p.bone.tail_local.x,p.bone.tail_local.y)-REST[n]) for n,p in B.items()}
INTENT = (["interior"]*10 + ["exterior"]*3 + ["insideMin"]*2 +
          ["outerMinus","outerPlus","innerMinus","innerPlus","atMax","atMin",
           "coincident","poleNearAxis","poleOnAxis"])
SAVED = ((7,0),(13,21),(37,22),(59,72),(85,187),(95,481),(111,1001),(113,2400))
MARKERS=(1,24,48,72,96,120)
ALWAYS = {"A09 • "+k for k in ("tail","hips","hairFace","top")}
for s in SIDES:
    ALWAYS.update("A09 • "+k+s for k in ("upper","fore","thigh","shin","sleeve","foot","ear"))
    ALWAYS.update("Joint • "+k+"."+s for k in ("Wrist","Knee","Elbow"))
STAGE = {"Stage • backdrop"} | {"Contact • "+k+"."+s for k in ("soft","sole") for s in SIDES}
STATS = defaultdict(list)
WORST = {}
COUNTS = Counter()
CASES = Counter()
COVER = defaultdict(set)
FAULTS = Counter()
DETAILS = []
CHANGES = Counter()
UPDATE_TIMES = []
PREVIOUS = None


def sha(data):
    return hashlib.sha256(data).hexdigest()


def file_sha(p):
    return sha(p.read_bytes())


def dump(filename,data):
    (OUT/filename).write_text(json.dumps(data,indent=2,ensure_ascii=False,allow_nan=False)+"\n",encoding="utf-8")


def require(test,reason):
    if not test:
        raise RuntimeError(reason)


def failure(key,index,detail):
    FAULTS[key]+=1
    if len(DETAILS)<50:
        DETAILS.append(dict(check=key,case=index,detail=str(detail)))


def stat(key,x,index,name="",limit=None):
    require(math.isfinite(x),f"{index} {name} non-finite {key}")
    STATS[key].append(x)
    if key not in WORST or x>WORST[key]["max"]:
        WORST[key]=dict(max=x,case=index,channel=name)
    if limit is not None and x>limit:
        failure(key,index,f"{name} {x:.8g} > {limit}")


def distribution(seq):
    seq=sorted(seq)
    result={"count":len(seq)}
    if seq:
        for key,q in (("p50",.5),("p95",.95),("p99",.99),("max",1)):
            result[key]=round(seq[math.ceil(len(seq)*q)-1],9)
    return result


def check_drivers():
    invalid=[(d.data_path,d.array_index) for d in DRIVERS if
             not d.is_valid or not d.driver.is_valid or not d.driver.is_simple_expression]
    require(len(DRIVERS)==240 and not invalid,f"Driver mismatch {invalid}")


def check_header(mode):
    require(file_sha(SOURCE)==EXPECTED,"The shipped rig differs from the pinned input.")
    expected=COPY if mode=="reload" else SOURCE
    require(FILE==expected.resolve(),"Unexpected .blend input")
    require(bpy.app.background and not bpy.context.preferences.filepaths.use_scripts_auto_execute,
            "Use background Blender with automatic script execution off.")
    require(not bpy.data.libraries,"External .blend library required")
    require(not any(t.use_module for t in bpy.data.texts),"Embedded script present")
    require(len(BONES)==38 and len(CONTROLS)==24 and len(INTENT)==24,"Rig layout mismatch")
    require(len([i for i in bpy.data.images if i.packed_file])==92,"Packed texture count")
    require(all(not Path(bpy.path.abspath(im.filepath)).is_file() for im in bpy.data.images if im.source=="FILE"),"An external texture would invalidate the packed-input test.")
    require(all(ob.name in bpy.data.objects for ob in OBJECTS),"Scene object missing")
    check_drivers()


def pose(index):
    """Generate local input transforms independently of Blender's IK solution."""
    rng=random.Random(SEED+1000003*index)
    def rand(scale):
        return rng.uniform(-scale,scale)
    def xy(scale):
        return complex(rand(scale),rand(scale))
    movement={"Root":xy(1.25),"Hips":xy(.55)}
    spin={"Root":rand(.53),"Hips":rand(.27),"Torso":rand(.4),"Head":rand(.42)}
    for s in SIDES:
        movement["Shoulder."+s]=xy(.14)
        for key,limit in (("Wrist",math.pi),("Ankle",1.15),("Ear",.47),("Sleeve",.24)):
            spin[key+"."+s]=rand(limit)
    for i in range(1,7):
        spin[f"Tail.{i:02d}"]=rand(.32)
    # Work in Root-local coordinates. Controls have upright rest axes. This
    # hierarchy is distinct from the measured world-space bone endpoints.
    hips=REST["Hips"]+movement["Hips"]
    chest=hips+cmath.rect(1,spin["Hips"])*(REST["Torso"]-REST["Hips"])
    anchors={}
    categories={}
    for ci,(target,pole,u,l,tip,base) in enumerate(CHAINS):
        if target.startswith("Wrist"):
            start=chest+cmath.rect(1,spin["Hips"]+spin["Torso"])*(REST[base]+movement[base]-REST["Torso"])
        else:
            start=hips+cmath.rect(1,spin["Hips"])*(REST[base]-REST["Hips"])
        a,b=LENGTH[u],LENGTH[l]
        inner,outer=abs(a-b),a+b
        category=INTENT[(index+ci*7)%len(INTENT)]
        categories[target]=category
        delta=UNIT*10**rng.uniform(-5,-.5)
        d={"exterior":rng.uniform(1.01,2.5)*outer,"insideMin":inner*rng.uniform(.02,.96),
           "outerMinus":outer-delta,"outerPlus":outer+delta,
           "innerMinus":inner-delta,"innerPlus":inner+delta,
           "atMin":inner,"atMax":outer,"coincident":0}.get(category,rng.uniform(inner+.22,outer-.22))
        direction=cmath.rect(1,rng.uniform(-math.pi,math.pi))
        normal=1j*direction
        offset=rng.choice((-1,1))*rng.uniform(.25,2.1)
        if category=="poleNearAxis":
            offset=rng.choice((-1,1))*UNIT*10**rng.uniform(-6,-2)
        elif category=="poleOnAxis":
            offset=0
        target_point=start+direction*d
        pole_point=start+direction*rng.uniform(-1.6,2.6)+normal*offset
        movement[target]=target_point-REST[target]
        movement[pole]=pole_point-REST[pole]
        anchors[target]=tuple(REST["Root"]+movement["Root"]+cmath.rect(1,spin["Root"])*(v-REST["Root"])
                              for v in (start,target_point,pole_point))
    # Coprime permutations cover every pair, including controls hidden by the
    # original-hand selection. These control combinations repeat with new poses.
    hands=(index*367+SEED)%2704
    face=(index*137+SEED)%576
    props={"Root":{"Backdrop":rng.choice((False,True))},
           "Head":{"Expression":face%16,"Speech":face//16%9,"Blink.R":bool(face//144&1),"Blink.L":bool(face//288)}}
    for s,code in zip(SIDES,(hands%52,hands//52)):
        props["Wrist."+s]={"Pose":code%13,"Palm":bool(code//13&1),"Front":bool(code//26)}
    return movement,spin,props,anchors,categories


def change(data,record=True):
    movement,spin,props,_,_=data
    for name,v in movement.items():
        B[name].location=(v.real,v.imag,0)
    for name,value in spin.items():
        B[name].rotation_euler.z=value
    for n,items in props.items():
        for key,value in items.items():
            B[n][key]=value
    t=time.perf_counter()
    RIG.update_tag()
    bpy.context.view_layer.update()
    if record:
        UPDATE_TIMES.append((time.perf_counter()-t)*1000)


def expected_layers(props):
    targets=set(ALWAYS)
    hand_names={}
    for s in SIDES:
        state=props["Wrist."+s]
        n=state["Pose"]
        label=f"Hand.{s} • {n:02d} {NAMES[n]} • "+("palm" if state["Palm"] else "back")
        hand_names[s]=label if n else "A09 • hand"+s
        targets.add(hand_names[s])
        if props["Head"]["Blink."+s]:
            targets.add("Blink."+s)
    emotion=props["Head"]["Expression"]
    speech=props["Head"]["Speech"]
    if emotion:
        targets.add(f"Expression • {emotion:02d} {EXP[emotion]}")
    if speech:
        targets.add("Speech • clear mouth")
        targets.add(f"Speech • {speech:02d} {SPEECH[speech]}")
    if props["Root"]["Backdrop"]:
        targets.update(STAGE)
    return targets,hand_names


def capture():
    graph=bpy.context.evaluated_depsgraph_get()
    rig=RIG.evaluated_get(graph)
    bones=rig.pose.bones
    matrices=[val for name in BONES for row in bones[name].matrix for val in row]
    require(all(map(math.isfinite,matrices)),"Non-finite pose matrix")
    render={o.name for o in OBJECTS if not o.hide_render}
    viewport={o.name for o in OBJECTS if not o.hide_viewport}
    depths=[o.location.z for o in OBJECTS]
    keys=[bpy.data.objects["A09 • "+part+s].data.shape_keys.key_blocks[1].value for s in SIDES
          for part in ("upper","fore","thigh","shin")]
    values=matrices+depths+keys
    mask=bytes([(not o.hide_render)+2*(not o.hide_viewport) for o in OBJECTS])
    digest=sha(struct.pack(f"<{len(values)}f",*values)+mask)
    return graph,bones,render,viewport,digest


def xy(v):
    return complex(v.x,v.y)


def cross(a,b):
    return (a.conjugate()*b).imag


def geometry(index,bones,data):
    _,spin,_,anchors,categories=data
    for target,pole,u,l,tip,base in CHAINS:
        p,q,t=bones[u],bones[l],bones[tip]
        a,b=LENGTH[u],LENGTH[l]
        inner,outer=abs(a-b),a+b
        s=xy(bones[base].head);r=xy(p.head);e=xy(p.tail);end=xy(q.tail)
        stat("anchorJoinPx",abs(s-r)/UNIT,index,target,.01)
        g=xy(bones[target].head);w=xy(bones[pole].head)
        axis=g-s
        d=abs(axis)
        intended=categories[target]
        CASES[intended]+=1
        stat("inputHierarchyPx",max(abs(v-ref) for v,ref in zip((s,g,w),anchors[target]))/UNIT,index,target,.01)
        stat("lengthPx",max(abs(abs(e-r)-a),abs(abs(end-xy(q.head))-b))/UNIT,index,target,.01)
        stat("seamPx",max(abs(e-xy(q.head)),abs(end-xy(t.head)))/UNIT,index,target,.01)
        stat("copiedRotation",abs(xy(t.y_axis)-xy(bones[target].y_axis)),index,target,.0001)
        stat("targetRotation",abs(xy(t.y_axis)-1j*cmath.rect(1,spin["Root"]+spin[target])),index,target,.0001)
        # The closest point in the reach annulus is unique except at its
        # centre. At that point only radius is constrained.
        radius=min(max(d,inner),outer)
        radial=abs(abs(end-s)-radius)/UNIT
        expected=s+axis*(radius/d) if d else None
        miss=(abs(expected-end)/UNIT if expected is not None else radial)
        category="reachable" if inner<=d<=outer else "tooClose" if d<inner else "tooFar"
        COUNTS[category]+=1
        stat("projectedEndpointPx",miss,index,target,.5)
        stat(category+"EndpointPx",miss,index,target)
        stat("radiusPx",radial,index,target,.5)
        if category=="reachable":
            stat("rawReachableTargetPx",abs(end-g)/UNIT,index,target,.5)
        if d<.001*UNIT:
            COUNTS["centreBelow0.001px"]+=1
            if d and abs(g-r):
                alt=r+(g-r)*inner/abs(g-r)
                stat("sensitivityToLinkOriginPx",abs(alt-expected)/UNIT,index,target)
        else:
            stat("nonCentralEndpointPx",miss,index,target)
        if not d:
            COUNTS["exactCentre"]+=1
            continue
        unit=axis/d
        # Derive both admissible middle joints by circle intersection and
        # Heron's formula, independent of the rig's angle expressions.
        along=(radius*radius+a*a-b*b)/(2*radius)
        height=math.sqrt(max(0,(outer*outer-radius*radius)*(radius*radius-inner*inner)))/(2*radius)
        at=s+unit*along
        centre_error=min(abs(e-at-1j*unit*height),abs(e-at+1j*unit*height))/UNIT
        stat("nearestJointPx",centre_error,index,target,.5)
        pole_distance=cross(unit,w-s)/UNIT
        branch_distance=cross(unit,e-s)/UNIT
        if height/UNIT<.25:
            COUNTS["nearStraightOrFolded"]+=1
        elif abs(pole_distance)<.001:
            COUNTS["poleAmbiguous"]+=1
            if pole_distance*branch_distance<0:
                COUNTS["ambiguousSideDifferences"]+=1
        else:
            COUNTS["poleResolved"]+=1
            if pole_distance*branch_distance<=0:
                failure("poleSide",index,target)
        if intended=="interior":
            stat("interiorEndpointPx",miss,index,target)
    for s in SIDES:
        u=bones["DEF-Upper."+s]
        sleeve=bones["Sleeve."+s]
        stat("sleeveAnchorPx",abs(xy(sleeve.head)-xy(u.head))/UNIT,index,s,.01)
        z=xy(u.y_axis)/(REST["DEF-Forearm."+s]-REST["DEF-Upper."+s])*LENGTH["DEF-Upper."+s]
        stat("sleeveRotation",abs(xy(sleeve.y_axis)-1j*z*cmath.rect(1,spin["Sleeve."+s])),index,s,.0001)
    stat("maxOutOfPlanePx",max(abs(p.head.z)+abs(p.tail.z) for p in bones)/UNIT,index,limit=.001)

def visuals(index,snap,data):
    global PREVIOUS
    graph,bones,render,viewport,_=snap
    props=data[2]
    expected,hand_names=expected_layers(props)
    if render!=expected:
        failure("render",index,dict(omitted=sorted(expected-render),extra=sorted(render-expected)))
    if viewport!=expected:
        failure("viewport",index,dict(omitted=sorted(expected-viewport),extra=sorted(viewport-expected)))
    # Check actual view-layer membership in addition to the visibility flags.
    view={o.name for o in OBJECTS if o.visible_get(view_layer=bpy.context.view_layer)}
    if view!=expected:
        failure("actualLayer",index,dict(omitted=sorted(expected-view),extra=sorted(view-expected)))
    COVER["pairedHands"].add(tuple(tuple(props["Wrist."+s].values()) for s in SIDES))
    COVER["face"].add(tuple(props["Head"].values()))
    COVER["backdrop"].add(props["Root"]["Backdrop"])
    if PREVIOUS:
        for n,keys in PROPS.items():
            for k in keys:
                CHANGES[n+"."+k]+=int(PREVIOUS[n][k]!=props[n][k])
    PREVIOUS=props
    def obj(name):
        return bpy.data.objects[name].evaluated_get(graph)
    def depth(name):
        return obj(name).matrix_world.translation.z
    for s in SIDES:
        wrist=props["Wrist."+s]
        sleeve="A09 • sleeve"+s
        fore="A09 • fore"+s
        upper="A09 • upper"+s
        hand=hand_names[s]
        torso=depth("A09 • top")
        front=wrist["Front"]
        correct=(depth(upper)<torso<depth(sleeve)<depth("A09 • hairFace")<depth(fore)<depth(hand)
                 if front else depth(upper)<depth(fore)<depth(hand)<torso<depth(sleeve)<depth("A09 • hairFace"))
        if not correct:
            failure("depth",index,s)
        # Probe an actual deformed vertex of each active hand and sleeve
        # against the independent bind-space transform.
        for label,bone in ((hand,"DEF-Hand."+s),(sleeve,"Sleeve."+s)):
            vertex=index%4
            attached=obj(label)
            current=attached.data.vertices[vertex].co
            base=bpy.data.objects[label].data.vertices[vertex].co
            predicted=bones[bone].matrix @ B[bone].bone.matrix_local.inverted() @ base
            stat("meshAttachmentPx",(current-predicted).length/UNIT,index,label,.01)
        # All four shape keys must produce finite values in the unit interval.
        for part in ("upper","fore","thigh","shin"):
            val=bpy.data.objects["A09 • "+part+s].data.shape_keys.key_blocks[1].value
            if not (0<=val<=1):
                failure("shapeKey",index,f"{part}.{s} {val}")
            COVER["bendKeys"].add((part,s,0 if val==0 else 1 if val==1 else .5))
    if index%100==0:
        check_drivers()


def run_batch(count):
    global PREVIOUS
    PREVIOUS=None
    SCENE.frame_set(1)
    neutral=capture()[-1]
    outputs=[]
    start=time.perf_counter()
    for i in range(count):
        data=pose(i)
        change(data)
        snap=capture()
        geometry(i,snap[1],data)
        visuals(i,snap,data)
        outputs.append(snap[-1])
        if i%512==511:
            print("Checked",i+1,"poses.",len(FAULTS),"categories of failures.",flush=True)
            time.sleep(.035)
    first_time=time.perf_counter()-start
    print("Primary pass",round(first_time,3),"s",flush=True)
    start=time.perf_counter()
    for i in reversed(range(count)):
        data=pose(i)
        change(data,False)
        result=capture()[-1]
        if result!=outputs[i]:
            failure("reverseOrderReplay",i,result)
        if i%512==0:
            time.sleep(.035)
    replay_time=time.perf_counter()-start
    # Timeline restores keyed channels. The room switch is deliberately unkeyed.
    B["Root"]["Backdrop"]=False
    SCENE.frame_set(1)
    RIG.update_tag()
    bpy.context.view_layer.update()
    reverted=capture()[-1]
    if reverted!=neutral:
        failure("revertFrameOne",1,[neutral,reverted])
    check_drivers()
    coverage={k:len(v) for k,v in COVER.items()}
    for key,wanted in {"pairedHands":2704,"face":576,"backdrop":2}.items():
        if count>=2704 and coverage[key]!=wanted:
            failure("coverage",0,f"{key}: {coverage[key]} of {wanted}")
    stats={key:{**distribution(vals),"worst":WORST[key]} for key,vals in STATS.items()}
    report=dict(schemaVersion=VERSION,blender=bpy.app.version_string,source=SOURCE.name,
                sha256=EXPECTED,scriptAutoexec=False,packedImages=92,nativeDrivers=len(DRIVERS),
                seed=SEED,poseCount=count,chainsPerPose=4,reverseReplayCount=count,
                testedChains=4*count,inputs=CASES,observations=COUNTS,
                uniqueStates=coverage,transitionCounts=CHANGES,statistics=stats,
                mainSeconds=round(first_time,4),reverseReplaySeconds=round(replay_time,4),
                primaryViewLayerUpdateMs=distribution(UPDATE_TIMES),
                digest=sha("".join(outputs).encode("ascii")),distinctOutputHashes=len(set(outputs)),
                neutralRestored=reverted==neutral,failureCounts=FAULTS,failures=DETAILS)
    return report,outputs


def boundary_probes():
    """Measure the branch jump near a pole and the fully folded centre."""
    B["Root"]["Backdrop"]=False
    rows=[]
    for target,pole,u,l,tip,base in CHAINS:
        SCENE.frame_set(1)
        start=xy(B[base].head)
        length=LENGTH[u]+LENGTH[l]
        direction=complex(0,-1)
        across=complex(1,0)
        samples=[]
        def place(name,pos):
            d=pos-REST[name]
            B[name].location=(d.real,d.imag,0)
        def evaluate(label,step):
            RIG.update_tag()
            bpy.context.view_layer.update()
            evaluated=RIG.evaluated_get(bpy.context.evaluated_depsgraph_get()).pose.bones
            point=xy(evaluated[u].tail)-start
            end=xy(evaluated[l].tail)-start
            require(all(math.isfinite(q) for q in (point.real,point.imag,end.real,end.imag)),"Boundary probe")
            samples.append(dict(test=label,inputPx=step,middlePx=[point.real/UNIT,point.imag/UNIT],
                                endpointPx=[end.real/UNIT,end.imag/UNIT]))
        place(target,start+direction*length*.68)
        for x in (-.02,-.001,0,.001,.02):
            place(pole,start+direction*length*.37+across*(x*UNIT))
            evaluate("pole",x)
        place(pole,start+direction*1.25)
        for x in (-.02,-.001,0,.001,.02):
            place(target,start+across*(x*UNIT))
            evaluate("centre",x)
        before,after=samples[0],samples[4]
        across_pole=math.dist(before["middlePx"],after["middlePx"])
        across_centre=math.dist(samples[5]["endpointPx"],samples[9]["endpointPx"])
        if before["middlePx"][0]>=0 or after["middlePx"][0]<=0:
            failure("poleTransition",-1,target)
        if abs(across_centre-2*abs(LENGTH[u]-LENGTH[l])/UNIT)>.02:
            failure("innerLimitTransition",-1,target)
        rows.append(dict(target=target,poleReversalTravelPx=round(across_pole,6),
                         foldedReversalTravelPx=round(across_centre,6),samples=samples))
    SCENE.frame_set(1)
    return rows

def key_all(frame):
    for name in CONTROLS:
        p=B[name]
        if not p.lock_location[0]:
            for j in range(2):
                p.keyframe_insert(data_path="location",index=j,frame=frame,group=name)
        if not p.lock_rotation[2]:
            p.keyframe_insert(data_path="rotation_euler",index=2,frame=frame,group=name)
    for name,props in PROPS.items():
        for key in props:
            B[name].keyframe_insert(data_path='["'+key+'"]',frame=frame,group=name)


def control_hash():
    state={n:[*B[n].location,*B[n].rotation_euler] for n in CONTROLS}
    state["properties"]={n:{k:B[n][k] for k in props} for n,props in PROPS.items()}
    return sha(json.dumps(state,sort_keys=True,allow_nan=False).encode())


def keyed_copy(outputs):
    reference={}
    for frame in MARKERS:
        SCENE.frame_set(frame)
        B["Root"]["Backdrop"]=False
        B["Root"].keyframe_insert(data_path='["Backdrop"]',frame=frame,group="Root")
        RIG.update_tag()
        bpy.context.view_layer.update()
        reference[str(frame)]={"source":"shipped","controls":control_hash(),"output":capture()[-1]}
    for frame,i in SAVED:
        SCENE.frame_set(frame)
        change(pose(i),False)
        key_all(frame)
        SCENE.frame_set(frame)
        result=capture()[-1]
        if i<len(outputs) and result!=outputs[i]:
            failure("keyedPoseDiffers",i,frame)
        reference[str(frame)]={"source":"edit","case":i,"controls":control_hash(),"output":result}
    # The duplicate is only a transient test fixture. No Blender operation in
    # this harness ever targets the supplied file for saving.
    require(FILE==SOURCE.resolve() and COPY.resolve().parent==HERE.resolve()/"cache","Invalid copy path")
    COPY.parent.mkdir(exist_ok=True)
    bpy.context.preferences.filepaths.save_version=0
    result=bpy.ops.wm.save_as_mainfile(filepath=str(COPY),compress=True,copy=True,relative_remap=False)
    require("FINISHED" in result and COPY.is_file(),"Failed to save test copy")
    require(Path(bpy.data.filepath).resolve()==FILE and file_sha(SOURCE)==EXPECTED,"Input changed")
    return {"copySha256":file_sha(COPY),"startupFrame":SCENE.frame_current,"frames":reference}


def reload_copy(reference):
    require(FILE==COPY.resolve() and file_sha(COPY)==reference["copySha256"],"Wrong saved copy")
    require(SCENE.frame_current==reference["startupFrame"],"The saved timeline position changed.")
    results=[]
    frames=list(map(int,reference["frames"]))
    random.Random(SEED+29).shuffle(frames)
    for frame in frames:
        expected=reference["frames"][str(frame)]
        SCENE.frame_set(frame)
        before=control_hash()
        snap=capture()
        if before!=expected["controls"]:
            failure("controlsAfterReload",frame,before)
        if snap[-1]!=expected["output"]:
            failure("outputAfterReload",frame,snap[-1])
        change(pose(13000+frame),False)
        changed=capture()[-1]
        if changed==snap[-1]:
            failure("noChangeOnEdit",frame,changed)
        SCENE.frame_set(1 if frame!=1 else 120)
        SCENE.frame_set(frame)
        restored=capture()[-1]
        if restored!=snap[-1] or control_hash()!=before:
            failure("copyEditRevert",frame,restored)
        results.append({"frame":frame,"source":expected["source"],"controlsMatch":before==expected["controls"],
                        "outputsMatch":snap[-1]==expected["output"],"editChanged":changed!=snap[-1],
                        "revertRestored":restored==snap[-1] and control_hash()==before})
    check_drivers()
    return {"newBlenderProcess":True,"autoexec":False,"remainingPackedImages":92,
            "caseCount":len(SAVED),"unchangedMarkerCount":len(MARKERS),
            "copySha256":reference["copySha256"],"observations":results}


def write_summary(data):
    stats=data["statistics"]
    obs=data["observations"]
    cov=data["uniqueStates"]
    rt=data["roundTrip"]
    q=data["primaryViewLayerUpdateMs"]
    status=data["result"].upper()
    rows=[
        ("Reachable target", "rawReachableTargetPx"),
        ("Unreachable outer projection","tooFarEndpointPx"),
        ("Unreachable inner projection","tooCloseEndpointPx"),
        ("All projected endpoints","projectedEndpointPx"),
        ("Distance to the nearest possible elbow or knee","nearestJointPx"),
        ("Link length","lengthPx"),
        ("Solver anchor to first link","anchorJoinPx"),
        ("Joint seam","seamPx"),
        ("Hand or sleeve vertex attachment","meshAttachmentPx"),
    ]
    lines=["# Iris Blender driver stress test","",
           f"**{status}** on Blender {data['blender']} with Python auto-execution disabled and two worker threads.",
           "",
           f"The primary run evaluated {data['poseCount']:,} poses and {data['testedChains']:,} limb targets. "
           f"It replayed {data['reverseReplayCount']:,} poses in reverse order. "
           f"The source had {data['packedImages']} packed images and {data['nativeDrivers']} native expression drivers.",
           "",
           f"Of the measured targets, {obs['reachable']:,} were reachable, {obs['tooClose']:,} inside minimum reach and "
           f"{obs['tooFar']:,} outside maximum reach. Measurements use the original 1024 × 1536 drawing. "
           "Each source pixel corresponds to two pixels in a full-size Blender export.",
           "",
           "| Measurement in source pixels | Samples | 99th percentile | Maximum |",
           "| --- | ---: | ---: | ---: |"]
    for title,key in rows:
        item=stats[key]
        lines.append(f"| {title} | {item['count']:,} | {item['p99']:.6f} | {item['max']:.6f} |")
    lines.extend(["","## State coverage","",
        f"- {cov['pairedHands']:,} distinct combined hand states, including each side's 13 poses, palm switch and depth switch.",
        f"- {cov['face']} expression, speech and eyelid combinations. Room on and off.",
        "- Every primary pose compared exact viewport, actual view-layer and render visibility against the independent layer list. "
        "The active hand and sleeve also had a deformed mesh vertex checked on each side.",
        f"- {rt['caseCount']} newly keyed poses and {rt['unchangedMarkerCount']} original timeline markers "
        "were checked after reopening a separate copy in a second process. Each frame was edited and restored from its keys.",
        f"- The test recorded {sum(data['failureCounts'].values())} failures. See report.json for counts by check.",
        "",
        "## Singularities and limits","",
        f"The side test had {obs['poleResolved']:,} unambiguous branches. "
        f"{obs['nearStraightOrFolded']:,} configurations had less than 0.25 px separation from the axis. "
        f"{obs['poleAmbiguous']:,} further poses had the pole within 0.001 px of the axis. "
        "In these cases either bend direction can be valid. The nearest admissible joint was still checked.",
        "",
        f"{obs['centreBelow0.001px']:,} goals lay within 0.001 px of the control's centre. "
        f"At {obs.get('exactCentre',0)} exactly coincident targets, direction is mathematically undefined. "
        "Only the endpoint radius, lengths and continuity constrain those configurations. "
        "Aiming at the centre or crossing the pole axis can flip a fully folded limb, so use a clear offset for animation.",
        "",
        "The reference uses the actual shoulder or hip control. Replacing that reference with the first link's origin "
        f"changed a hypothetical prediction by up to {stats['sensitivityToLinkOriginPx']['max']:.3f} px "
        "for nearly coincident goals. The small absolute origin discrepancy becomes significant after normalization. "
        "This measures sensitivity of the reference direction, separate from the rig's endpoint error.",
        "",
        "A separate controlled probe moved the pole from −0.02 px to +0.02 px across a partially bent limb. "
        f"The resulting elbow or knee moved up to {max(p['poleReversalTravelPx'] for p in data['boundaryProbes']):.2f} px "
        "as it switched branches. When the goal crossed the root of a fully folded limb by the same 0.04 px, "
        f"the projected endpoint moved up to {max(p['foldedReversalTravelPx'] for p in data['boundaryProbes']):.2f} px. "
        "These are the two sides of a geometric singularity, so the sampled poses do not imply smooth interpolation at a crossing.",
        "",
        "The test evaluates the dependency graph and visibility flags. It does not render or visually approve every random pose. "
        "The sleeve has an independent rotation and fixed layer placement. The wrist Front switch changes forearm and hand depth. "
        "Restoration uses keyed timeline state, with no simulated desktop undo.",
        "",
        f"Median dependency graph update time was {q['p50']:.3f} ms, with a 99th percentile of {q['p99']:.3f} ms. "
        "This local background timing excludes drawing, shading, user input, test generation and oracle checks.",
        "",
        "## Reproduction","",
        "Run the following command from the experiment directory using the shipped file and Blender 5.3.",
        "",
        "~~~powershell",
        f".\\Lab\\Blender\\Stress\\Run.ps1 -Count {data['poseCount']}",
        "~~~","","Source SHA-256 is recorded in report.json. The input inventory is recorded in immutable-inputs.json.",""])
    (OUT/"Summary.md").write_text("\n".join(lines),encoding="utf-8")


def main():
    parser=argparse.ArgumentParser()
    parser.add_argument("--count",type=int,default=6144)
    parser.add_argument("--mode",choices=("run","reload","pilot"),required=True)
    cfg=parser.parse_args(sys.argv[sys.argv.index("--")+1:])
    check_header(cfg.mode)
    OUT.mkdir(parents=True,exist_ok=True)
    if cfg.mode in ("run","pilot"):
        report,outputs=run_batch(cfg.count)
        report["boundaryProbes"]=boundary_probes()
        report["savedCopy"]=keyed_copy(outputs)
        report["failureCounts"]=dict(FAULTS)
        report["failures"]=DETAILS
        dump("primary.json",report)
        print("PRIMARY",dict(FAULTS),DETAILS[:4],flush=True)
    else:
        report=json.loads((OUT/"primary.json").read_text(encoding="utf-8"))
        require(report["poseCount"]==cfg.count and report["sha256"]==EXPECTED,"Stale primary data")
        report["roundTrip"]=reload_copy(report.pop("savedCopy"))
        report["failureCounts"]=dict(Counter(report["failureCounts"])+FAULTS)
        report["failures"]+=DETAILS
        report["result"]="passed" if not report["failureCounts"] else "failed"
        require(file_sha(SOURCE)==EXPECTED,"Source integrity")
        dump("report.json",report)
        write_summary(report)
        print("RELOAD",report["result"],dict(FAULTS),DETAILS[:5],flush=True)


if __name__=="__main__":
    main()
