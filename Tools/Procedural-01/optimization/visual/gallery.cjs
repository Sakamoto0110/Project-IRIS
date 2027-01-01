#!/usr/bin/env node
/* Rebuild offline comparison data. Refuse to mix incompatible reference renders. */
'use strict';
const fs=require('node:fs'), path=require('node:path'), assert=require('node:assert/strict'), crypto=require('node:crypto');
const read=(...segments)=>JSON.parse(fs.readFileSync(path.join(__dirname,...segments),'utf8'));
const sha=file=>crypto.createHash('sha256').update(fs.readFileSync(file)).digest('hex');
const table={};
for(const actor of ['violeta','iris']){
  const ref=read(actor,'reference','render.json');
  const loadRender=profile=>{
    const entry=read(actor,profile,'render.json');
    assert.equal(entry.recipe,ref.recipe);
    assert.equal(entry.device,ref.device);
    assert.equal(entry.browser,ref.browser);
    for(const [id,view] of Object.entries(entry.views)){
      assert.equal(view.poseHash,ref.views[id].poseHash);
      assert.deepEqual(view.center,ref.views[id].center);
      assert.equal(view.pngHash,sha(path.join(__dirname,actor,profile,id+'.png')));
    }
    return entry;
  };
  loadRender('reference');
  table[actor]={};
  for(const profile of ['candidate','close','distance']){
    const curr=loadRender(profile);
    const data=read(actor,profile,'metrics.json');
    assert.equal(data.ref,ref.sha256);
    assert.equal(data.candidate,curr.sha256);
    assert.equal(data.before,ref.triangles);
    assert.equal(data.after,curr.triangles);
    const groups={};
    for(const [name,list] of Object.entries({all:data.comparisons,
        body:data.comparisons.filter(v=>!ref.views[v.id].face),
        detail:data.comparisons.filter(v=>ref.views[v.id].face)})){
      const sum=fn=>list.reduce((acc,v)=>acc+fn(v),0), union=sum(v=>v.union);
      groups[name]={count:list.length,union,changed:sum(v=>v.changed),above8Ratio:sum(v=>v.above8)/union,
        meanAbsoluteError:sum(v=>v.meanAbsoluteError*v.union)/union,
        minSilhouetteIoU:Math.min(...list.map(v=>v.silhouetteIoU))};
    }
    table[actor][profile]={...data,groups};
  }
}
fs.writeFileSync(path.join(__dirname,'summary.json'),JSON.stringify(table,null,2)+'\n');
const html=fs.readFileSync(path.join(__dirname,'viewer.html.in'),'utf8');
fs.writeFileSync(path.join(__dirname,'index.html'),html.replace('/* REPORT */',JSON.stringify(table)));
console.log('Wrote index.html and summary.json');
