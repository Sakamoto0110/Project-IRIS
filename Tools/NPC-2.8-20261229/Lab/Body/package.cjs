'use strict';
const {fs,path,cv,atlases,sharp,Rig,load,canvas,K}=require('./runtime.cjs');
const out='artifacts/Iris/assets';
fs.mkdirSync(out,{recursive:true});
const dataURL=b=>'data:image/png;base64,'+b.toString('base64');
(async()=>{
 const data=atlases(),set=await load();
 for(const group of Object.values(data)){
  for(const [id,t] of Object.entries(group)){
    if(id==='ink')continue;
    t.src=dataURL(fs.readFileSync(t.file));delete t.file;
  }
 }
 data.stage=dataURL(fs.readFileSync('upscaled/Stage.png'));
 data.prev={};
 const {c,g}=canvas(1);
 for(const {id} of Rig.examples){
  const pose=Rig.example(id);g.clearRect(0,0,1024,1536);Rig.draw(g,pose,set);
  data.prev[id]=dataURL(await sharp(c.toBuffer('image/png')).resize({width:166}).png().toBuffer());
 }
 const file=out+'/bundle.js';
 fs.writeFileSync(file,'/* Local images embedded for file:// export safety. */\nwindow.IrisArtwork='+JSON.stringify(data)+';\n');
 console.log('Packed',Object.keys(data),Math.round(fs.statSync(file).size/1024)+' KiB');
})().catch(e=>{console.error(e);process.exitCode=1});
