const fs=require('node:fs'),path=require('node:path');
process.chdir(path.resolve(__dirname,'../..'));
const x=n=>require(require.resolve(n,{paths:[path.resolve(path.dirname(process.execPath),'..'),__dirname]}));
const {createCanvas,loadImage}=x('@napi-rs/canvas'),sharp=x('sharp');
(async()=>{
  const file='artifacts/fragments/',atlas=JSON.parse(fs.readFileSync(file+'atlas.json'));
  const tex={};
  const c=createCanvas(2048,3072),g=c.getContext('2d');
  g.fillStyle='#699a73';g.fillRect(0,0,c.width,c.height);
  g.scale(2,2);
  const order='tail footR footL shinR shinL thighR thighL hips upperR upperL foreR foreL handR handL top sleeveR sleeveL earR earL hairFace'.split(' ');
  for(const id of order){const layer=atlas.parts[id],im=tex[id]=await loadImage(file+layer.file);g.drawImage(im,...layer.rect)}
  fs.writeFileSync('reviews/sprites.png',c.toBuffer('image/png'));
  await sharp('reviews/sprites.png').extract({left:602,top:110,width:990,height:2850}).resize(495).toFile('reviews/sprites-sm.png');
})();
