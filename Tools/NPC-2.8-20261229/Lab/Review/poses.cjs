const {cv,Rig,load,canvas,fs,sharp}=require('../Body/runtime.cjs');
(async()=>{
 const set=await load(),look=process.argv[2]||'base';
 if(!set[look])throw Error('Missing outfit');
 const names=process.argv.slice(3);if(!names.length)names.push(...Rig.examples.map(k=>k.id));
 const w=348,h=504,cols=Math.min(4,names.length),sheet=cv.createCanvas(cols*w,Math.ceil(names.length/cols)*h),g=sheet.getContext('2d');
 const {c,g:ctx}=canvas(2);
 for(let i=0;i<names.length;i++){
   const id=names[i],p=Rig.example(id);p.look=look;
   ctx.clearRect(0,0,1024,1536);
   Rig.draw(ctx,p,set,{background:'solid',color:'#ddd2ca'});
   const frame=c.toBuffer('image/png');
   fs.writeFileSync('reviews/'+look+'-'+id+'.png',frame);
   const preview=await cv.loadImage(await sharp(frame).resize(324,486).png().toBuffer());
   const x=(i%cols)*w,y=Math.floor(i/cols)*h;
   g.fillStyle='#ddd2ca';g.fillRect(x,y,w-2,h-2);
   g.drawImage(preview,x+10,y+4);
   g.fillStyle='#303044';g.font='bold 14px Segoe UI';g.fillText(id,x+12,y+22);
 }
 fs.writeFileSync('reviews/poses-'+look+'.png',sheet.toBuffer('image/png'));
})();
