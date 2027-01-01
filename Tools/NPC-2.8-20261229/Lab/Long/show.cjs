const fs=require('node:fs'),path=require('node:path');
const root=path.resolve(__dirname,'../..'),pub=path.join(root,'artifacts/Depth-Long'),tmp=path.join(__dirname,'tmp');
const mod=k=>require(require.resolve(k,{paths:[__dirname,path.dirname(path.dirname(process.execPath))]}));
process.env.TEMP=process.env.TMP=tmp;
const shot=async(callback)=>{
 const browser=await mod('playwright').chromium.launch({headless:true,executablePath:process.env.IRIS_CHROME||path.join(process.env.ProgramFiles||'C:/Program Files','Google/Chrome/Application/chrome.exe'),args:['--disable-background-networking','--enable-webgl','--use-angle=d3d11','--disable-gpu-shader-disk-cache','--disable-component-update']});
 try{
  const p=await browser.newPage({offline:true});
  await p.setContent('<canvas id="screen"></canvas><canvas id="board"></canvas>');
  for(const file of ['../Depth/viewer-core.js','../Hair/render.js','clip.js'])await p.addScriptTag({content:fs.readFileSync(path.join(__dirname,file),'utf8').replaceAll('128','256')});
  await p.evaluate(({file,trace})=>{
   const model=new LongClip(parseGlb(Uint8Array.from(atob(file),s=>s.charCodeAt(0))));
   const out=document.querySelector('#board'),brush=out.getContext('2d',{alpha:false}),canvas=document.querySelector('#screen');
   const display=new Display(canvas,model);
   const draw=(f,yaw,tilt,h,span,w,height,x,y,s=1.55)=>{
     model.pose(f);
     const cam=cameraBasis({yaw,tilt,center:[.002,(1465-h)/800,-.012],zoom:(height/span*800)/Math.min(height/2.08,w/1.17)},w,height);
     const a=Math.round(w*s),b=Math.round(height*s);
     display.resize(a,b);display.render(cam,s);
     brush.drawImage(canvas,x,y,w,height);
   };
   Object.assign(window,{draw,out,brush,trace,display});
  },{file:fs.readFileSync(path.join(pub,'Iris-long.glb')).toString('base64'),trace:require('./trace.json').map(({windX,windZ,yaw})=>[windX,windZ,yaw])});
  await callback(p);
 }finally{await browser.close()}
};
module.exports={shot,tmp,root,pub,mod};
if(require.main===module)shot(async p=>{
 for(const [f,yaw] of [[0,28],[0,180],[198,100],[401,150],[548,-90],[614,0],[625,-159],[695,35],[750,90]]){
   const data=await p.evaluate(([f,yaw])=>{
    out.width=740;out.height=840;brush.fillStyle='#eceee8';brush.fillRect(0,0,740,840);
    draw(f,yaw,4,350,704,740,840,0,0,1.5);
    return out.toDataURL('image/png').split(',')[1];
   },[f,yaw]);
   fs.writeFileSync(path.join(__dirname,'proofs',f+'-a'+yaw+'.png'),Buffer.from(data,'base64'));
 }
}).catch(err=>{console.error(err);process.exitCode=1});
