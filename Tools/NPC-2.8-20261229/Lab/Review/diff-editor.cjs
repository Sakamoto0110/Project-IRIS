const {start,fs,sharp}=require('./browser.cjs'),{install}=require('./scenarios.cjs');
const dir='artifacts/benchmarks/repro-methods';fs.mkdirSync(dir,{recursive:true});
(async()=>{
 const {page,browser}=await start(1290,795,1.25);
 try{
  await page.evaluate(install);
  await page.evaluate(()=>{
   window.pointsTrace=[];
   const p=CanvasRenderingContext2D.prototype;
   for(const k of ['beginPath','drawImage','fill','stroke','clip','save','restore','setTransform','translate','rotate','clearRect','scale','moveTo','lineTo','bezierCurveTo','fillRect']){
    const f=p[k];
    p[k]=function(...v){
     if(this.canvas.id==='scene'){
      if(k==='clearRect')window.pointsTrace=[];
      window.pointsTrace.push([k,...v.map(t=>typeof t==='object'?[t.width,t.height,t.src?.slice(-65)]:t)]);
     }
     return f.apply(this,v);
    }
   }
  });
  let first;
  for(let i=0;i<=64;i++){
   if(i%64===0)await page.evaluate(()=>{window.pointsTrace=[]});
   await page.evaluate(()=>cycleRigTest.act());if(i%64!==0)continue;
   const res=await page.evaluate(async()=>{
    const a=[...pointsTrace],s=document.querySelector('#scene'),g=s.getContext('2d');
    const report=()=>{
     let d=g.getImageData(355,40,312,311).data,n=2166136261;for(let j=0;j<d.length;j+=3)n=Math.imul(n^d[j],16777619)>>>0;
     return String(n);
    }
    const values=[report()];
    for(let j=0;j<4;j++){
      document.querySelector('#reset').click();
      await new Promise(r=>requestAnimationFrame(()=>requestAnimationFrame(()=>r())));
      values.push(report());
    }
    return {a,values};
   });
   fs.writeFileSync(dir+'/commands-'+i+'.json',JSON.stringify(res,null,2));console.log(res.values,res.a.length);
   if(i===0)first=res.a;else console.log(res.a.filter((c,j)=>JSON.stringify(c)!==JSON.stringify(first[j])).slice(0,5));
  }
 }finally{await browser.close()}
})()
