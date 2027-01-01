'use strict';
const {start,fs,sharp}=require('./browser.cjs');
const {createHash}=require('node:crypto');
const name=process.argv[2]||'initial';
const folder='artifacts/benchmarks/stability-'+name;
fs.mkdirSync(folder,{recursive:true});
(async()=>{
 const {browser,page:p,ready}=await start(1300,820,1.25);
 try{
   const info=[],variants=new Set(),img=[];
   for(let i=0;i<10;i++){
     const data=await p.evaluate(async index=>{
       const $=s=>document.querySelector(s),c=$('#scene'),g=c.getContext('2d');
       const f=()=>new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())));
       if(index>0){
         $('#look').value='pajamas';$('#look').dispatchEvent(new Event('change'));$('[data-pose=peace]').click();await f();
         for(let n=0;n<18;n++)g.getImageData(509,200,1,1);
       }
       $('#reset').click();$('[data-bg=clear]').click();await f();
       const d=g.getImageData(355,40,312,311).data;let hash=2166136261;
       for(let k=0;k<d.length;k+=3)hash=Math.imul(hash^d[k],16777619)>>>0;
       return {hash,image:c.toDataURL(),pose:IrisLab.live()};
     },i);
     const raw=Buffer.from(data.image.split(',')[1],'base64');
     const d=await sharp(raw).ensureAlpha().raw().toBuffer();
     let max=0,count=0,sum=0,large=0;
     if(img.length)for(let j=0;j<d.length;j++){
       const err=Math.abs(d[j]-img[0][j]);if(err){count++;sum+=err;max=Math.max(max,err);if(err>8)large++}
     }
     if(!img.length)img.push(d);
     const hash=createHash('sha256').update(d).digest('hex');
     if(!variants.has(hash)){fs.writeFileSync(folder+'/repeat-'+i+'.png',raw);variants.add(hash)}
     info.push({index:i,hash,fast:data.hash,max,mean:sum/d.length,modifiedChannels:count,deltaOverEight:large,identicalPose:JSON.stringify(data.pose)===JSON.stringify((await p.evaluate(()=>IrisRig.example('neutral'))))});
   }
   fs.writeFileSync(folder+'/results.json',JSON.stringify(info,null,2));console.log(variants.size,info.map(o=>o.fast),info[1]);
 }finally{await browser.close()}
})()
