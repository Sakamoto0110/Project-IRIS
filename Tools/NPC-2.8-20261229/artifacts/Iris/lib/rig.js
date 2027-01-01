/* Offline Iris rig. Draw calls use pixels of the original reference space.
 * A pose is serialized as data only. Controls, displays and media stay separate. */
(function(host){
'use strict';
const K=host.IrisBones,F=host.IrisFace,H=host.IrisHands,A=host.IrisAnchors;
const {origin:o,D,add,sub,move,rot,clamp,S,metric}=K;
const base=()=>({body:{},pins:{},face:{preset:'neutral'},R:{preset:'source'},L:{preset:'source'},look:'base',front:'R',backR:false,backL:false});
function clean(input){
 const q=input&&typeof input==='object'?input:{};
 const a=base();a.pins=A.sanitize(q.pins);a.body=Object.keys(a.pins).length?A.apply(q.body,a.pins).body:K.normalize(q.body);
 const f=q.face||{},preset=F.presets.find(k=>k.id===f.preset)?.id||'neutral';
 a.face={preset,viseme:F.visemes.find(k=>k.id===f.viseme)?.id||'rest'};
 for(const c of F.controls)if(Number.isFinite(f[c.id]))a.face[c.id]=clamp(f[c.id],c.min,c.max);
 for(const s of S){
  const hand=q[s]||{};
  if(hand.preset&&hand.preset!=='source')a[s]=H.resolve({...hand,side:s});
  a['back'+s]=q['back'+s]===true;
 }
 a.look=['base','sage','pajamas'].includes(q.look)?q.look:'base';
 a.front=q.front==='L'?'L':'R';
 return a;
}
const examples=[
 ['neutral','Em repouso',{},'neutral'],
 ['hello','Aceno',{upperL:-34,flexL:-128,handL:1,head:7,earR:7,earL:-8,tail:12,sway:7,tip:-8},'happy',null,'wave+'],
 ['hold','Mão aberta',{upperR:37,flexR:121,handR:18,head:-5,earL:-7},'smile','open+'],
 ['effort','Determinação',{upperR:34,flexR:144,handR:-6,upperL:-16,flexL:31,handL:-10,head:-4,earL:4,earR:-8,thighL:-7,kneeL:1,sway:-25,tip:20},'determined','fist','fist'],
 ['peace','Vitória',{upperR:43,flexR:137,handR:4,upperL:-54,flexL:118,handL:-19,head:-10,torso:-3,earR:-11,sway:22,tip:-30},'wink','peace+',null],
 ['why','Dúvida',{upperR:24,flexR:-160,handR:-13,upperL:-32,flexL:-76,handL:-8,head:-8,earR:-12,earL:6,torso:-2,tail:20,tip:37},'curious','point','open+'],
 ['stretch','Alongar',{x:5,y:22,upperR:127,flexR:0,handR:2,upperL:-127,flexL:0,handL:-2,head:4,nod:-4,earR:-9,earL:10,liftR:4,liftL:4,sway:34,thighL:-7,thighR:7},'sleepy','open+','open+'],
 ['bravo','Comemorar',{upperR:54,flexR:87,handR:12,upperL:-48,flexL:-86,handL:-14,head:10,torso:2,sway:26,tip:-72,earL:8,earR:8,thighL:-22,kneeL:33,footL:-26},'laughing','fist+','fist+'],
 ['point','Olha ali',{x:117,upperR:81,flexR:-22,handR:15,upperL:-36,flexL:121,handL:-8,head:-5,earR:12,earL:6,tip:54},'smile','point', 'relaxed'],
 ['shy','Timidez',{upperR:19,flexR:-79,handR:9,upperL:-14,flexL:74,handL:-7,head:8,nod:5,earR:-21,earL:20,thighR:-4,kneeR:-2,footR:9,sway:12,tip:46},'shy','pinch','relaxed'],
 ['shock','Surpresa',{upperR:40,flexR:116,handR:9,upperL:-46,flexL:-112,handL:-10,head:-7,sway:16,tip:-64,earL:-8,earR:7},'startled','open+','open+'],
 ['walk','Em movimento',{upperR:15,flexR:-47,handR:12,upperL:-22,flexL:-10,handL:14,thighR:-10,kneeR:42,footR:-32,thighL:-14,kneeL:6,footL:3,hips:-2,head:5,torso:4,earR:10,sway:18,tip:49},'smile','relaxed','relaxed'],
 ['proud','Confiante',{upperR:57.5,flexR:-128.5,handR:28,upperL:-57,flexL:125,handL:-20,tail:24,head:6,hips:2,torso:-5,earL:11,thighL:-10,kneeL:5,sway:1,tip:-35},'smug','relaxed','relaxed'],
 ['cat','Patinhas',{upperR:58,flexR:-160,handR:-67,upperL:-62,flexL:160,handL:67,head:11,earR:-14,earL:13,sway:19,tip:76},'happy','paw+','paw+']
];
function example(id){
 const [_,label,body,preset,r,l]=examples.find(k=>k[0]===id)||examples[0];
 const a=base();a.body={...body};a.face={preset};
 for(const [s,code] of [['R',r],['L',l]])if(code)a[s]={preset:code.replace('+',''),palm:code.endsWith('+')};
 if(id==='point'){a.face.gazeX=-.55;a.body.yaw=-11}
 if(id==='why'){a.body.yaw=9;a.body.pitch=-4}
 if(id==='hello')a.body.yaw=-4;
 if(id==='shy'){a.body.yaw=-6;a.body.pitch=6}
 if(id==='stretch')a.body.pitch=-7;
 if(id==='effort')a.body.yaw=-5;
 if(id==='proud')for(const s of S)a[s]={preset:'open',side:s,palm:false,turn:.52,spread:.1};
 if(id==='walk')a.backL=true;
 return clean(a);
}
function mix(a,b,t){
 if(t<=0)return a;if(t>=1)return b;
 a=clean(a);b=clean(b);const p=clean(t<.5?a:b);
 const lerp=(x,y)=>x+(y-x)*t;
 for(const c of K.controls)p.body[c.id]=lerp(a.body[c.id],b.body[c.id]);
 p.pins=A.mix(a.pins,b.pins,t);
 const f=F.resolve(a.face),g=F.resolve(b.face);
 for(const c of F.controls)p.face[c.id]=lerp(f[c.id],g[c.id]);
 for(const s of S){
  if(a[s].preset==='source'&&b[s].preset==='source')continue;
  const u=H.resolve(a[s]),v=H.resolve(b[s]);
  if(p[s].preset==='source')p[s]=H.resolve({preset:'relaxed',side:s});
  p[s].fingers=u.fingers.map((x,i)=>lerp(x,v.fingers[i]));
  p[s].spread=lerp(u.spread,v.spread);
  p[s].turn=u.palm===v.palm?lerp(u.turn,v.turn):t<.5?lerp(u.turn,1,t*2):lerp(1,v.turn,t*2-1);
 }
 return p;
}
function animate(input,secs,flags={}){
 const q=clean(input),v=q.body;
 if(flags.breath!==false){
  v.breath=clamp(v.breath+.8*Math.sin(secs*1.52),-1,1);
  v.head+=.75*Math.sin(secs*1.07+.3);
  v.sway+=5*Math.sin(secs*1.83-.4);
  v.tip+=11*Math.sin(secs*1.83-1.8);
  v.earL+=3*Math.sin(secs*2.89)*Math.pow(.5+.5*Math.sin(secs*1.36),4);
  v.earR-=2*Math.sin(secs*3.03)*Math.pow(.5+.5*Math.cos(secs*1.36),4);
 }
 if(flags.blink!==false){
  const t=secs%7.62;
  const b=Math.max(0,...[1.6,5.32,5.63].map(x=>1-Math.abs(t-x)/.108));
  if(b>0){
   const f=F.resolve(q.face);
   for(const ff of ['blinkLeft','blinkRight'])q.face[ff]=f[ff]+(1-f[ff])*b;
  }
 }
 return q;
}
function circle(c,pt,r,fill,stroke,w=.85,ry=r){
 c.beginPath();c.ellipse(pt[0],pt[1],r,ry,0,0,Math.PI*2);
 c.fillStyle=fill;c.fill();
 if(stroke){c.strokeStyle=stroke;c.lineWidth=w;c.stroke()}
}
function tailSpline(c,list){
 c.save();c.lineCap='round';c.lineJoin='round';
 function path(off){
  c.beginPath();c.moveTo(list[0][0],list[0][1]+off);
  for(let i=0;i<list.length-1;i++){
   const l=list[i-1]||list[i],a=list[i],b=list[i+1],r=list[i+2]||b;
   c.bezierCurveTo(a[0]+(b[0]-l[0])/6,a[1]+(b[1]-l[1])/6+off,b[0]-(r[0]-a[0])/6,b[1]-(r[1]-a[1])/6+off,b[0],b[1]+off);
  }
 }
 path(0);c.lineWidth=23;c.strokeStyle='#3f3039';c.stroke();
 c.lineWidth=21;c.strokeStyle='#71666c';c.stroke();
 path(-1);c.lineWidth=18.6;c.strokeStyle='#988b8f';c.stroke();
 c.restore();
}
// Cylindrical cel-shaded skin sections. The elbow is a common round bearing,
// including the crease on the inside of a bend. No limb-length rescaling.
function skin(c,start,end,s,fore,flex,articulated=false){
 const L=metric(start,end),side=s==='R'?1:-1;
 c.save();c.translate(...start);c.rotate(K.theta(sub(end,start))*D);c.scale(side,1);
 c.lineJoin='round';c.lineCap='round';c.lineWidth=1.05;
 const tone=c.createLinearGradient(-24,0,24,0);tone.addColorStop(0,'#f8c7aa');tone.addColorStop(.46,'#facbac');tone.addColorStop(1,'#f7c4a6');
 c.fillStyle=tone;c.strokeStyle='#502d26';
 if(!fore){
   c.beginPath();c.moveTo(-19,70);c.bezierCurveTo(-28,97,-23,145,-20,L);
   c.arc(0,L,20,Math.PI,0,true);c.bezierCurveTo(24,139,27,102,17,85);c.closePath();c.fill();c.stroke();
   c.beginPath();c.moveTo(-24,83);c.lineTo(19,85);c.quadraticCurveTo(22,121,19.4,L+1);
   c.quadraticCurveTo(15,L+7,10,L+9);c.bezierCurveTo(14,158,20,124,13,111);c.quadraticCurveTo(5,102,-24,83);
   c.fillStyle='#de9e7a';c.fill();
 }else{
   const left=articulated?-14.47:-12.7,right=articulated?14.47:13.1,extra=articulated?.125:3;
   c.beginPath();c.moveTo(-19.8,0);c.arc(0,0,19.8,Math.PI,Math.PI*2);
   c.bezierCurveTo(23,39,13,80,right,L+extra);c.lineTo(left,L+extra);
   c.bezierCurveTo(-14,128,-34,77,-21.9,22);c.lineTo(-19.8,0);c.fill();
   c.beginPath();c.moveTo(15,3);c.bezierCurveTo(23,40,13,123,12,L+1);c.lineTo(10,L);
   c.bezierCurveTo(7,139,20,87,15,3);c.fillStyle='#e5a480';c.fill();
   c.beginPath();c.moveTo(left,L);c.bezierCurveTo(-14,128,-34,77,-21.9,22);c.lineTo(-19.8,0);
   if(flex*side>25)c.arc(0,0,19.8,Math.PI,Math.PI+Math.min(2.5,Math.abs(flex)*D)*.93);
   c.stroke();
   c.beginPath();c.moveTo(right,L);c.bezierCurveTo(13,80,23,39,19.8,0);
   if(flex*side< -25)c.arc(0,0,19.8,0,-Math.min(2.5,Math.abs(flex)*D)*.93,true);
   c.stroke();
   c.beginPath();c.moveTo(4,-7);c.lineTo(10,13);c.lineTo(13,6);c.fillStyle='#e1a281';c.fill();
   c.beginPath();c.moveTo(4,-7);c.lineTo(10,13);c.strokeStyle='#9a5942';c.lineWidth=.82;c.stroke();
 }
 c.restore();
}
function draw(c,model,set,options={}){
 const state=clean(model),{p,a,q}=K.forward(state.body),clothes=set[state.look]||set.base;
 const layer=id=>clothes[id]||set.base[id];
 const order=state.front==='L'?['R','L']:['L','R'];
 function at(dest,angle,orig,fun,scaleY=1){
  c.save();c.translate(...dest);c.rotate(angle*D);c.scale(1,scaleY);c.translate(-orig[0],-orig[1]);fun();c.restore();
 }
 function raw(id){const z=layer(id);if(z)c.drawImage(z.image,...z.rect)}
 function part(id,dest,angle,stretch=1){
  const z=layer(id);if(!z)return;
  at(dest,angle,z.origin,()=>{
   if(id==='top'&&state.look==='pajamas'){
     c.beginPath();c.moveTo(363,249);c.lineTo(642,249);c.lineTo(642,380);
     c.lineTo(610,386);c.lineTo(603,405);c.lineTo(607,431);
     c.lineTo(653,533);c.lineTo(653,764);c.lineTo(350,764);c.lineTo(350,505);
     c.lineTo(404,438);c.lineTo(409,405);c.lineTo(402,386);c.lineTo(356,380);c.closePath();c.clip();
   }else if(clothes===set.base&&/^(thigh|shin)/.test(id)){
     const [x,y]=o['knee'+id.slice(-1)];
     c.beginPath();
     if(id.startsWith('shin'))c.rect(x-195,y-.7,390,460);
     else{
      c.moveTo(x-200,y-450);c.lineTo(x+200,y-450);c.lineTo(x+200,y-1);c.lineTo(x+32.5,y-1);
      c.arc(x,y-1,32.5,0,Math.PI);c.lineTo(x-200,y-1);c.closePath();
     }
     c.clip();
   }
   raw(id);
  },stretch);
 }
 const color=(s,name,fallback)=>clothes.ink?.[name+s]||clothes.ink?.[name]||fallback;
 c.save();c.lineJoin='round';c.lineCap='round';
 if(options.background==='arch'&&set.stage){
  c.drawImage(set.stage,0,0,1024,1536);
  for(const s of S){
    const ankle=p['ankle'+s],foot=add(ankle,rot([0,116],a['foot'+s]));
    const strength=clamp(.24-(1460-foot[1])*.0012,.035,.28);
    c.save();c.translate(foot[0],1440+clamp(foot[1]-1452,-20,42));c.scale(1,.18);
    const gr=c.createRadialGradient(0,0,1,0,0,143);gr.addColorStop(0,'rgba(65,39,40,'+strength+')');gr.addColorStop(1,'rgba(65,39,40,0)');
    circle(c,[0,0],143,gr);c.restore();
  }
 }else if(options.background==='solid'){c.fillStyle=options.color||'#33334c';c.fillRect(0,0,1024,1536)}
 if(Math.abs(q.sway)+Math.abs(q.tip)<1e-4)part('tail',p.tail,a.tail);else tailSpline(c,p.tailPoints);
 for(const s of order){
  const hip=p['hip'+s],knee=p['knee'+s],ankle=p['ankle'+s];
  const pants=color(s,'pants','#3c3e59');
  circle(c,hip,53.5,pants,'#231d2d',.85,52);
  circle(c,knee,33.1,pants,'#201e30');
  circle(c,ankle,15.4,color(s,'ankle','#f3c5a6'),'#40221e',.86,12);
  part('foot'+s,ankle,a['foot'+s]);
  part('shin'+s,knee,a['shin'+s]);
  part('thigh'+s,hip,a['thigh'+s]);
 }
 part('hips',p.hip,a.hips);
 function upper(s){
  const atSh=p['shoulder'+s],arm=a['upper'+s];
  const fabric=color(s,'shirt','#3b787f');
  if(clothes===set.base){
    circle(c,atSh,Math.abs(q['upper'+s])>16?25:21,fabric,null,.85,26);
    at(p.spine,a.torso,o.spine,()=>{
     c.save();if(s==='L'){c.translate(1013,0);c.scale(-1,1)}
     c.fillStyle=fabric;c.beginPath();c.moveTo(412,353);c.quadraticCurveTo(381,332,374,373);
     c.lineTo(395,396);c.lineTo(410,439);c.lineTo(420,436);c.closePath();c.fill();c.restore();
    },1+.011*q.breath);
  }
  if(clothes===set.base)skin(c,atSh,p['elbow'+s],s,false,q['flex'+s]);
  else part('upper'+s,atSh,arm);
  part('sleeve'+s,atSh,arm);
 }
 function lower(s){
   const elbow=p['elbow'+s],wrist=p['wrist'+s];
   const h=state[s];
   if(clothes===set.base){
     if(h.preset!=='source')circle(c,wrist,14.52,'#f9c7a9','#512d25',.96);
     skin(c,elbow,wrist,s,true,q['flex'+s],h.preset!=='source');
   }
   else {
     circle(c,elbow,color(s,'elbowRadius',19.6),color(s,'sleeve','#f8c7ac'),null);
     part('fore'+s,elbow,a['fore'+s]);
   }
   if(clothes===set.base)circle(c,wrist,11.8,'#f9c7a9',null);
   if(h.preset==='source')part('hand'+s,wrist,a['hand'+s]);
   else at(wrist,a['hand'+s],[0,0],()=>{
    if(clothes===set.base){c.beginPath();c.rect(-90,-.46,180,140);c.clip()}
    H.draw(c,{...h,side:s});
   });
 }
 for(const s of order)if(state['back'+s]){upper(s);lower(s)}else if(clothes===set.base&&q['upper'+s]*(s==='R'?1:-1)>-6)upper(s);
 part('top',p.spine,a.torso,1+.011*q.breath);
 for(const s of order)if(!state['back'+s]&&(clothes!==set.base||q['upper'+s]*(s==='R'?1:-1)<=-6))upper(s);
 if(host.IrisTurn&&(q.yaw||q.pitch||q.earR||q.earL||q.nod||q.head)){
   at(p.neck,a.head,o.neck,()=>host.IrisTurn.draw(c,{...q,face:state.face,supportEars:true,supportNeck:true},set.reference,set.base));
 }else{
   for(const s of S)part('ear'+s,p['ear'+s],a['ear'+s]);
   at(p.neck,a.head,o.neck,()=>{
     raw('hairFace');F.draw(c,state.face,set.reference);
   });
 }
 for(const s of order)if(!state['back'+s])lower(s);
 c.restore();
 return {p,a,q};
}
host.IrisRig=Object.freeze({clean,base,example,examples:examples.map(([id,label])=>({id,label})),mix,animate,draw});
})(typeof window!=='undefined'?window:globalThis);
