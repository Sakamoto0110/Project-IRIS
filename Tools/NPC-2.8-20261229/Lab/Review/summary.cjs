/* Read-only aggregation of local test evidence, except for the two report files.
   Use --finish only once the full wall-clock test and the runners have finished. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
process.chdir(path.join(__dirname,'../..'));
const done=process.argv.includes('--finish');
const j=f=>JSON.parse(fs.readFileSync(f+'.json','utf8').replace(/^\uFEFF/,''));
const a=f=>j('artifacts/'+f),b=f=>a('benchmarks/'+f);
const entries=(folder,re)=>fs.readdirSync(folder).filter(f=>re.test(f));
const sha=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const n=i=>Number(i).toLocaleString('en-US'),pct=x=>(x*100).toFixed(2)+'%';
const exp=j('experiment'),reference=j('evidence/real-esrgan/A09');
const now=new Date(),totalSeconds=Math.floor((now-Date.parse(exp.objectiveStartedUtc))/1000);
const duration=t=>[Math.floor(t/3600),Math.floor((t%3600)/60),Math.floor(t%60)].map(x=>String(x).padStart(2,'0')).join(':');
const m=entries('manifests',/\.json$/).map(f=>j('manifests/'+f.slice(0,-5)));
const api={requests:entries('requests',/\.json$/).length,saved:m.filter(k=>k.status==='saved').length,
 failures:m.filter(k=>k.status==='failed').length,cap:exp.maxApiRequests,estimatedUSD:+m.reduce((s,k)=>s+Number(k.estimateUsd||0),0).toFixed(5),
 masters:entries('upscaled',/\.png$/i).length};
const app=b('Editor/smoke'),act=b('Actor/summary'),touch=b('Contact/smoke'),layers=b('Contact/checks'),first=b('Contact/first');
const pins=b('anchors'),ik=b('kinematics'),earlier=b('anatomy-01/results'),hour=b('anatomy-02/results'),old=b('editor-03/result'),current=b('editor-final/result'),live=b('live-01/result'),play=live.counts;
const compare=a('reports/IndependentLocal/Polish').current,touchAudit=a('reports/ContactAudit/Comparison');
const clips=b('Actor/decoded'),coverage=b('Actor/clip-scan').stats,before=b('Actor/clip-scan-first').stats;
const blender=b('BlenderStress/report'),flat=a('Blender/validation'),depth=a('Depth/stress'),rt=a('Depth/roundtrip'),volume=a('Depth/silhouette'),collision=a('Depth/collision-blend');
const gall=b('Gallery/results'),identity=a('reports/Wardrobe/Results');
const recovery=a('Depth/recovery-audit'),movement=a('Depth/movie-review'),packed=a('Depth/inventory');
const groupStats=Object.values(recovery.groups),exampleFolder=entries('artifacts/Depth/exports',/snapshot$/)[0];
const total=(arr,key)=>arr.reduce((s,a)=>s+Number(a[key]||0),0);
const count=v=>v.checks.filter(t=>t.pass).length;
const checkInputs=()=>{
 const errors=[];
 for(const [f,h]of Object.entries(live.files))if(sha(f)!==h)errors.push('actor:'+f);
 for(const [f,h]of Object.entries(current.files)){
  const fp=f.startsWith('test/')?'Lab/Review/'+f.substring(5):'artifacts/Iris/'+f;
  if(sha(fp)!==h)errors.push('editor:'+f);
 }
 for(const f of packed.items)if(sha('artifacts/Depth/'+f.file)!==f.sha256)errors.push('Depth:'+f.file);
 if(sha('sources/A09.png')!==exp.sourceSha256.toLowerCase())errors.push('Source');
 if(sha('upscaled/A09.png')!==reference.output.toLowerCase())errors.push('Master');
 if(sha('artifacts/Blender/Iris.blend')!==blender.sha256)errors.push('Planar rig');
 return errors;
};
const issues=checkInputs();
const runs=[old,current].map(r=>({id:r.name,started:r.started,end:r.finished||r.checked,status:r.status,elapsedS:r.elapsedS,
 actions:r.report.counters.actions,checks:r.report.counters.checks,misses:r.report.misses.length,errors:r.errors.length,network:r.network.length,pass:r.pass}));
const flags={
 references:issues.length===0,
 budget:api.requests===25&&api.saved===25&&api.failures===0&&api.masters===26&&api.requests<=api.cap,
 duration:totalSeconds>=18000,
 faces:identity.same===18&&identity.atRest.changed===0,
 comparison:compare.pairs.count===12&&compare.pairs.max_delta<=1&&compare.exports.count===42,
 motion:clips.length===8&&total(clips,'matched')===960&&total(coverage,'clips')===0,
 contact:layers.success&&touch.checks.length===23&&count(touch)===23&&touchAudit.revised.over_90===0,
 nativeRig:blender.testedChains===24576&&Object.keys(blender.failureCounts).length===0,
 transfer:packed.embeddedGlbMatches&&packed.passingNativeAndViewerChecks&&recovery.passed&&!movement.decodeError,
 volume:depth.passed&&rt.jointErrorPx.max<.01&&rt.morphError.max===0,
 catalog:!gall.partial&&gall.bad.length===0&&gall.errors.length===0&&gall.network.length===0,
 app:app.pass&&act.pass&&count(app)===47&&count(act)===18,
 kinematics:ik.invalid===0&&pins.unexpected===0&&pins.nonfinite===0&&hour.state==='finished',
 editors:runs.every(r=>r.status==='finished'&&r.pass&&r.elapsedS>=60*(r.id==='editor-03'?220:180)),
 actor:live.status==='finished'&&live.seconds>=216*60&&live.transitionCount===64&&['invalid','offstage','bodyMiss','edgeFrames','anchorDrift','replayMismatches'].every(k=>play[k]===0)
};
const result={status:done?'complete':'running',started:exp.objectiveStartedUtc,through:now.toISOString(),totalSeconds,wallTime:duration(totalSeconds),
 api,runs,actor:{started:live.started,checked:live.checked,status:live.status,seconds:live.seconds,counts:play,transitions:live.transitionCount},
 referenceMismatch:issues,flags};
console.log({wallTime:result.wallTime,issues,waiting:Object.keys(flags).filter(k=>!flags[k])});
if(done&&!Object.values(flags).every(Boolean))throw Error('Incomplete evidence. No final report was written.');
const lines=[];
const add=(...l)=>lines.push(...l,'');
add('# Iris · NPC 2.8 experiment',
 '',
 '**Use the same transparent actor for repeatable motion.** The independent review recognized Iris in all 24 image-service drawings. Nine of twelve independently generated pairs kept the same visual performance. Reusing one cutout preserved the visible performance in all twelve local pairs.',
 '',
 'The front-facing rig is the best match for A09. For a profile, camera orbit or fingers moving in depth, use the volume rig. Its hidden surfaces are estimates from one illustration.');
add('[Gallery](../index.html) · [Pose editor](../Iris/index.html) · [Live reactions](../Actor/index.html) · [Two hands](../Contact/index.html) · [3D pose editor](../Depth/index.html) · [Front rig](../Blender/Iris.blend) · [Volume rig](../Depth/Iris-pose.blend)');
add('## Scope and cost',
 '',
 'This isolated experiment started at '+exp.objectiveStartedUtc+' and is recorded through '+now.toISOString()+'. Elapsed wall time is **'+duration(totalSeconds)+'** (hours, minutes, seconds). '+(done?'All three endurance runs finished.':'Endurance tests are still in progress. Counts below are provisional.')+' Concurrent tests overlap. Their durations are reported separately.',
 '',
 'The reference was [A09](../../sources/A09.png) from Samples/2.5.2_2026-12-03. Real-ESRGAN ran before rigging. The [upscale log](../../evidence/real-esrgan/A09.json) records '+reference.model+', 2×, TTA enabled, a '+reference.tile+' px tile and completion at '+reference.end+'. The master is 2048 × 3072. The original source and master hashes are listed in the experiment record and upscale log.',
 '',
 'The image runner issued **'+api.requests+' of '+api.cap+' authorized requests**. '+api.saved+' succeeded and '+api.failures+' failed. Twenty-four Sunburst edits make 12 background pairs and one edit provides the [empty arch](../../upscaled/Stage.png). Studio pricing applied to the saved response usage gives **US$'+api.estimatedUSD.toFixed(5)+' estimated**. The provider invoice was not checked. All '+api.masters+' enlarged images, including A09, remain in upscaled. The controls, moving hands, expressions, kitten, Blender exports, tests and playback run locally. No deployment, catalog changes or global Studio setting changes were made.');
add('## Background and continuity',
 '',
 '| Evidence | Sample | Finding |',
 '|---|---:|---|',
 '| [Independent visual review](Independent/VisualVerdicts.md) | 12 image-service pairs | All 24 show Iris. All 12 alpha outputs were usable, 9 pairs were visually close. |',
 '| [Originals and enlarged details](Independent/VariationCheck.png) | 3 exceptions | P09 changes the mouth, P10 changes a knee and foot, P12 changes pajama hems and width. They already differ in the unscaled outputs. |',
 '| [Alpha comparison](Independent/MatteComparison.md) | 12 enlargements | Median mask IoU 0.999341 at threshold 128. The largest edge displacement was one output pixel. |',
 '| [Local recomposition](IndependentLocal/Review.md) | 12 pairs | '+n(compare.pairs.delta_pixels)+' of '+n(12*2048*3072)+' pixels differ, all on translucent edges. Worst channel error '+compare.pairs.max_delta+'/255. Fully opaque and fully clear regions agree. |',
 '| [Central face check](Wardrobe/Faces.png) | '+identity.observed.length+' fixed actions × 3 outfits | The sampled face pixels are identical in all '+identity.same+' triplets. The neutral sample also matches the enlarged A09 source exactly. |',
 '| [Outfit sheet](Proofs/Wardrobe.png) | '+compare.exports.count+' pose PNGs | All fit the canvas with at least 57 pixels of margin. The count is 14 poses × 3 outfits. |',
 '',
 'The [face check](Wardrobe/Results.json) used an ellipse at the projected facial landmark. It compared '+n(identity.atRest.pixels)+' RGBA pixels at rest against the Real-ESRGAN master and '+n(identity.pixels)+' pixel coordinates across outfits for 14 editor poses and four two-hand actions. Each action uses the same facial controls across outfits. Outer hair, ears and the collar need separate inspection. The test covers the locally composited character, excluding the 3D reconstruction and separate image-service edits.',
 '',
 'The local reviewer recomposed each alpha image over the clean arch. This measures compositing fidelity. It does not estimate the repeatability of image generation. The [before/after panels](IndependentLocal/Polish.png) show the tightened wrist joins, the tail moved away from the waving elbow and cleaner hair edges. Pale specks at high zoom, shirt and cuff steps and occasional overlaps remain. At alpha greater than zero all 54 reviewed cutouts are connected. Thresholding at 128 can leave tiny isolated edge pixels.');
add('## Controls and exports',
 '',
 '* The [editor](../Iris/index.html) exposes wrists, ankles, two-link inverse kinematics, elbow and knee bend direction, pinned targets, body and head motion, breathing, ears and tail. R denotes Iris’ anatomical right on the left side of the screen. Eye controls use screen direction. Start from a gesture, adjust a joint and save a pose or a 16-key sequence.',
 '* [Hand assets](../hands/02-palma.png) cover 12 gestures, two sides and two surfaces in 48 PNGs with SVG companions. The local renderer also controls the five fingers, spread and turn independently. The original hand remains available as a source fragment.',
 '* [Facial controls](../face/expressions.png) include independent eyelids, gaze, brows, mouth and blush. [Speech](../face/speech.png) uses eight mouth shapes plus rest. The live text demo is silent and uses rough spelling-based timing. The [head turn](../HeadTurn/turns.png) is a limited relief projection within ±12° yaw and ±8° pitch. At the limits the far eye and hair can soften.',
 '* [Pose files](../exports/Poses/) contain RGBA PNGs and editable JSON. The sage sweatshirt and blue pajamas use clothing from P11 and P12 with the same head, hands and tail. The [eight APNGs](../exports/Loops/) are 512 × 768, five seconds each at 24 fps. Their sampled-key JSONs approximate the continuous motion.',
 '* [Layered companion](../exports/Contact/README.md) adds 12 stills and reopenable sessions. The angular motion and stylized grip are planar. Finger collisions and tissue pressure are approximations. The [contact report](ContactAudit/Review.md) records what happens at full curl and extreme positions.');
add('## Bimanual contact',
 '',
 'Dragging the tabby controls two wrist goals in a single local frame. Lifting the shoulders, widening the contact spacing and relaxing hand orientation near the lower corners reduced the measured wrist error from '+first.max.position.toFixed(2)+' source pixels in the first [stress test](../benchmarks/Contact/first.json) to below 0.001 source pixels. The feet stayed fixed.',
 '',
 'The [retest](../benchmarks/Contact/checks.json) evaluated '+n(layers.static)+' grid states, '+n(layers.dynamic)+' timed updates and '+n(layers.raster.renders)+' rendered frames. The renderer recorded '+layers.raster.detachedWrists+' wrist gaps on the sampled centerlines and '+layers.raster.clipped+' clipped frames. The four separately rasterized passes differ from the direct composite by at most '+layers.layerCheck.maxPremultiplied+' premultiplied levels.',
 '',
 'The [independent angle comparison](ContactAudit/Compare.png) measured projected forearm and hand centerlines, including the resting bone offset. The largest low-corner bend fell from '+touchAudit.initial.low_peak_range_deg[1].toFixed(2)+'° to '+touchAudit.revised.low_peak_range_deg[1].toFixed(2)+'°. No visible hand detachment remained in 63 revised examples. Some cuff joins remain rounded. At full grip the fingers bunch up, and the contact shadow is light.');
add('## Blender and 3D transfer',
 '',
 '* [Planar scene](../Blender/README.md) — '+flat.bones+' bones, '+flat.poseWidgets+' controls, '+blender.packedImages+' packed images and '+blender.nativeDrivers+' native drivers. Blender '+blender.blender+' evaluated '+n(blender.poseCount)+' poses and replayed them in reverse with Python auto-execution disabled. On '+n(blender.testedChains)+' chains the [maximum projected endpoint error](../benchmarks/BlenderStress/Summary.md) was '+blender.statistics.projectedEndpointPx.max.toFixed(6)+' source pixels. Pole crossings can reverse the bend abruptly. Extreme bends can reveal sleeve edges.',
 '* [WebGL pose editor](../Depth/index.html) — orbit the model, drag joints, adjust depth, pose the fingers, change expression and save a PNG, JSON or GLB without a network connection. The [3D guide](../Depth/README.md) covers export and Blender rendering.',
 '* [Recovery test](../Depth/recovery-audit.json) — the [conversion helper](../Depth/Recover-IrisPose.ps1) transfers a pose GLB exported by this viewer back onto editable Blender controls. In '+total(groupStats,'samples')+' recovered poses, worst joint and orientation errors were '+Math.max(...groupStats.map(v=>v.maxJointErrorPx.max)).toFixed(5)+' px and '+Math.max(...groupStats.map(v=>v.maxRotationErrorDegrees.max)).toFixed(5)+'°. Open a [recovered Blender pose](../Depth/exports/'+exampleFolder+'/Iris-editable.blend) to inspect the result. The [two-angle video](../Depth/Iris-motion.mp4) runs for '+movement.duration.toFixed(2)+' seconds at '+movement.width+' × '+movement.height+'.',
 '* [Volume scene](../Depth/README.md) — '+depth.deformBones+' deform bones. [Native IK](../Depth/stress.json) placed '+n(depth.reachable)+' reachable targets with a maximum reported error of '+depth.reachErrorPx.max.toFixed(5)+' px. Another '+n(depth.outside)+' goals were beyond reach and clamped. The [front silhouette](../Depth/Comparison.png) overlaps the assembled reference mask by '+pct(volume.all.iou)+' IoU. A silhouette comparison cannot validate depth, unseen anatomy or a rear view.',
 '* [Binary glTF](../Depth/Iris-depth.glb) — a [round trip](../Depth/roundtrip.json) over '+rt.frames+' frames compared '+n(rt.jointOriginsCompared)+' joint origins and '+n(rt.shapeSamplesCompared)+' face weights. Maximum joint error was '+rt.jointErrorPx.max.toFixed(5)+' px. Maximum weight error was '+rt.morphError.max+'. Collision checks sampled '+collision.pairs+' selected region pairs across '+collision.sampled+' frames. These tests cover the supplied motion, so arbitrary new poses still need inspection.',
 '',
 'The native scenes were verified by scripted Blender evaluation, reopening and rendered examples. A manual desktop session in the user’s installation was outside this test.');
add('## Reliability',
 '',
 '| Evidence | Test | Result |',
 '|---|---|---|',
 '| [Kinematics](../benchmarks/kinematics.json) | '+n(ik.poses)+' articulated states | '+n(ik.totalEffectors)+' reachable solves, max error '+ik.maxima.reachableError.toExponential(3)+' px. In '+n(ik.targetsProjected)+' additional goals, '+n(ik.unreachable)+' were projected to reach. '+n(ik.nonfiniteInputs)+' malformed values tested. |',
 '| [Anchors](../benchmarks/anchors.json) | '+n(pins.checks)+' constraints | '+n(pins.positionProjected)+' goals limited by reach and '+n(pins.rotationLimited)+' orientation limits. '+pins.unexpected+' unexpected results. |',
 '| [One-hour render](../benchmarks/anatomy-02/results.json) | '+n(hour.count.frames)+' frames | '+hour.count.replayMismatch+' replay mismatches, '+hour.count.invalid+' invalid states, peak sampled RSS '+hour.peakSampledRssMiB+' MiB. |',
 '| [Editor](../benchmarks/Editor/smoke.json), [actor](../benchmarks/Actor/summary.json), [contact](../benchmarks/Contact/smoke.json) | Headless Chrome, file URLs at 125% display scale | '+count(app)+'/'+app.checks.length+', '+count(act)+'/'+act.checks.length+' and '+count(touch)+'/'+touch.checks.length+' checks passed. Export and reopen testing included pixel equality. |',
 '| [Clip coverage](../benchmarks/Actor/clip-scan.json) | '+n(total(coverage,'samples'))+' rendered samples, three outfits | '+total(before,'clips')+' clipped on the initial trajectories. '+total(coverage,'clips')+' after the arm motion fix. |',
 '| [APNG decode](../benchmarks/Actor/decoded.json) | '+n(total(clips,'count'))+' frames | '+n(total(clips,'matched'))+' frames matched the source checks, '+total(clips,'clipped')+' clipped. |',
 '',
 'An initial local canvas run was stopped at '+n(earlier.count.frames)+' frames after sampled process memory reached '+earlier.peakSampledRssMiB+' MiB. Recycling the render surfaces every 96 frames stabilized the one-hour retest. Two early browser runs also exposed preview differences when revisiting the same pose. Using readback-oriented contexts for the face and preview removed the observed mismatch. The longer runs below keep the first stabilized build separate from the subsequent visual polish.');
add('### Continuous runs',
 '',
 '| Build | Wall time | Activity | Observed issues | Status |',
 '|---|---:|---|---|---|',
 ...runs.map(r=>'| ['+(r.id==='editor-final'?'Final editor':'Earlier editor')+'](../benchmarks/'+r.id+'/result.json) | '+duration(r.elapsedS)+' | '+n(r.actions)+' actions, '+n(r.checks)+' checks | '+r.misses+' misses, '+r.errors+' browser errors, '+r.network+' network requests | '+r.status+' |'),
 '| [Final actor](../benchmarks/live-01/result.json) | '+duration(live.seconds)+' | '+n(play.ticks)+' controller ticks, '+n(play.samples)+' rendered samples, '+live.transitionCount+'/64 transitions | '+play.invalid+' invalid, '+play.edgeFrames+' clipped, '+play.anchorDrift+' anchor drift, '+play.replayMismatches+' replay mismatches | '+live.status+' |',
 '',
 'The [gallery audit](../benchmarks/Gallery/results.json) exercised '+gall.previews+' previews, '+gall.checks+' checks and '+gall.links+' distinct local links or assets in offline Chrome. Network requests observed during that run were '+gall.network.length+'.',
 '',
 'The actor renders a 384 × 576 sample at a nominal 12 Hz with periodic full-size checks. It exercised '+n(play.outfitSwaps)+' outfit changes, '+n(play.interrupts)+' interruptions and '+n(play.replay)+' repeat checks. Median processing time was '+live.timingMs.p50+' ms and p95 was '+live.timingMs.p95+' ms. '+n(play.longFrames)+' samples exceeded the nominal 83.3 ms sampling interval. Peak sampled RSS was '+live.peakSampledRssMiB+' MiB. This measures one local renderer under concurrent load. It is not a full-resolution frame-rate guarantee.');
add('## Reproduction and records',
 '',
 'Keep the tree intact and run tests from the experiment root. The local runners use the installed Node environment, canvas, Sharp, Playwright and Chrome. The Blender scripts are under Lab/Blender and Lab/Depth. Browser sessions use local file URLs and offline mode. New endurance runs require unused output IDs. The image request runner is unnecessary for replay.',
 '',
 '~~~powershell',
 'node Lab/Review/editor-cycle.cjs editor-replay 15 5',
 'node --expose-gc Lab/Review/live-cycle.cjs actor-replay 15',
 '~~~',
 '',
 'See [the session record](Session.json), [gallery checks](../benchmarks/Gallery/results.json), [experiment settings](../../experiment.json), [source hash](../../evidence/real-esrgan/A09.json) and the original [request manifests](../../manifests/).');
fs.writeFileSync('artifacts/reports/Session.json',JSON.stringify(result,null,2)+'\n');
fs.writeFileSync('artifacts/reports/Findings.md',lines.join('\n'));
