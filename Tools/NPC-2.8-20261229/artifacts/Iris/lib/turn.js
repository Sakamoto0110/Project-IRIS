/* Iris / A09 • optional perspective study.
 * Every observed texel comes from the A09 head, ear plates and IrisFace.
 * The front-facing reference does not measure depth. The smooth shell and
 * camera below are working estimates for modest angles, not a recovered scan.
 */
(function(host) {
  'use strict';
  const left = 348, top = 16, width = 640, height = 624;
  const cx = 508, cy = 202, focal = 980, deg = Math.PI / 180;
  const step = 8, cols = width / step + 1, rows = height / step + 1;
  const clamp = (n, lo, hi) => Math.max(lo, Math.min(hi, n));
  const valid = n => Number.isFinite(n) ? n : 0;
  const mix = (x, y, w) => x + (y - x) * w;
  const cache = new WeakMap();
  const limits = Object.freeze({
    yaw: Object.freeze({min:-12,max:12,step:.5,default:0,label:'Virar o rosto'}),
    pitch: Object.freeze({min:-8,max:8,step:.5,default:0,label:'Olhar acima ou abaixo'})
  });
  function normalize(cfg={}) {
    cfg = cfg || {};
    return {
      yaw:clamp(valid(cfg.yaw),limits.yaw.min,limits.yaw.max),
      pitch:clamp(valid(cfg.pitch),limits.pitch.min,limits.pitch.max),
      earR:clamp(valid(cfg.earR),-28,18), earL:clamp(valid(cfg.earL),-18,28),
      face:cfg.face || {}, supportEars:cfg.supportEars===true
    };
  }
  function transition(a,b,t) {
    const k = clamp((t-a)/(b-a),0,1);
    return k*k*(3-2*k);
  }
  function local(x,y,w,h) {
    return Math.exp(-(x*x/(w*w)+y*y/(h*h)));
  }

  // Smooth depth patches for the cranium, cheeks, jaw, bridge, eye sockets,
  // raised brows, lip plane, front fringe and ear roots. A connected surface
  // avoids exposing an unobserved strip between the projected features.
  function inferredDepth(x,y) {
    const dx = x-509, side = Math.abs(dx), dy = y-218;
    const r2 = ((x-506)/112)**2 + ((y-193)/122)**2;
    const skull = Math.max(-13,83-r2*(50+16*r2));
    const cheek = 83 - (.0069 - .0021*local(dx,dy,94,32))*dx*dx - .0021*dy*dy - .0014*Math.max(0,y-258)**2;
    const faceWeight = transition(162,207,y)*(1-transition(.68,1.19,Math.hypot(dx/78,dy/95)));
    let z = mix(skull,cheek,faceWeight);
    z -= 1.15 * local(side-33.8,y-217,16,13);
    z += 1.76 * local(side-33.5,y-189,16,14);
    z += 7.55 * local(dx,y-242,13,19);
    z += 1.95 * local(dx,y-266,19,8);
    z += 7.65 * local(x-498,y-180,27,31);
    z += 3.1 * local(side-63,y-207,13,35);
    const ear = -2 + .31*(y-94) + .17*(88-side);
    return mix(z,ear,transition(44,79,side)*(1-transition(98,151,y)));
  }

  // The shell is fixed in the bind pose. At a zero turn, each depth sample
  // is unprojected onto its own A09 camera ray and returns to the same pixel.
  const depth = new Float64Array(cols*rows);
  for(let j=0;j<rows;j++) for(let i=0;i<cols;i++) {
    depth[j*cols+i] = inferredDepth(left+(i*step+.5)*.5,top+(j*step+.5)*.5);
  }
  function angles(q) {
    return {sy:Math.sin(q.yaw*deg),cy:Math.cos(q.yaw*deg),
      sp:Math.sin(q.pitch*deg),cp:Math.cos(q.pitch*deg)};
  }
  function project(point, cfg) {
    const [x,y] = point;
    const q = normalize(cfg);
    if(!q.yaw && !q.pitch) return [x,y];
    const {sy,cy:co,sp,cp} = angles(q);
    const Z = inferredDepth(x,y);
    const X = (x-cx)*(1-Z/focal), Y = (y-cy)*(1-Z/focal);
    const a = X*co + Z*sy, b = Z*co - X*sy;
    const scale = focal/(focal-(b*cp-Y*sp));
    return [cx+a*scale,cy+(Y*cp+b*sp)*scale];
  }
  const observed = {
    face:[509,203],eyeR:[475.52,217.3],eyeL:[542.91,217.16],
    browR:[469,188],browL:[546,187],nose:[509.4,244.1],
    mouth:[509.86,266.78],chin:[510,298],earR:[424,126],earL:[588,124]
  };
  function landmarks(cfg={}) {
    return Object.fromEntries(Object.entries(observed).map(([k,p])=>[k,project(p,cfg)]));
  }

  // Trace camera rays back into the rotated shell. A scalar Newton solve
  // intersects each ray with the original depth field. Bilinear interpolation
  // between solved rays is evaluated only across small screen-space cells.
  function cameraMap(map,q) {
    const {sy,cy:co,sp,cp} = angles(q);
    const U = map.u, V = map.v;
    for(let j=0;j<rows;j++) for(let i=0;i<cols;i++) {
      const p = j*cols+i;
      const X = left+(i*step+.5)*.5-cx, Y = top+(j*step+.5)*.5-cy;
      const ax = co*X - sy*sp*Y, bx = -sy*cp - ax/focal;
      const ay = cp*Y, by = -sp - ay/focal;
      const az = sy*X + co*sp*Y, bz = co*cp - az/focal;
      let t = (depth[p]-az)/bz;
      for(let iter=0;iter<5;iter++) {
        const z = az + bz*t;
        const k = 1/(1-z/focal);
        const u = (ax+bx*t)*k, v = (ay+by*t)*k;
        const gx = clamp((2*(cx+u-left)-.5)/step,0,cols-1.000001);
        const gy = clamp((2*(cy+v-top)-.5)/step,0,rows-1.000001);
        const m = (gy|0)*cols+(gx|0),fx = gx-(gx|0),fy = gy-(gy|0);
        const a = depth[m], b = depth[m+1], c = depth[m+cols], d = depth[m+cols+1];
        const topZ = mix(a,b,fx), lowZ = mix(c,d,fx);
        const residual = z-mix(topZ,lowZ,fy);
        if(Math.abs(residual)<.0008) break;
        const dX = mix(b-a,d-c,fy)*2/step;
        const dY = (lowZ-topZ)*2/step;
        const slope = bz-k*((bx+u*bz/focal)*dX+(by+v*bz/focal)*dY);
        t -= residual/Math.max(.2,slope);
      }
      const k = 1/(1-(az+bz*t)/focal);
      U[p] = 2*(cx-left+(ax+bx*t)*k)-.5;
      V[p] = 2*(cy-top+(ay+by*t)*k)-.5;
    }
    map.yaw=q.yaw;map.pitch=q.pitch;
  }

  // Straight-alpha interpolation is premultiplied at silhouette edges.
  // The common fully opaque case needs no divisions or temporary objects.
  function sample(map) {
    const {u:U,v:V,source,output,src32,dst32} = map;
    const dest=output.data;
    for(let y=0;y<height;y++){
      const fy=(y%step)/step, base=(y/step|0)*cols;
      let u=mix(U[base],U[base+cols],fy);
      let v=mix(V[base],V[base+cols],fy);
      let pos=y*width;
      for(let i=1;i<cols;i++){
        const m=base+i;
        const endU=mix(U[m],U[m+cols],fy), endV=mix(V[m],V[m+cols],fy);
        const du=(endU-u)/step,dv=(endV-v)/step;
        for(let j=0;j<step;j++,pos++,u+=du,v+=dv){
          const x=u|0, row=v|0;
          if(u<0 || x>=width-1 || v<0 || row>=height-1){
            dst32[pos]=0;
            continue;
          }
          const a=row*width+x,b=a+1,c=a+width,d=c+1;
          const p=src32[a],r=src32[b],s=src32[c],t=src32[d];
          if(!(p|r|s|t)){
            dst32[pos]=0;
            continue;
          }
          const fx=u-x,fy1=v-row;
          let aa=(1-fx)*(1-fy1),ab=fx*(1-fy1),ac=(1-fx)*fy1,ad=fx*fy1;
          const z=pos*4;
          if(((p&r&s&t)>>>24)===255)dest[z+3]=255;
          else {
            aa*=source[a*4+3];ab*=source[b*4+3];ac*=source[c*4+3];ad*=source[d*4+3];
            const alpha=aa+ab+ac+ad;
            if(alpha<.5){dst32[pos]=0;continue;}
            dest[z+3]=alpha;
            const inv=1/alpha;
            aa*=inv;ab*=inv;ac*=inv;ad*=inv;
          }
          const l=a*4,k=c*4;
          dest[z]=source[l]*aa+source[l+4]*ab+source[k]*ac+source[k+4]*ad;
          dest[z+1]=source[l+1]*aa+source[l+5]*ab+source[k+1]*ac+source[k+5]*ad;
          dest[z+2]=source[l+2]*aa+source[l+6]*ab+source[k+2]*ac+source[k+6]*ad;
        }
        u=endU;v=endV;
      }
    }
  }

  function surface(ctx) {
    let canvas;
    if(typeof OffscreenCanvas!=='undefined')canvas=new OffscreenCanvas(width,height);
    else if(typeof document!=='undefined'){
      canvas=document.createElement('canvas');
      canvas.width=width;canvas.height=height;
    }else canvas=new ctx.canvas.constructor(width,height);
    return canvas.getContext('2d',{willReadFrequently:true});
  }
  function allocate(c){
    const before=surface(c), after=surface(c);
    const output=after.createImageData(width,height);
    return {before,after,output,dst32:new Uint32Array(output.data.buffer),
      u:new Float32Array(cols*rows),v:new Float32Array(cols*rows)};
  }
  // Rear crown between the cut-out ear plates. The exposed portion varies
  // with ear articulation. This contour follows the two visible outer arcs.
  function crown(c) {
    c.save();
    const shade=c.createLinearGradient(0,88,0,169);
    shade.addColorStop(0,'#ac604a');
    shade.addColorStop(.36,'#9c5340');
    shade.addColorStop(1,'#753d33');
    c.beginPath();
    c.moveTo(409,172);
    c.bezierCurveTo(415,130,439,101,472,91);
    c.bezierCurveTo(498,86,538,84,559,98);
    c.bezierCurveTo(580,111,592,128,602,166);
    c.lineTo(525,194);
    c.closePath();
    c.fillStyle=shade;c.fill();
    c.lineWidth=.95;c.strokeStyle='#392225';c.stroke();
    c.beginPath();c.moveTo(417,151);
    c.bezierCurveTo(436,112,452,101,463,98);
    c.bezierCurveTo(448,105,433,117,417,151);
    c.moveTo(595,157);
    c.bezierCurveTo(580,117,559,102,548,98);
    c.bezierCurveTo(558,100,582,114,595,157);
    c.fillStyle='#532a26';c.fill();
    c.restore();
  }
  function sourceHead(ctx,q,reference,parts) {
    const amount=(q.yaw||q.pitch||q.supportEars)
      ? transition(0,.5,Math.max(Math.abs(q.earR),Math.abs(q.earL))) : 0;
    if(amount>0) {
      ctx.save();
      ctx.globalAlpha*=amount;
      crown(ctx);
      ctx.restore();
    }
    for(const key of ['earR','earL']) {
      const ear=parts[key];
      if(!ear)continue;
      ctx.save();
      ctx.translate(...ear.origin);
      ctx.rotate(q[key]*deg);
      ctx.translate(-ear.origin[0],-ear.origin[1]);
      ctx.drawImage(ear.image,...ear.rect);
      ctx.restore();
    }
    const front=parts.hairFace;
    if(amount===1) {
      // The crown behind the ear plates must be fully opaque when clipped.
      // Hide the two straight mask cuts, leaving the visible locks intact.
      ctx.save();
      ctx.beginPath();
      ctx.moveTo(380,115);
      ctx.lineTo(454,115);
      ctx.quadraticCurveTo(463,105,474.25,100.45);
      ctx.lineTo(467.55,93.45);
      ctx.lineTo(465,93.4);
      ctx.lineTo(465,76);
      ctx.lineTo(547,76);
      ctx.lineTo(547,92.3);
      ctx.lineTo(544.4,92.25);
      ctx.lineTo(538.7,101.15);
      ctx.quadraticCurveTo(552,104.4,565,116);
      ctx.lineTo(635,116);
      ctx.lineTo(635,310);
      ctx.lineTo(380,310);
      ctx.closePath();
      ctx.clip();
      ctx.drawImage(front.image,...front.rect);
      ctx.restore();
    } else ctx.drawImage(front.image,...front.rect);
    host.IrisFace.draw(ctx,q.face,reference);
  }
  // Optional extension of the flat top edge of the A09 neck shadow.
  // Undo local head roll, offset and breath relative to the torso. This
  // stays anchored to the shirt even when the projected jaw rises.
  function neck(c,cfg={}) {
    const roll=clamp(valid(cfg.head),-28,28)*deg;
    const offset=clamp(valid(cfg.nod),-6,11);
    const stretch=1+.011*clamp(valid(cfg.breath),-1,1);
    const lean=20*Math.sin(roll);
    c.save();
    c.translate(509,282);
    c.rotate(-roll);
    c.translate(0,-offset);
    c.scale(1,stretch);
    c.translate(-509,-282);
    c.beginPath();
    c.moveTo(482.45,282);
    c.bezierCurveTo(482.45,269,482.45+lean*.5,259,482.45+lean,247);
    c.quadraticCurveTo(508+lean,237,536.35+lean,247);
    c.bezierCurveTo(536.35+lean*.5,259,536.35,269,536.35,282);
    c.fillStyle='#df9e7c';c.fill();
    c.strokeStyle='#502e29';c.lineWidth=1.14;c.stroke();
    c.restore();
  }
  function draw(ctx,cfg,reference,parts) {
    const q=normalize(cfg);
    if(cfg?.supportNeck && (q.yaw||q.pitch||cfg.head||cfg.nod))neck(ctx,cfg);
    if(!q.yaw && !q.pitch){
      sourceHead(ctx,q,reference,parts);
      return;
    }
    let map=cache.get(parts);
    if(!map){
      map=allocate(ctx);
      cache.set(parts,map);
    }
    const state=host.IrisFace.resolve(q.face);
    const stamp=[q.earR,q.earL,...Object.values(state)].join('/');
    const textureChanged=map.stamp!==stamp || map.reference!==reference;
    const viewChanged=map.yaw!==q.yaw || map.pitch!==q.pitch;
    if(textureChanged){
      const c=map.before;
      c.setTransform(1,0,0,1,0,0);
      c.clearRect(0,0,width,height);
      c.setTransform(2,0,0,2,-2*left,-2*top);
      sourceHead(c,q,reference,parts);
      map.source=c.getImageData(0,0,width,height).data;
      map.src32=new Uint32Array(map.source.buffer);
      map.stamp=stamp;
      map.reference=reference;
    }
    if(viewChanged)cameraMap(map,q);
    if(viewChanged||textureChanged){
      sample(map);
      map.after.putImageData(map.output,0,0);
    }
    ctx.drawImage(map.after.canvas,left,top,width*.5,height*.5);
  }
  host.IrisTurn=Object.freeze({draw,crown,neck,normalize,project,landmarks,limits});
})(typeof window!=='undefined'?window:globalThis);
