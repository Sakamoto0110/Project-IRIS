/* Pin-aware posing. The target is defined in the A09 stage coordinate system.
   Projection residuals remain visible in the UI, including unreachable pins. */
(function(host){
 'use strict';
 const K=host.IrisBones;
 const labels={wristR:'Punho D',wristL:'Punho E',ankleR:'Pé D',ankleL:'Pé E'};
 const ids=Object.keys(labels);
 function sanitize(input){
  const out={};
  if(!input||typeof input!=='object')return out;
  for(const id of ids){
    const pin=input[id];if(!pin?.point||!Array.isArray(pin.point)||pin.point.length!==2||!pin.point.every(Number.isFinite))continue;
    out[id]={point:pin.point.map(v=>K.clamp(v,-2500,3500)),angle:Number.isFinite(pin.angle)?K.clamp(pin.angle,-720,720):0,pole:pin.pole<0?-1:1};
  }
  return out;
 }
 function make(body,id){
  const g=K.forward(body),end=(id.startsWith('wrist')?'hand':'foot')+id.slice(-1);
  // The nearly straight reference has a small inward bend at both knees.
  // Choose outward pole directions for newly pinned straight legs so the
  // first squat does not cross the shins. Preserve deliberate posed bends.
  const neutralLeg=id.startsWith('ankle')&&Math.abs(g.q['knee'+id.slice(-1)])<.01;
  const pole=neutralLeg?(id.endsWith('R')?-1:1):K.solve(body,id,g.p[id]).pole;
  return {point:[...g.p[id]],angle:g.a[end],pole};
 }
 function apply(body,targets={}){
  const data=K.normalize(body),errors={};
  for(const id of ids){
   const pin=targets[id];if(!pin)continue;
   const res=K.solve(data,id,pin.point,pin.pole);Object.assign(data,res.values);
   const g=K.forward(data),last=id.startsWith('wrist')?'hand':'foot',key=last+id.slice(-1);
   const d=K.wrap(pin.angle-g.a[key]+data[key]);
   data[key]=K.clamp(d,K.limits[key].min,K.limits[key].max);
   errors[id]={position:res.error,rotation:Math.abs(K.wrap(d-data[key])),clipped:res.clipped};
  }
  return {body:data,errors};
 }
 function mix(a,b,t){
  const pins={};
  for(const id of ids)if(a?.[id]&&b?.[id]){
    const u=a[id],v=b[id];pins[id]={point:u.point.map((k,i)=>k+(v.point[i]-k)*t),angle:u.angle+K.wrap(v.angle-u.angle)*t,pole:t<.5?u.pole:v.pole};
  }
  return pins;
 }
 host.IrisAnchors=Object.freeze({labels,ids,sanitize,make,apply,mix});
})(typeof window!=='undefined'?window:globalThis);
