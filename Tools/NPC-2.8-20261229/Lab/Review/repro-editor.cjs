const {start,fs,sharp}=require('./browser.cjs'),{install}=require('./scenarios.cjs');
const dir='artifacts/benchmarks/repro-'+process.argv[2];fs.mkdirSync(dir,{recursive:true});
(async()=>{
 const {page,browser}=await start(1290,795,1.25);
 try{
  await page.evaluate(install);let first;
  for(let i=0;i<=+process.argv[3];i++){
   const item=await page.evaluate(()=>cycleRigTest.act());
   if(i%64!==0)continue;
   const d=await page.evaluate(()=>{const c=document.querySelector('#scene'),g=c.getContext('2d');return{pose:IrisLab.live(),errors:cycleRigTest.report().misses.slice(-1),png:c.toDataURL(),size:[c.width,c.height],context:[g.globalAlpha,g.imageSmoothingQuality,g.getTransform().toString(),g.filter,g.globalCompositeOperation,g.getContextAttributes()]}});
   const image=Buffer.from(d.png.split(',')[1],'base64');delete d.png;
   fs.writeFileSync(dir+'/ref'+i+'.png',image);fs.writeFileSync(dir+'/ref'+i+'.json',JSON.stringify(d,null,2));
   const data=await sharp(image).raw().ensureAlpha().toBuffer();if(!first){first=data;continue}
   const box=[1024,1536,0,0];let n=0,max=0;
   for(let j=0;j<data.length;j++){
    if(first[j]===data[j])continue;
    n++;max=Math.max(max,Math.abs(first[j]-data[j]));
    const x=(j>>2)%1024,y=j>>12;
    box[0]=Math.min(box[0],x);box[1]=Math.min(box[1],y);box[2]=Math.max(box[2],x);box[3]=Math.max(box[3],y);
   }
   console.log(i,box,n,max,d.errors);
  }
 }finally{await browser.close()}
})().catch(e=>{console.error(e);process.exitCode=1});
