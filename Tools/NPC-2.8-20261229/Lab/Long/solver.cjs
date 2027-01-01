/* Position-based secondary motion in A09 author space. X right, Y down,
   Z back. Positions are in 1.25 mm units. Convert deltas to glTF at output. */
const {sin,cos,PI,sqrt,hypot,min,max}=Math,D=PI/180;
const clamp=(x,l=0,h=1)=>min(h,max(l,x)),mix=(x,y,t)=>x+(y-x)*t;
const ease=t=>t*t*(3-2*t),smooth=(a,b,t)=>ease(clamp((t-a)/(b-a)));
const sub=(a,b)=>[a[0]-b[0],a[1]-b[1],a[2]-b[2]],plus=(a,b)=>[a[0]+b[0],a[1]+b[1],a[2]+b[2]];
const len=a=>hypot(...a),scale=(a,s)=>a.map(x=>x*s),unit=a=>scale(a,1/len(a)),cross=(a,b)=>[a[1]*b[2]-a[2]*b[1],a[2]*b[0]-a[0]*b[2],a[0]*b[1]-a[1]*b[0]];
const mul=([x,y,z,w],[a,b,c,d])=>[w*a+x*d+y*c-z*b,w*b+y*d+z*a-x*c,w*c+z*d+x*b-y*a,w*d-x*a-y*b-z*c];
const rot=(q,v)=>{const t=scale(cross(q,v),2);return plus(v,plus(scale(t,q[3]),cross(q,t)))};
const partial=(q,k)=>unit([q[0]*k,q[1]*k,q[2]*k,mix(1,q[3],k)]);
const arc=(a,b)=>unit([...cross(a,b),1+a[0]*b[0]+a[1]*b[1]+a[2]*b[2]]);
const axis=(i,v)=>[+(i===0)*sin(v/2),+(i===1)*sin(v/2),+(i===2)*sin(v/2),cos(v/2)];
const pivot=[508,264,9],transform=(p,q)=>plus(rot(q,sub(p,pivot)),pivot);
const num=(i,j)=>'Long.'+String(i+1).padStart(2,'0')+'.'+String(j+1).padStart(2,'0');
const xyz=([x,y,z,w])=>[x,-y,-z,w];
const keys=[
 [0,0,0,0],[.6,0,0,0],[1.8,-21,3,-4],[3.25,24,-5,4],[4.45,5,8,-1],[5.0,2,0,0],
 [5.48,-44,-7,-5],[5.92,-42,-3,-4],[6.54,47,6,7],[6.96,43,3,3],[7.58,-36,9,-6],
 [8.08,-31,1,-4],[8.6,30,-10,4],[9.32,-7,9,-2],[10,0,0,0],
 [11.15,-18,1,4],[12.55,18,7,-6],[13.68,24,-2,-4],[14.75,-9,-5,2],[15.45,-18,4,-3],
 [16.25,14,-9,1],[17.06,24,-4,6],[18.05,1,16,-2],[18.88,-32,6,-6],[19.72,5,-5,6],
 [20.37,40,2,7],[21.04,-43,7,-7],[21.53,-34,0,-3],[22.05,33,-3,6],[22.69,16,11,3],
 [23.21,-35,1,-5],[23.82,35,-8,5],[24.22,31,-4,6],[24.85,-42,9,-5],[25.51,16,4,2],
 [26.12,12,-5,-3],[26.81,-18,4,-6],[27.59,8,6,3],[28.36,0,0,0],[31,0,0,0]
];
function inputs(t){
 const n=keys.findIndex((q,i)=>i&&q[0]>=t),a=keys[n-1],b=keys[n],s=smooth(a[0],b[0],t);
 const [,yaw,nod,tilt]=a.map((x,i)=>mix(x,b[i],s));
 const head=mul(axis(1,-yaw*D),mul(axis(0,nod*D),axis(2,-tilt*D)));
 const gate=(a,b,c,d)=>smooth(a,b,t)*smooth(d,c,t);
 const side=gate(9.9,10.98,13.9,15.22),press=gate(14.72,15.6,19.65,20.52),gust=gate(19.7,20.45,25.12,26.1);
 const windX=side*(.86+.12*sin(3.7*t)+.1*sin(t*8.75))+press*.23*sin(3.2*t)+gust*(sin(3.35*(t-19.74))+.18*sin(6.2*t));
 const windZ=side*.35+press*(-.89+.13*sin(4.2*t))+gust*(.52+.35*cos(t*2.2));
 return {head,windX,windZ,yaw,nod,tilt};
}
class Solver{
 constructor(guides,body){
   this.body=body;this.time=0;this.bones=['head'];
   this.groups=guides.points.map((path,i)=>{
     const lens=path.slice(1).map((p,j)=>len(sub(p,path[j])));
     for(let j=0;j<lens.length;j++)this.bones.push(num(i,j));
     return {path,lens,points:path.map(p=>p.slice()),last:path.map(p=>p.slice()),i,front:i>=16,phase:i*2.39996,sign:i>=16?-1:1};
   });
   this.bangs=Object.entries(guides.bangs).map(([key,points])=>{
     this.bones.push('Hair.'+key+'.A','Hair.'+key+'.B');
     return {key:+key,x:0,v:0};
   });
   this.stats={shoulder:0,back:0,front:0,maxLengthError:0};
   this.yaw=0;
 }
 step(params,dt){
   const {head,windX,windZ,yaw}=params;this.time+=dt;
   const t=this.time;
   for(const c of this.bangs){
      const rate=19+c.key-19;
      c.v+=dt*(-rate*rate*c.x-1.15*rate*c.v+windX*14)-.26*(yaw-this.yaw)*D;
      c.x=clamp(c.x+dt*c.v,-.09,.09);
   }
   this.yaw=yaw;
   for(const c of this.groups){
     const {points:P,last,path,phase,i,front}=c;
     const anchor=transform(path[0],head);
     P[0]=anchor;
     for(let j=1;j<=9;j++){
       const b=path[j],u=P[j],v=last[j],f=j/9;
       const target=transform(b,head);
       const follow=smooth(4.9,.35,j);
       const k=(front?54:42)+3900*follow**3;
       const turbulence=1+.11*sin(t*6+phase*.5)+.08*sin(11*t+phase+f)+.1*cos(5*f+phase);
       const response=(.18+.82*f)*turbulence*(front?.82:1);
       const drag=Math.exp(-(4.25+.68*cos(phase)+4.2*follow)*dt);
       const bend=follow+.14*(1-follow)*smooth(10,4,j);
       const a=[
         (mix(b[0],target[0],bend)-u[0])*k+windX*(front?5800:8450)*response,
         (mix(b[1],target[1],follow)-u[1])*k+4290*(1-follow)-response*(2300*windX**2+900*windZ**2),
         (mix(b[2],target[2],follow)-u[2])*(k+32)+windZ*(front?4050:6400)*response
       ];
       for(let s=0;s<3;s++){
         const old=u[s];u[s]+=drag*(old-v[s])+dt*dt*a[s];v[s]=old;
       }
     }
   }
   // Bend resistance preserves flowing arcs without forcing the tips into
   // the silhouette of the original haircut. Neighbor constraints are soft.
   for(let k=0;k<9;k++){
    for(const c of this.groups){
     const {points:P,path,lens,i,front,sign}=c;
     for(let j=1;j<9;j++){
       const r=P[j],prev=P[j-1],next=P[j+1];
       for(let s=0;s<3;s++){
         const curve=path[j][s]-(path[j-1][s]+path[j+1][s])*.5;
         r[s]+=(.5*(prev[s]+next[s])-r[s]+.58*curve)*.043;
       }
     }
     if(k<8&&i>0&&i<16){
       const before=this.groups[i-1];
       for(let j=3;j<=9;j++)for(let s=0;s<3;s++){
         const d=(P[j][s]-before.points[j][s]-path[j][s]+before.path[j][s])*(s===1?.003:.01)*smooth(2,5,j)*(1-.80*smooth(6,10,j));
         P[j][s]-=d;before.points[j][s]+=d;
       }
     }
     for(let j=9;j>=1;j--){
       const u=P[j-1],v=P[j],dx=v[0]-u[0],dy=v[1]-u[1],dz=v[2]-u[2];
       const ratio=1-lens[j-1]/sqrt(dx*dx+dy*dy+dz*dz);
       const r=j>1?.43:0;
       for(let s=0;s<3;s++){
         const off=ratio*(v[s]-u[s]);u[s]+=off*r;v[s]-=off*(1-r);
       }
     }
     for(let j=1;j<=9;j++){
       const u=P[j-1],v=P[j],l=lens[j-1];
       let dx=v[0]-u[0],dy=v[1]-u[1],dz=v[2]-u[2];
       const rat=l/sqrt(dx*dx+dy*dy+dz*dz);
       dx*=rat;dy*=rat;dz*=rat;
       const h=u[1]+dy,x=u[0]+dx;
       // Pin the first part to the scalp. Gradually hand off to a sliding
       // shoulder / back / sleeve envelope measured from the actual body.
       if(h>259){
        const r=front?15:19.4+4.4*smooth(392,435,h)*smooth(550,488,h)*smooth(50,88,Math.abs(x-506));
        const z=this.body.limit(x,h,front)+r;
        const fall=smooth(258,324,h);
        const gap=z-sign*(u[2]+dz);
        if(gap>0){
          if(k===8&&h>315&&fall>.98&&z>24){
            const region=front?'front':(h<387?'shoulder':'back');this.stats[region]++;
          }
          const need=clamp(dz+gap*fall*sign,-l*.91,l*.91);
          let rem=sqrt(max(.00001,l*l-need*need)/max(1e-18,dx*dx+dy*dy));
          dx*=rem;dy*=rem;dz=need;
        }
       }
       v[0]=u[0]+dx;v[1]=u[1]+dy;v[2]=u[2]+dz;
     }
    }
   }
   this.current=params;
 }
 sample(){
   const q=this.current.head,result=[xyz(q)];
   for(const c of this.groups)for(let j=0;j<9;j++){
     const b=unit(sub(c.path[j+1],c.path[j])),v=unit(sub(c.points[j+1],c.points[j]));
     const hint=partial(q,smooth(6,-1,j)),d=mul(arc(rot(hint,b),v),hint);
     result.push(xyz(d));this.stats.maxLengthError=max(this.stats.maxLengthError,Math.abs(len(sub(c.points[j+1],c.points[j]))-c.lens[j]));
   }
   for(const c of this.bangs)result.push(xyz(mul(q,axis(2,c.x))),xyz(mul(q,axis(2,1.75*c.x))));
   return result;
 }
}
module.exports={Solver,inputs};
