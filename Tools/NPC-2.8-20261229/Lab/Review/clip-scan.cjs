'use strict';
const {fs,Rig:R,load,canvas,K}=require('../Body/runtime.cjs');
require('../../artifacts/Actor/behavior.js');
const P=globalThis.IrisPerformance,{box}=require('./export-poses.cjs');
(async()=>{
 const scale=.3125,{c,g}=canvas(scale),set=await load();
 let all=[],episodes=0;
 for(const [id] of P.labels){
  const log={id,left:9999,right:9999,top:9999,bottom:9999,clips:0,samples:0};
  for(const look of ['base','sage','pajamas']){
   for(let j=0;j<120;j++){
    const model=P.clip(id,j/24,5,look);
    g.clearRect(0,0,1024,1536);R.draw(g,model,set);
    const b=box(g.getImageData(0,0,c.width,c.height).data,c.width,c.height);
    log.samples++;log.top=Math.min(log.top,b.box[1]);log.left=Math.min(log.left,b.box[0]);log.right=Math.min(log.right,c.width-1-b.box[2]);log.bottom=Math.min(log.bottom,c.height-1-b.box[3]);
    log.clips+=Number(b.edge>0);
    if(++episodes%90===0){c.width=c.width;g.setTransform(scale,0,0,scale,0,0)}
   }
  }
  console.log(log);all.push(log)
 }
 fs.writeFileSync('artifacts/benchmarks/Actor/clip-scan.json',JSON.stringify({resolution:[c.width,c.height],stats:all},null,2));
})().catch(e=>{console.error(e);process.exitCode=1});
