/* Two-sided body collider for a fixed standing torso. Orthographic depth is
   measured in author units (1/800 m). Rebuild if the body pose changes.
   A conservatively filtered envelope gives the guides finite width. */
const W=480,H=500,X=266,Y=212;
function skinned(g,p,P){
 const pos=g.accessor(p.attributes.POSITION);
 if(!P)return pos;
 const pts=new Float32Array(pos.length),ids=g.accessor(p.attributes.JOINTS_0),wt=g.accessor(p.attributes.WEIGHTS_0);
 for(let n=0,k=0;n<pts.length;n+=3,k+=4){
   const x=pos[n],y=pos[n+1],z=pos[n+2];
   for(let j=k;j<k+4;j++){
     if(!wt[j])continue;
     const b=16*ids[j];
     for(let i=0;i<3;i++)pts[n+i]+=wt[j]*(P[b+i]*x+P[b+4+i]*y+P[b+8+i]*z+P[b+12+i]);
   }
 }
 return pts;
}
function makeBody(g,P){
 const far=new Float32Array(W*H).fill(-1e3),near=new Float32Array(W*H).fill(-1e3);
 for(const m of g.doc.meshes.filter(m=>/^(06 |07 |08 |10 )/.test(m.name)))for(const p of m.primitives){
  const pts=skinned(g,p,P),tri=g.accessor(p.indices);
  for(let i=0;i<tri.length;i+=3){
    const a=3*tri[i],b=3*tri[i+1],c=3*tri[i+2],x0=506+pts[a]*800-X,y0=1465-pts[a+1]*800-Y,z0=-pts[a+2]*800;
    const ax=(pts[b]-pts[a])*800,ay=(pts[a+1]-pts[b+1])*800,bx=(pts[c]-pts[a])*800,by=(pts[a+1]-pts[c+1])*800;
    const det=ax*by-ay*bx;if(Math.abs(det)<1e-6)continue;
    for(let y=Math.max(0,Math.ceil(y0+Math.min(0,ay,by)));y<=Math.min(H-1,y0+Math.max(0,ay,by));y++)
     for(let x=Math.max(0,Math.ceil(x0+Math.min(0,ax,bx)));x<=Math.min(W-1,x0+Math.max(0,ax,bx));x++){
      const u=((x-x0)*by-(y-y0)*bx)/det,v=((y-y0)*ax-(x-x0)*ay)/det;
      if(u<-.00001||v<-.00001||u+v>1.00001)continue;
      const z=z0*(1-u-v)-800*(u*pts[b+2]+v*pts[c+2]),k=y*W+x;
      far[k]=Math.max(far[k],z);near[k]=Math.max(near[k],-z);
     }
  }
 }
 function broaden(src){
  const a=new Float32Array(src.length),pad=new Float32Array(src.length);
  for(let j=0;j<H;j++)for(let i=0;i<W;i++){
   const k=j*W+i;let best=-58;
   for(let dx=-28;dx<=28;dx++)best=Math.max(best,(src[k+dx]??-1e3)-Math.max(0,Math.abs(dx)-16)**2*.12);
   a[k]=best;
  }
  for(let j=0;j<H;j++)for(let i=0;i<W;i++){
   const k=j*W+i;let best=-58;
   for(let dy=-15;dy<=31;dy++)best=Math.max(best,(a[k+dy*W]??-1e3)-Math.max(0,Math.abs(dy)-5)**2*.055);
   pad[k]=best;
  }
  for(let iter=0;iter<3;iter++){
   for(let k=4*W;k<(H-4)*W;k++)a[k]=(pad[k-4]+pad[k+4]+pad[k-2]+pad[k+2]+pad[k]*2)/6;
   for(let k=4*W;k<(H-4)*W;k++)pad[k]=(a[k-4*W]+a[k+4*W]+a[k-2*W]+a[k+2*W]+a[k]*2)/6;
  }
  return pad;
 }
 const maps=[broaden(far),broaden(near)];
 function limit(x,y,front){
   const a=maps[+front],s=x-X,t=y-Y,i=Math.floor(s),j=Math.floor(t),k=j*W+i;
   if(i<1||i>=W-1||j<1||j>=H-1)return -58;
   const u=s-i,v=t-j;
   return (1-v)*((1-u)*a[k]+u*a[k+1])+v*((1-u)*a[k+W]+u*a[k+W+1]);
 }
 return {limit,far,near,X,Y,W,H};
}
module.exports={makeBody};
