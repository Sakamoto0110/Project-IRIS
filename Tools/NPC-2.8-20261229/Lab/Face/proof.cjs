const {layer,read,save,root,target,path,fs}=require('./canvas.cjs');
require(path.resolve(root,'artifacts/Iris/lib/face.js'));
const face=globalThis.IrisFace;
const manifest={
  reference:'upscaled/A09.png',size:[2048,3072],space:'top-left',composite:'source-over',
  format:'RGBA PNG',crop:[864,320,320,256],controls:face.controls,entries:[]
};

function overlay(image,cfg,dir,name){
  const c=layer(320,256);
  c.scale(2,2);
  c.translate(-432,-160);
  face.draw(c,cfg,image);
  const crop=dir+'/'+name+'.png';
  save(c.canvas,crop);
  const full='full/'+name+'.png';
  const original=layer(2048,3072);
  original.drawImage(c.canvas,864,320);
  save(original.canvas,full);
  manifest.entries.push({cfg,values:face.resolve(cfg),crop,full});
}
function sheet(image,items,name,cols,zoom,box=[428,154,162,148]) {
  const [x,y,w,h]=box;
  const W=w*zoom,H=h*zoom;
  const footer=32;
  const ctx=layer(cols*(W+2)+2,Math.ceil(items.length/cols)*(H+footer+2)+2);
  ctx.fillStyle='#1d1e25';ctx.fillRect(0,0,ctx.canvas.width,ctx.canvas.height);
  ctx.imageSmoothingQuality='high';
  items.forEach(({label,...cfg},index)=>{
    let l=2+(index%cols)*(W+2),t=2+Math.floor(index/cols)*(H+footer+2);
    ctx.save();ctx.translate(l,t);
    ctx.beginPath();ctx.rect(0,0,W,H);ctx.clip();
    ctx.scale(zoom,zoom);
    ctx.translate(-x,-y);
    ctx.drawImage(image,0,0,1024,1536);
    face.draw(ctx,cfg,image);
    ctx.restore();
    ctx.font='bold 15px Segoe UI';
    ctx.fillStyle='#ede6e0';
    ctx.fillText(label,l+13,t+H+22);
    ctx.font='13px Consolas';
    ctx.fillStyle='#a0d1ba';
    ctx.textAlign='right';
    ctx.fillText('IRIS  /  '+ (index+1).toString().padStart(2,'0'), l+W-14, t+H+21);
    ctx.textAlign='left';
  });
  save(ctx.canvas,name+'.png');
}
(async()=>{
  const image=await read('upscaled/A09.png');
  const expressions=face.presets.map(({id,label})=>({preset:id,label}));
  const visemes=face.visemes.map(({id,label})=>({viseme:id,label}));
  const frames=[0,.06,.14,.22,.32,.46,.55,.65,.75,.85,.95,1].map(v=>({blinkLeft:v,blinkRight:v,label:'Piscar '+Math.round(100*v)+'%'}));
  const gazes=[-1,0,1].flatMap(y=>[-1,0,1].map(x=>({gazeX:x,gazeY:y,label:'X '+x+'   Y '+y})));
  sheet(image,expressions,'expressions',4,2,[410,110,198,198]);
  sheet(image,visemes,'speech',3,3);
  sheet(image,frames,'blink',3,3,[437,172,144,75]);
  sheet(image,gazes,'gaze',3,3,[437,172,144,75]);
  sheet(image,[expressions[0],expressions[2],expressions[3],expressions[6],expressions[7],expressions[15]],'inspection',2,5,[437,167,144,123]);
  const dir='overlays';
  for(const folder of [dir,'full'])fs.mkdirSync(path.join(target,folder),{recursive:true});
  face.presets.forEach(({id})=>overlay(image,{preset:id},dir,id));
  face.visemes.forEach(({id})=>overlay(image,{viseme:id},dir,'speech-'+id));
  fs.writeFileSync(path.join(target,'overlay-index.json'),JSON.stringify(manifest,null,2)+'\n');
})();
