/* Dual hand constraint for a moving companion. Authored in A09 coordinates. */
(function(host){
'use strict';
const K=host.IrisBones,R=host.IrisRig,H=host.IrisHands;
const {add,rot,sub,clamp,wrap,metric,S}=K;
const modes=[['rock','Ninar'],['show','Dar oi'],['cuddle','Aconchegar'],['play','Brincar'],['free','Mover à mão']];
const bounds=[[408,606],[488,648],[-11,11]];
const ease=(t)=>.5-.5*Math.cos(Math.PI*clamp(t,0,1));
const mix=(x,y,t)=>x+(y-x)*t,sign=s=>s==='R'?-1:1;
function constrain(values){
 return bounds.map(([a,b],i)=>clamp(Number.isFinite(values?.[i])?values[i]:[507,559,0][i],a,b));
}
function targets(mode,t){
 const s=Math.sin,c=Math.cos;
 if(mode==='show')return [492+48*s(1.7*t),564+18*c(2*t),3-4*s(1.7*t)];
 if(mode==='cuddle')return [552+17*s(t),493+4*c(2*t),6+3*s(1.3*t)];
 if(mode==='play')return [507+94*s(1.5*t),562+70*c(t*3),-9*s(1.5*t+.34)];
 return [507+48*s(1.8*t),559+8*c(3.6*t),7.5*s(1.8*t)];
}
function handAngle(s,position){
 return position[2]+sign(s)*(92-(9+6*((position[0]-507)/99)**2)*ease((position[1]-528)/120));
}
function socket(s,position){
 const [x,y,angle]=position;
 return add([x,y],rot([sign(s)*114,59],angle));
}
function build(input={}){
 const {time:t=0,look='base',mode='rock',vx=0}=input;
 const pos=constrain(input.pos||targets(mode,t)),[x,y,angle]=pos;
 const dx=(x-507)/99,up=(648-y)/160;
 const happy=clamp(input.happy??+(mode==='cuddle'),0,1),play=clamp(input.play??+(mode==='play'),0,1);
 const sleep=clamp(input.sleep??+(mode==='rock'),0,1),wave=clamp(input.wave??+(mode==='show'),0,1);
 const blink=1-clamp(Math.abs((t+.22)%4.4-3.9)/.117,0,1);
 const gaze=clamp(input.focus??1,0,1);
 const b={torso:5.4*dx,head:-6.1*dx+3.5*sleep-5*happy+Math.sin(t*1.5),nod:2*up+happy*3,
  pitch:4.7*gaze+up, yaw:dx*8*gaze,breath:.6*Math.sin(t*1.63),
  liftR:up*18-7+angle*.47,liftL:up*18-7-angle*.47,
  earR:-4*happy+8*play+Math.sin(3.5*t)*2,earL:4*happy-9*play+Math.sin(3.4*t)*2,
  tail:8+6*dx,sway:12*Math.sin(1.6*t-1)+dx*19,tip:18*Math.cos(t*2.1-.65)-12*dx};
 const eyes=Math.max(blink,happy*(.79+.21*Math.cos(t)));
 const q={body:b,look,face:{preset:'smile',gazeX:dx*.62*gaze,gazeY:.8*gaze,
    smile:.55+.38*happy+.31*wave+.1*play,blinkLeft:eyes,blinkRight:eyes,
    mouthOpen:.025+.40*wave+.39*play+.09*happy,mouthWidth:.12+.34*wave+.1*play,
    squint:.25+.33*happy,blush:.22+.39*happy,browLeft:.14+.22*play,browRight:.12+.17*wave,
    teeth:wave*.65+.54*play}};
 for(const s of S){
   const n=sign(s),goal=socket(s,pos),ik=K.solve(b,'wrist'+s,goal,n);
   Object.assign(b,ik.values);
   b['hand'+s]=wrap(handAngle(s,pos)-(b.torso+b['upper'+s]+b['flex'+s]));
   const tight=clamp(input.grip??.49,0,1);
   q[s]={preset:'relaxed',side:s,palm:false,spread:.28-.15*tight,turn:.22+.18*tight,
     fingers:[.06+.25*tight,.08+.28*tight,.11+.31*tight,.15+.32*tight,.19+.34*tight]};
 }
 const pose=R.clean(q),body=K.forward(pose.body);
 const companion={t,pos,roll:-angle*.64+Math.sin(t*1.4)*3+clamp(-vx*.023,-4,4),happy,wave,play,sleep,
    meow:.5*play*(1+Math.sin(t*4.8)),blink:Math.max(1-clamp(Math.abs((t+.16)%5-2.79)/.16,0,1),sleep,happy*.8)};
 return {pos,pose,body,companion};
}
function measure(frame){
 const {pos,body:{p,a}}=frame;
 const hand={},orientation={},foot={},arm={};
 for(const s of S){
  hand[s]=metric(socket(s,pos),p['wrist'+s]);
  orientation[s]=Math.abs(wrap(a['hand'+s]-handAngle(s,pos)));
  foot[s]=metric(p['ankle'+s],K.origin['ankle'+s]);
  arm[s]=Math.abs(metric(p['elbow'+s],p['wrist'+s])-metric(K.origin['elbow'+s],K.origin['wrist'+s]));
 }
 return {hand,orientation,foot,arm};
}
class Player{
 constructor(){
  this.mode='rock';this.now=0;this.position=[507,561,0];this.velocity=[0,0,0];
  this.goal=[...this.position];this.look='base';this.focus=true;this.grip=.49;
  this.weights=[1,0,0,0,1];this.expression='awake';
 }
 drag(where){this.mode='free';this.goal=constrain(where)}
 tick(dt){
  const delta=clamp(Number.isFinite(dt)?dt:0,0,.1);this.now+=delta;
  if(this.mode!=='free')this.goal=constrain(targets(this.mode,this.now));
  const next=['rock','show','cuddle','play'].map((id,i)=>+(this.mode===id||this.mode==='free'&&this.expression===id));
  next.push(+this.focus);
  this.weights=this.weights.map((x,i)=>mix(x,next[i],1-Math.exp(-delta*7.4)));
  for(let i=0;i<3;i++){
   const speed=this.mode==='free'?21:14,ex=Math.exp(-speed*delta),v=this.velocity[i],e=this.position[i]-this.goal[i],z=v+speed*e;
   const a=this.goal[i]+(e+z*delta)*ex;
   this.position[i]=clamp(a,...bounds[i]);
   this.velocity[i]=a===this.position[i]?(v-speed*z*delta)*ex:0;
  }
  const [sleep,wave,happy,play,focus]=this.weights;
  return this.last=build({pos:this.position,vx:this.velocity[0],time:this.now,sleep,wave,happy,play,focus,look:this.look,grip:this.grip});
 }
}
function hands(ctx,frame){
 for(const s of S){
  ctx.save();ctx.translate(...frame.body.p['wrist'+s]);ctx.rotate(frame.body.a['hand'+s]*K.D);
  ctx.beginPath();ctx.rect(-64,.02,128,128);ctx.clip();H.draw(ctx,frame.pose[s]);ctx.restore();
 }
}
function cuff(ctx,frame,kit){
 if(frame.pose.look==='base')return;
 const {a,p}=frame.body;
 for(const s of S){
  const w=p['wrist'+s];
  ctx.save();ctx.translate(...w);
  ctx.beginPath();ctx.arc(0,0,15.34,0,Math.PI*2);ctx.fillStyle='#f9c7a9';ctx.fill();ctx.strokeStyle='#502d26';ctx.lineWidth=1;ctx.stroke();
  ctx.rotate(a['fore'+s]*K.D);
  const fore=kit[frame.pose.look]['fore'+s],ref=K.origin['wrist'+s];
  ctx.beginPath();ctx.rect(-22,-25,44,20);ctx.clip();ctx.translate(-ref[0],-ref[1]);ctx.drawImage(fore.image,...fore.rect);ctx.restore();
 }
}
function draw(ctx,frame,kit,opts={}){
 R.draw(ctx,frame.pose,kit,opts);
 cuff(ctx,frame,kit);
 const cat=host.IrisKitten;
 cat.draw(ctx,frame.companion,false);
 hands(ctx,frame);
 cat.draw(ctx,frame.companion,true);
}
host.IrisContact=Object.freeze({Player,draw,cuff,hands,modes,constrain,bounds,targets,socket,build,measure});
})(typeof window!=='undefined'?window:globalThis);
