/* Iris / 2.8 — deterministic, side-effect-free planar skeleton.
   Units are source pixels (1024 x 1536). Positive angles are clockwise on screen.
   R = Iris' anatomical right, screen left. All joint offsets are from A09. */
(function (host) {
  'use strict';
  const D = Math.PI / 180, S = ['R','L'];
  const clamp=(n,lo,hi)=>Math.min(hi,Math.max(lo,n));
  const metric=(a,b)=>Math.hypot(a[0]-b[0],a[1]-b[1]);
  const rot=([x,y],d)=>[x*Math.cos(d*D)-y*Math.sin(d*D),x*Math.sin(d*D)+y*Math.cos(d*D)];
  const sub=(a,b)=>[a[0]-b[0],a[1]-b[1]],add=(a,b)=>[a[0]+b[0],a[1]+b[1]];
  const move=(a,o,d)=>add(o,rot(sub(a,o),d));
  const theta=([x,y])=>Math.atan2(-x,y)/D;
  const wrap=a=>((a+180)%360+360)%360-180;
  const origin={
    hip:[506,718],spine:[507,678],neck:[509,282],face:[509,203],earR:[424,126],earL:[588,124],
    shoulderR:[394,377],elbowR:[385,564],wristR:[350,753],shoulderL:[619,377],elbowL:[625,564],wristL:[658,753],
    hipR:[437,735],kneeR:[435,1014],ankleR:[416,1336],hipL:[572,735],kneeL:[571,1014],ankleL:[581,1336],
    tail:[602,711]
  };
  const controls=[];
  function ctl(id,label,group,min,max,step=1,zero=0){controls.push({id,label,group,min,max,step,default:zero})}
  ctl('x','Deslocar na horizontal','Base',-260,260);
  ctl('y','Altura da base','Base',-285,257);
  ctl('hips','Inclinar quadril','Base',-19,19,.5);
  ctl('torso','Inclinar tronco','Postura',-24,24,.5);
  ctl('breath','Respirar','Postura',-1,1,.01);
  ctl('head','Inclinar cabeça','Postura',-28,28,.5);
  ctl('nod','Altura da cabeça','Postura',-6,11,.5);
  ctl('yaw','Girar o rosto','Postura',-12,12,.5);
  ctl('pitch','Erguer ou baixar o rosto','Postura',-8,8,.5);
  ctl('earR','Orelha direita','Orelhas',-28,18,.5);
  ctl('earL','Orelha esquerda','Orelhas',-18,28,.5);
  ctl('tail','Girar a cauda','Cauda',-120,120,.5);
  ctl('sway','Balanço','Cauda',-82,82,.5);
  ctl('tip','Curvar a ponta','Cauda',-115,115,.5);
  for(const s of S){
    const arm='Braço '+(s==='R'?'direito':'esquerdo'),leg='Perna '+(s==='R'?'direita':'esquerda');
    ctl('lift'+s,'Subir ombro',arm,-9,20,.5);
    ctl('upper'+s,'Girar braço',arm,-180,180,.5);
    ctl('flex'+s,'Dobrar cotovelo',arm,-160,160,.5);
    ctl('hand'+s,'Girar punho',arm,-98,98,.5);
    ctl('thigh'+s,'Girar coxa',leg,-78,78,.5);
    ctl('knee'+s,'Dobrar joelho',leg,-126,126,.5);
    ctl('foot'+s,'Girar pé',leg,-73,73,.5);
  }
  const limits=Object.fromEntries(controls.map(c=>[c.id,c]));
  const safe=(key,v)=>{const c=limits[key];return Number.isFinite(v)?clamp(v,c.min,c.max):c.default};
  function normalize(q={}){
    const ret={};
    for(const c of controls)ret[c.id]=safe(c.id,q?.[c.id]);
    return ret;
  }
  function forward(q={}){
    q=normalize(q);
    const p={},a={hips:q.hips,torso:q.hips+q.torso},shift=[q.x,q.y];
    p.hip=add(origin.hip,shift);
    function lower(name){return add(move(origin[name],origin.hip,a.hips),shift)}
    p.spine=lower('spine');
    function upper(name,dy=0){
      const v=sub(origin[name],origin.spine);
      return add(p.spine,rot([v[0],v[1]*(1+.011*q.breath)+dy],a.torso));
    }
    p.neck=upper('neck',q.nod);a.head=a.torso+q.head;
    const head=name=>{
      const ref=host.IrisTurn&&(q.yaw||q.pitch)?host.IrisTurn.project(origin[name],q):origin[name];
      return add(p.neck,rot(sub(ref,origin.neck),a.head));
    };
    p.face=head('face');
    for(const s of S){
      const bind=(start,end,angle)=>{
        a[end]=angle;
        p[end]=add(p[start],rot(sub(origin[end],origin[start]),angle));
      };
      p['ear'+s]=head('ear'+s);a['ear'+s]=a.head+q['ear'+s];
      p['shoulder'+s]=upper('shoulder'+s,-q['lift'+s]);
      a['upper'+s]=a.torso+q['upper'+s];
      bind('shoulder'+s,'elbow'+s,a['upper'+s]);
      a['fore'+s]=a['upper'+s]+q['flex'+s];
      bind('elbow'+s,'wrist'+s,a['fore'+s]);
      a['hand'+s]=a['fore'+s]+q['hand'+s];
      p['hip'+s]=lower('hip'+s);
      a['thigh'+s]=a.hips+q['thigh'+s];
      bind('hip'+s,'knee'+s,a['thigh'+s]);
      a['shin'+s]=a['thigh'+s]+q['knee'+s];
      bind('knee'+s,'ankle'+s,a['shin'+s]);
      a['foot'+s]=a['shin'+s]+q['foot'+s];
    }
    p.tail=lower('tail');
    a.tail=a.hips+q.tail;
    const chain=[[602,711],[646,727],[696,707],[721,662],[719,605],[712,559],[730,524],[767,510]];
    p.tailPoints=[p.tail];
    for(let i=1;i<chain.length;i++){
      const t=(i-1)/(chain.length-2);
      p.tailPoints.push(add(p.tailPoints[i-1],rot(sub(chain[i],chain[i-1]),a.tail+q.sway*t+q.tip*Math.max(0,3*t-2))));
    }
    p.tip=p.tailPoints.at(-1);
    return {p,a,q};
  }
  // Two-link IK with a continuous pole choice and projection on the closest
  // boundary when the root, reach or bend limit excludes the requested point.
  function solve(q,key,target,pole=0){
    const {p,a,q:values}=forward(q);
    const match=/^(wrist|ankle)(R|L)$/.exec(key);
    if(!match||!Array.isArray(target)||!target.slice(0,2).every(Number.isFinite)||target.length<2)throw TypeError('Invalid effector');
    const arm=match[1]==='wrist',s=match[2];
    const root=(arm?'shoulder':'hip')+s, mid=(arm?'elbow':'knee')+s;
    const first=(arm?'upper':'thigh')+s,second=(arm?'flex':'knee')+s;
    const base=arm?a.torso:a.hips;
    const l1=metric(origin[root],origin[mid]),l2=metric(origin[mid],origin[key]);
    const t1=theta(sub(origin[mid],origin[root])),t2=theta(sub(origin[key],origin[mid]));
    const dt=wrap(t2-t1);
    const v=sub(target,p[root]),dist=Math.hypot(...v);
    const bearing=dist>1e-7?theta(v):theta(sub(p[key],p[root]));
    const bend=Math.acos(clamp((dist*dist-l1*l1-l2*l2)/(2*l1*l2),-1,1))/D;
    let best=null;
    function consider(d1,d2){
      const u=safe(first,d1),b=safe(second,d2);
      const n1=(base+t1+u)*D,n2=(base+t2+u+b)*D;
      const actual=[p[root][0]-l1*Math.sin(n1)-l2*Math.sin(n2),p[root][1]+l1*Math.cos(n1)+l2*Math.cos(n2)];
      const error=metric(actual,target);
      const change=Math.abs(wrap(values[first]-u))+Math.abs(values[second]-b);
      const score=error+change*1e-7;
      if(!best||score<best.score)best={first,second,values:{[first]:u,[second]:b},actual,error,score,clipped:error>.025,pole:Math.sign(dt+b)||1};
    }
    const branches=pole?[Math.sign(pole)]:[1,-1];
    for(const sign of branches){
      const lo=sign>0?-dt:limits[second].min;
      const hi=sign>0?limits[second].max:-dt;
      for(const b of [clamp(sign*bend-dt,lo,hi),lo,hi]){
        const beta=(dt+b)*D;
        const off=Math.atan2(l2*Math.sin(beta),l1+l2*Math.cos(beta))/D;
        const d=wrap(bearing-base-t1-off);
        consider(d,b);if(!arm)consider(d-360*Math.sign(d),b);
      }
      if(!arm){
        for(const u of [limits[first].min,limits[first].max]){
          const bvec=sub(v,rot([0,l1],base+t1+u));
          const want=wrap(theta(bvec)-base-t2-u);
          consider(u,clamp(want,lo,hi));
          consider(u,clamp(want-Math.sign(want)*360,lo,hi));
        }
      }
    }
    return best;
  }
  host.IrisBones=Object.freeze({forward,solve,normalize,origin,limits,controls,S,metric,rot,theta,wrap,sub,add,move,D,clamp});
})(typeof window !== 'undefined'?window:globalThis);
