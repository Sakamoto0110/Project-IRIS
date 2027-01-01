const fs=require('fs'),path=require('path');
const {createCanvas,loadImage}=require(require.resolve('@napi-rs/canvas',{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
const ids=process.argv.slice(2);
(async()=>{
const w=312,h=468,face=260,n=ids.length;
const output=createCanvas(w*n, h+face+38);const ctx=output.getContext('2d');
ctx.fillStyle="#231e2a";ctx.fillRect(0,0,output.width,output.height);
for(let i=0;i<ids.length;i++){
 const id=ids[i],pic=await loadImage('upscaled/'+id+'.png');
 ctx.fillStyle='#746f7a';ctx.fillRect(i*w,33,w-2,h);
 ctx.drawImage(pic,i*w,33,w-2,h);
 ctx.fillStyle='white';ctx.font='17px Segoe UI';ctx.fillText(id,i*w+12,23);
 ctx.drawImage(pic,650,48,736,616,i*w,36+h,w-2,face);
}
fs.writeFileSync('reviews/'+ids.slice(0,2).join('_')+'.png',output.toBuffer('image/png'));
})();
