'use strict';
// 8-connected component survey. Optional edge cleanup keeps only the main
// island plus its antialiased halo. The input layers are individual body parts.
function components(a,W,H,threshold){
 const seen=new Uint8Array(W*H),runs=[];
 for(let i=0;i<seen.length;i++){
  if(seen[i]||a[i*4+3]<threshold)continue;
  const run=[i];seen[i]=1;
  for(let z=0;z<run.length;z++){
   const x=run[z]%W;
   for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){
    if(x+dx<0||x+dx>=W)continue;
    const n=run[z]+dy*W+dx;
    if(n>=0&&n<seen.length&&!seen[n]&&a[n*4+3]>=threshold){seen[n]=1;run.push(n)}
   }
  }
  runs.push(run);
 }
 return runs.sort((a,b)=>b.length-a.length);
}
function clean(a,W,H){
 const islands=components(a,W,H,165);
 if(!islands.length)return;
 const keep=new Uint8Array(W*H);
 for(const i of islands[0]){
  keep[i]=1;
  for(let dy=-1;dy<=1;dy++)for(let dx=-1;dx<=1;dx++){
   const n=i+dy*W+dx;
   if(n>=0&&n<W*H&&a[4*n+3]<165)keep[n]=1;
  }
 }
 for(let j=0;j<W*H;j++)if(!keep[j])a[4*j+3]=0;
 for(const rem of components(a,W,H,1).slice(1))for(const n of rem)a[n*4+3]=0;
}
if(require.main===module){
 const {fs,sharp}=require('./runtime.cjs');
 (async()=>{
  for(const group of ['fragments','wardrobe/sage','wardrobe/pajamas']){
   const folder='artifacts/'+group;
   const atlas=JSON.parse(fs.readFileSync(folder+'/atlas.json'));
   for(const id of Object.keys(atlas.parts)){
    const {data,info}=await sharp(folder+'/'+id+'.png').ensureAlpha().raw().toBuffer({resolveWithObject:true});
    const result=[1,128,176].map(v=>components(data,info.width,info.height,v).slice(1));
    if(result.some(a=>a.length))console.log(group,id,result.map(a=>a.reduce((n,s)=>n+s.length,0)),result[0].slice(0,3).map(a=>a.length));
   }
  }
 })();
}
module.exports={components,clean};
