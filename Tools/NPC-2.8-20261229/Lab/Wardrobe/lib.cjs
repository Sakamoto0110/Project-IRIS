// Local sprite authoring helpers. Source coordinates are logical A09 pixels.
'use strict';
const path=require('node:path');
const fs=require('node:fs');
const root=path.resolve(__dirname,'../..');
const resolvePackage=name=>require(require.resolve(name,{paths:[__dirname,path.resolve(path.dirname(process.execPath),'..')]}));
const {createCanvas,loadImage,Path2D}=resolvePackage('@napi-rs/canvas');
const canvas=(w,h)=>createCanvas(w,h).getContext('2d');
const source=async id=>{
  const image=await loadImage(path.join(root,'upscaled',id+'-alpha.png'));
  if(image.width!==2048||image.height!==3072)throw new Error('Expected 2x TTA source.');
  const c=canvas(2048,3072);
  c.drawImage(image,0,0);
  const pixels=c.getImageData(0,0,2048,3072).data;
  const offset=(x,y)=>(Math.floor(2*y)*2048+Math.floor(2*x))*4;
  const rgb=(x,y)=>Array.from(pixels.slice(offset(x,y),offset(x,y)+4));
  const alpha=(x,y)=>pixels[offset(x,y)+3];
  const luma=(x,y)=>{
    const i=offset(x,y);
    return pixels[i+3]<32?256:(pixels[i]+pixels[i+1]*2+pixels[i+2])*.25;
  };
  return {image,pixels,alpha,luma,rgb};
};
const destination=key=>path.join(root,'artifacts/wardrobe',key);
const baseAtlas=JSON.parse(fs.readFileSync(path.join(root,'artifacts/fragments/atlas.json'),'utf8'));
const garments={sage:'P11',pajamas:'P12'};
module.exports={fs,path,root,canvas,loadImage,Path2D,source,destination,baseAtlas,garments};
