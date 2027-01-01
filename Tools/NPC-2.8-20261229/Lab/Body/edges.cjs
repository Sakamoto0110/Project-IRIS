/* Refine only the silhouette of the hand-traced A09 atlas.
   The path excludes the eyes, mouth and inner hair. A flood travels only
   through warm, light plate pixels connected to the outside of each mask. */
'use strict';
module.exports=function refine(ctx,id,[x,y,w,h]){
 if(!['hairFace','top','sleeveR','sleeveL','earR','earL'].includes(id))return;
 const W=w*2,H=h*2,d=ctx.getImageData(0,0,W,H),a=d.data,seen=new Uint8Array(W*H),queue=[];
 const ear=id.startsWith('ear'),head=id==='hairFace';
 function boundary(i){
   const k=i*4,X=x+(i%W)/2,Y=y+Math.floor(i/W)/2;
   if(head&&X>454&&X<562&&Y>153)return false;
   if(id==='top'&&(Y<309||Y>395))return false;
   if(id.startsWith('sleeve')&&Y>456)return false;
   const r=a[k],g=a[k+1],b=a[k+2];
   if(ear&&(g-b<3||r-g<17))return false;
   return r>g+7&&r-g<52&&g>b&&g-b<=28&&g>88&&r<232;
 }
 for(let i=0;i<seen.length;i++)if(a[i*4+3]===0){seen[i]=1;queue.push(i)}
 for(let j=0;j<queue.length;j++){
   const i=queue[j],u=i%W;
   for(const neighbor of [u===0?-1:i-1,u===W-1?-1:i+1,i-W,i+W]){
    if(neighbor<0||neighbor>=seen.length||seen[neighbor]||!boundary(neighbor))continue;
    seen[neighbor]=1;queue.push(neighbor);a[neighbor*4+3]=0;
   }
 }
 // Debris smaller than three pixels disconnected by trimming the outer plate.
 const components=[];
 for(let i=0;i<seen.length;i++){
   if(seen[i]||a[i*4+3]===0)continue;
   const run=[i];seen[i]=1;
   for(let z=0;z<run.length;z++)for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){
     const n=run[z]+dy*W+dx;if(n>=0&&n<seen.length&&!seen[n]&&a[n*4+3]){seen[n]=1;run.push(n)}
   }
   if(run.length<=3)for(const j of run)a[j*4+3]=0;
 }
 require('./islands.cjs').clean(a,W,H);
 ctx.putImageData(d,0,0);
};
