#!/usr/bin/env node
/** Offline regression for the generated biped. Usage: node tests/poses.cjs artifacts/iris [more folders ...] */
'use strict';
const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {parseGlb, IrisModel, NO_EDIT, LIMBS, trs} = require('../generator/viewer/viewer-core.js');

const distance = (a,b) => Math.hypot(...a.map((x,i) => x-b[i]));
const maxError = (a,b) => Math.max(...a.map((v,i) => Math.abs(v-b[i])));

function checkGeometry({doc, accessor}) {
  assert.equal(doc.skins.length,1);
  const joints = doc.skins[0].joints;
  assert.equal(joints.length,62);
  assert.equal(new Set(joints).size,joints.length);
  assert.equal(doc.animations.length,1);
  const nodes = doc.nodes.filter(n => n.skin===0);
  assert.equal(nodes.length,doc.meshes.length);
  let vertices=0, triangles=0, maxWeightError=0;
  for (const node of nodes) {
    const mesh=doc.meshes[node.mesh];
    for (const {attributes,indices,targets=[],mode=4} of mesh.primitives) {
      assert.equal(mode,4,'Expected indexed triangles');
      const xyz=accessor(attributes.POSITION);
      const weights=accessor(attributes.WEIGHTS_0);
      const ids=accessor(attributes.JOINTS_0);
      const count=xyz.length/3;
      assert.ok(count>0 && xyz.every(Number.isFinite),node.name);
      const normals=accessor(attributes.NORMAL);
      assert.equal(normals.length,xyz.length);
      assert.ok(normals.every(Number.isFinite),node.name);
      assert.equal(weights.length,4*count);
      assert.equal(ids.length,weights.length);
      assert.ok(ids.every(v=>v<joints.length),node.name);
      assert.ok(weights.every(v=>v>=0 && v<=1),node.name);
      for(let i=0;i<weights.length;i+=4) {
        const sum=weights[i]+weights[i+1]+weights[i+2]+weights[i+3];
        maxWeightError=Math.max(maxWeightError,Math.abs(1-sum));
      }
      const index=accessor(indices);
      assert.ok(index.length>0 && index.length%3===0 && index.every(v=>v<count),node.name);
      vertices+=count;
      triangles+=index.length/3;
      for(const target of targets) {
        const delta=accessor(target.POSITION);
        assert.equal(delta.length,xyz.length);
        assert.ok(delta.every(Number.isFinite),node.name);
      }
    }
  }
  assert.ok(maxWeightError<1e-5,'Unnormalized joint weights');
  return {meshes:nodes.length,vertices,triangles,maxWeightError};
}

function faceValues(model) {
  const result={};
  for(const n of model.nodes) {
    if (!n.weights) continue;
    const names=model.doc.meshes[n.mesh].extras.targetNames;
    names.forEach((name,i)=>result[name]=n.weights[i]);
  }
  return result;
}

function checkPose(model) {
  assert.ok(model.palette.every(Number.isFinite),'Nonfinite skin palette at '+model.frame);
  for (const i of model.joints) {
    const {world,name}=model.nodes[i];
    assert.ok(world.every(Number.isFinite),name);
    assert.ok(Math.abs(world[15]-1)<1e-6,name);
  }
  const face=faceValues(model);
  assert.equal(Object.keys(face).length,21);
  assert.ok(Object.values(face).every(v=>v>=0&&v<=1),'Invalid face weights');
  return face;
}

// Rebuild snapshot world matrices independently from the static hierarchy.
function checkSnapshot(model) {
  const {doc,bin}=parseGlb(model.snapshot());
  assert.ok(!doc.animations);
  assert.deepEqual(doc.skins,model.doc.skins);
  assert.equal(doc.asset.extras.frame,model.frame);
  assert.ok(Buffer.from(bin).equals(Buffer.from(model.glb.bin)),'Geometry changed in the snapshot');
  let maxMatrixError=0, checked=0;
  function visit(i,parent) {
    const n=doc.nodes[i];
    const local=n.matrix||trs(n.translation,n.rotation,n.scale);
    const world=Array.from({length:16},(_,k)=>{
      const r=k%4,c=k-r;
      return parent[r]*local[c]+parent[r+4]*local[c+1]+parent[r+8]*local[c+2]+parent[r+12]*local[c+3];
    });
    if(model.joints.includes(i)){
      maxMatrixError=Math.max(maxMatrixError,maxError(world,model.nodes[i].world));
      checked++;
    }
    if(model.nodes[i].weights)assert.deepEqual(n.weights,model.nodes[i].weights);
    for(const child of n.children||[])visit(child,world);
  }
  for(const root of doc.scenes[doc.scene??0].nodes)visit(root,trs());
  assert.equal(checked,model.joints.length);
  assert.ok(maxMatrixError<1e-6,'Snapshot does not preserve the edited world pose');
  return maxMatrixError;
}

function checkActor(folder) {
  const read=file=>fs.readFileSync(path.join(folder,file));
  const {grips,controls}=JSON.parse(read('controls.json'));
  assert.equal(controls.frames.length,292);
  const file=parseGlb(read('actor.glb'));
  const geometry=checkGeometry(file);
  const model=new IrisModel(file,grips,controls);
  const rest=NO_EDIT();
  model.pose(1,rest);
  const initialHand=model.point('hand.R');
  const initialPelvis=model.point('pelvis');
  const neutral=Float32Array.from(model.palette);
  const neutralFace=faceValues(model);
  // A rigid head turn must not silently change any expression or jaw weight.
  for(const yaw of [-65,-25,0,25,65]){
    const state=NO_EDIT();
    state.body={yaw,nod:7};
    model.pose(1,state);
    assert.deepEqual(faceValues(model),neutralFace,'Head rotation changed facial weights');
  }
  model.pose(1,rest);
  let wristTravel=0,pelvisTravel=0,maxBlink=0,maxSmile=0;
  for(let frame=1;frame<=292;frame++){
    model.pose(frame,rest);
    const face=checkPose(model);
    wristTravel=Math.max(wristTravel,distance(initialHand,model.point('hand.R')));
    pelvisTravel=Math.max(pelvisTravel,distance(initialPelvis,model.point('pelvis')));
    maxBlink=Math.max(maxBlink,face['Blink.R']);
    maxSmile=Math.max(maxSmile,face.Smile);
  }
  assert.ok(wristTravel>0.2 && pelvisTravel>0.08,'Missing arm or pelvis motion');
  assert.ok(maxBlink>0.8 && maxSmile>0.4,'Missing face motion');
  model.pose(1,rest);
  const matrix=name=>[...model.nodes[model.byName[name]].world];
  const finger=matrix('index.2.R'),head=matrix('head');
  const edits=NO_EDIT();
  edits.hands.R='Fist';
  edits.hands.L='Open';
  edits.face={'Blink.R':1,Smile:.72,Open:.38,GazeX:.4};
  edits.body={yaw:18,nod:6,swing:12,ears:7};
  model.pose(1,edits);
  const face=checkPose(model);
  assert.equal(face['Blink.R'],1);
  assert.equal(face['Blink.L'],0);
  assert.equal(face.Smile,.72);
  assert.equal(face.Jaw,.38);
  assert.equal(face['LookLeft.L'],.4);
  assert.equal(face['LookLeft.R'],0);
  assert.ok(maxError(head,matrix('head'))>.1,'Head rotation did not apply');
  const fist=matrix('index.2.R');
  assert.ok(maxError(finger,fist)>.1,'Hand preset did not apply');
  edits.digits.R.index=-.8;
  model.pose(1,edits);
  assert.ok(maxError(fist,matrix('index.2.R'))>.1,'Digit trim did not apply');

  const lengths=([upper,lower],tip)=>[distance(model.point(upper),model.point(lower)),distance(model.point(lower),model.point(tip))];
  const original={};
  for(const [tip,chain] of Object.entries(LIMBS)){
    original[tip]=lengths(chain,tip);
    const root=model.point(chain[0]);
    edits.goals[tip]=model.point(tip).map((v,i)=>root[i]+.78*(v-root[i])+(i===2 ? .05 : 0));
    edits.angles[tip]={pole:13};
  }
  model.pose(1,edits);
  checkPose(model);
  let maxIkError=0;
  for(const [tip,chain] of Object.entries(LIMBS)){
    maxIkError=Math.max(maxIkError,distance(model.point(tip),edits.goals[tip]));
    assert.ok(maxError(original[tip],lengths(chain,tip))<1e-6,'Stretched '+tip);
  }
  assert.ok(maxIkError<1e-6,'Reachable target missed');
  const maxMatrixError=checkSnapshot(model);
  edits.goals['hand.R']=[-5,3,2];
  model.pose(1,edits);
  checkPose(model);
  assert.ok(model.residuals['hand.R']>1,'Unreachable target was not reported');
  assert.ok(maxError(original['hand.R'],lengths(LIMBS['hand.R'],'hand.R'))<1e-6);
  model.pose(1,rest);
  assert.ok(maxError(model.palette,neutral)<1e-6,'Reset left stale joint edits');
  assert.equal(faceValues(model).Smile,0,'Reset left a stale facial expression');
  return {actor:path.basename(path.resolve(folder)),...geometry,joints:model.joints.length,frames:292,faceWeights:21,
    wristTravel,pelvisTravel,maxBlink,maxSmile,maxIkError,maxMatrixError};
}

const folders=process.argv.slice(2);
if(!folders.length)throw Error('Usage: node tests/poses.cjs <actor-folder> [actor-folder ...]');
const results=folders.map(folder=>{
  try{return checkActor(folder)}
  catch(error){throw new Error('Failed actor check in '+folder,{cause:error})}
});
console.log(JSON.stringify({ok:true,results},null,2));
