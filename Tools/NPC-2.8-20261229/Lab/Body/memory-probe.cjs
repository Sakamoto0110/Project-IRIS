const {fs,cv,load,Rig,canvas}=require('./runtime.cjs');
const mode=process.argv[2]||'retain',frames=Number(process.argv[3]||1200),report=[];
const save=()=>fs.writeFileSync('artifacts/benchmarks/memory-'+mode+'.json',JSON.stringify(report,null,2));
(async()=>{
 const s=await load();let ctx=canvas(.5).g;
 for(let i=0;i<frames;i++){
  if(i%100===0&&i>0){
   if(mode==='recycle')ctx=canvas(.5).g;
   else if(mode==='reset'){ctx.canvas.width=512;ctx.scale(.5,.5)}
   if(global.gc&&mode!=='retain')global.gc();
  }
  const q=Rig.animate(Rig.example(Rig.examples[i%Rig.examples.length].id),i*.04);
  ctx.clearRect(0,0,1024,1536);
  if(mode==='sprite')ctx.drawImage(s.base.hairFace.image,0,0,512,768);
  else Rig.draw(ctx,q,s);
  ctx.getImageData(300,210,1,1);
  if((i+1)%100===0){const m=process.memoryUsage();report.push({i:i+1,rss:Math.round(m.rss/1048576),js:Math.round(m.heapUsed/1048576),external:Math.round(m.external/1048576)});save();await new Promise(resolve=>setImmediate(resolve))}
 }
 console.log(mode,report.map(m=>m.rss));
})();
