/* The two cameras render the same exported clip synchronously in WebGL 2.
   All overlay readings come from simulation input, not a hand-drawn curve. */
'use strict';
const {shot,tmp,pub}=require('./show.cjs');
const fs=require('node:fs'),path=require('node:path');
const framesDir=path.join(tmp,'reel');fs.mkdirSync(framesDir,{recursive:true});
const test=process.argv.includes('--review');
const keyframes=[0,55,146,164,197,221,330,368,402,465,532,548,621,634,715,757,810,898];
shot(async p=>{
 await p.evaluate(()=>{
   const W=1920,H=1080,view=960,ctx=brush;
   out.width=W;out.height=H;ctx.imageSmoothingEnabled=true;ctx.imageSmoothingQuality='high';
   const clamp=t=>Math.min(1,Math.max(0,t)),S=t=>clamp(t)**2*(3-2*clamp(t)),interp=(a,b,u)=>a+(b-a)*u;
   const chapters=[
     [0,'Movimento suave',[34,-14,349,686,3],[158,210,350,690,6]],
     [5,'Giros rápidos',[-19,-28,345,708,3],[102,123,280,523,4]],
     [10,'Vento lateral',[164,194,353,698,5],[-36,-56,346,694,1]],
     [15,'Vento contra as costas',[-104,-79,350,689,3],[130,106,376,445,8]],
     [20,'Rajadas e giros',[17,2,348,711,4],[-142,-187,354,701,5]],
     [26,'Repouso',[46,25,352,706,3],[201,165,348,671,4]]
   ];
   const peak=Math.max(...trace.map(([x,z])=>Math.hypot(x,z)));
   const label=(str,x,y,size,col,weight=500,align='left',font='Segoe UI')=>{
     ctx.font=weight+' '+size+'px "'+font+'",sans-serif';ctx.fillStyle=col;ctx.textAlign=align;ctx.fillText(str,x,y);
   };
   const backgrounds=[['#faf5eb','#f1ede3','#dadfd9'],['#f2f4ed','#e7efea','#ceded9']].map(cols=>{
     const g=ctx.createLinearGradient(0,0,0,view);g.addColorStop(0,cols[0]);g.addColorStop(.53,cols[1]);g.addColorStop(1,cols[2]);return g;
   });
   const light='#a6e8d4',quiet='#b6c8ca',off='#f4f8f6';
   const stamp=(x,y,t)=>{ctx.fillStyle='#12342f';ctx.beginPath();ctx.roundRect(x,y,38,38,9);ctx.fill();
     label(t,x+19,y+27,21,off,650,'center')};
   window.renderMovie=f=>{
     const t=f/30,k=chapters.findLastIndex(q=>q[0]<=t),[start,title,l,r]=chapters[k],end=chapters[k+1]?.[0]??30,
        u=S((t-start)/(end-start)),[wx,wz,yaw]=trace[f];
     for(const [i,[a,b,h,span,tilt]] of [l,r].entries()){
       const x=i*view;
       ctx.fillStyle=backgrounds[i];ctx.fillRect(x,0,view,view);
       draw(f,interp(a,b,u),tilt,h,span,view,view,x,0,1.72);
       if(i===1&&(k===3||k===1)){
        ctx.fillStyle='rgba(246,249,245,.93)';ctx.beginPath();ctx.roundRect(x+28,25,k===3?256:172,58,14);ctx.fill();
       }
       stamp(x+38,35,i?'B':'A');
       if(i===0)label('IRIS   /   A09',x+94,62,23,'#344d49',650);
       if(i===1)label(k===1?'Ombros':k===3?'Ombro e costas':k===2?'Três quartos':'1.536 fios extras',x+94,62,23,'#344d49',600);
     }
     ctx.fillStyle='#aebeb6';ctx.fillRect(959,0,2,view);
     ctx.fillStyle='#0e2024';ctx.fillRect(0,view,W,H-view);
     const y=view+68;
     label(('0'+(k+1)).slice(-2),40,y,29,light,600);
     label(title,112,y,35,off,600);
     const wind=Math.round(100*Math.hypot(wx,wz)/peak);
     label('Vento',775,y-1,25,quiet);
     for(let j=0;j<24;j++){
       ctx.fillStyle=j<Math.round(wind*24/100)?light:'#344b4f';ctx.fillRect(868+j*11,y-23,7,25);
     }
     label(wind+'%',1222,y-1,25,off,600,'right');
     label('Giro',1316,y-1,25,quiet);
     label((Math.round(yaw)>0?'+':'')+Math.round(yaw)+'°',1450,y-1,25,off,600,'right');
     const sec=Math.floor(t);
     label('00:'+String(sec).padStart(2,'0')+'  /  00:30',1872,y,28,off,500,'right','Consolas');
     ctx.fillStyle='#426366';ctx.fillRect(0,1072,1920,8);ctx.fillStyle=light;ctx.fillRect(0,1072,1920*(f+1)/900,8);
     for(const [start] of chapters.slice(1)){ctx.fillStyle='#0e2024';ctx.fillRect(start*64-2,1072,4,8)}
     if(display.gl.getError())throw Error('WebGL error');
     return out.toDataURL('image/png').split(',')[1];
   };
 });
 const t=Date.now();
 for(const f of test?keyframes:Array.from({length:900},(_,i)=>i)){
   const data=await p.evaluate(f=>window.renderMovie(f),f);
   const bytes=Buffer.from(data,'base64');
   if(!test)fs.writeFileSync(path.join(framesDir,String(f).padStart(4,'0')+'.png'),bytes);
   if(keyframes.includes(f))fs.writeFileSync(path.join(__dirname,'proofs','shot'+f+'.png'),bytes);
   if(!test&&f===0)fs.writeFileSync(path.join(pub,'Iris-long.png'),bytes);
   if(!(f%90))console.log('Frame',f,'elapsed',Math.round((Date.now()-t)/1000));
 }
 console.log('Captured',test?keyframes.length:900,'frames');
}).catch(e=>{console.error(e);process.exitCode=1});
