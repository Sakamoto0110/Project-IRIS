const {start}=require('./browser.cjs'),{install}=require('./scenarios.cjs');
(async()=>{
 const {page,browser}=await start(1290,795,1.25);
 try{
  await page.evaluate(install);
  await page.evaluate(()=>{
   const s=document.querySelector('#scene'),g=s.getContext('2d');
   const off=document.createElement('canvas');off.width=1024;off.height=1536;
   let refs={};
   const d=CanvasRenderingContext2D.prototype.drawImage;
   CanvasRenderingContext2D.prototype.drawImage=function(...args){
     if(this.canvas.id==='scene'&&args.length===5)refs[args.slice(1).join('.')]=args[0];
     return d.apply(this,args);
   }
   window.test=()=>{
    const h=off.getContext('2d',{willReadFrequently:true});h.clearRect(0,0,1024,1536);h.imageSmoothingQuality='high';
    const results=[];
    for(const key of ['395.63.81.100','537.61.75.99','382.79.249.228']){
     if(!refs[key])continue;
     const [x,y,w,hh]=key.split('.').map(Number);
     h.drawImage(refs[key],x,y,w,hh);
     const data=h.getImageData(x,y,w,hh).data;
     let v=2166136261;for(let j=0;j<data.length;j+=3)v=Math.imul(v^data[j],16777619)>>>0;
     results.push(v);
    }
    return results.join('|');
   };
  });
  let last='';for(let n=0;n<130;n++){
   const result=await page.evaluate(async()=>{await cycleRigTest.act();return test()});
   if(last!==result)console.log(n,result); last=result;
  }
 }finally{await browser.close()}
})()
