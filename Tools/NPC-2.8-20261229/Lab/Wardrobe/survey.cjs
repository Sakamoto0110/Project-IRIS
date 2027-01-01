// Inspect each horizontal band for the opacity spans and ink seams.
'use strict';
const {source,garments}=require('./lib.cjs');
function segments(input,y,threshold=.5){
  const segments=[];
  let start=null;
  for(let x=280;x<800;x+=.5){
    const on=input.alpha(x,y)>threshold*255;
    if(on&&start===null)start=x;
    if(!on&&start!==null){segments.push([start,x]);start=null;}
  }
  return segments;
}
async function run(){
 for(const [key,id] of Object.entries(garments)){
  const input=await source(id);
  console.log(key);
  for(const y of [313,320,325,330,340,344,350,360,370,380,400,420,438,452,468,480,495,510,540,553,564,570,580,600,620,640,656,670,680,690,700,709,720,730,739,750,759,765,770,785,800,850,900,960,990,1014,1045,1080,1230,1300,1320,1336,1350,1380,1400,1460]){
    const ink=[];
    for(let x=318;x<675;x+=.5)if(input.luma(x,y)<=37&&input.luma(x,y)<input.luma(x-.5,y)&&input.luma(x,y)<=input.luma(x+.5,y))ink.push(x);
    console.log(y,segments(input,y).filter(([l])=>l<677).map(pair=>pair.join('-')).join(' '),' | ',ink.join(' '));
  }
 }
}
run();
