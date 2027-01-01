// Connected alpha checks identify accidental fragments of a neighboring garment.
'use strict';
const {path,fs,canvas,loadImage,garments,destination}=require('./lib.cjs');
function components(d,w,h,minAlpha=8){
  const n=w*h,tags=new Int32Array(n),q=new Int32Array(n),items=[];
  let next=1;
  for(let start=0;start<n;start++){
    if(tags[start]||d[start*4+3]<minAlpha)continue;
    const id=next++;
    q[0]=start;
    tags[start]=id;
    let front=0,back=1,left=w+1,top=h+1,right=0,bottom=0;
    while(front!==back){
      const u=q[front++],x=u%w,y=(u/w)|0;
      left=Math.min(x,left);top=Math.min(y,top);right=Math.max(x,right);bottom=Math.max(y,bottom);
      for(let i=Math.max(0,y-1);i<=Math.min(y+1,h-1);i++)for(let j=Math.max(0,x-1);j<=Math.min(x+1,w-1);j++){
        const k=i*w+j;
        if(tags[k]||d[k*4+3]<minAlpha)continue;
        tags[k]=id;q[back++]=k;
      }
    }
    items.push({id,size:back,rect:[left,top,right,bottom]});
  }
  items.sort((a,b)=>b.size-a.size);
  return {items,tags};
}
function trim(c){
  const w=c.canvas.width,h=c.canvas.height,buffer=c.getImageData(0,0,w,h);
  const {items,tags}=components(buffer.data,w,h,1);
  if(items.length<=1)return;
  for(let i=0;i<w*h;i++)if(tags[i]&&tags[i]!==items[0].id)buffer.data[i*4+3]=0;
  c.putImageData(buffer,0,0);
}
async function main(){
 for(const key of Object.keys(garments)){
   const dir=destination(key),data=JSON.parse(fs.readFileSync(path.join(dir,'atlas.json'),'utf8'));
   for(const [part,meta] of Object.entries(data.parts)){
      const img=await loadImage(path.join(dir,meta.file));
      const {width:w,height:h}=img,c=canvas(w,h);
      c.drawImage(img,0,0);
      const {items}=components(c.getImageData(0,0,w,h).data,w,h,12);
      console.log(key,part,items.length,items[0].rect,...items.slice(1,5).map(e=>e.size));
   }
 }
}
module.exports={components,trim};
if(require.main===module)main();
