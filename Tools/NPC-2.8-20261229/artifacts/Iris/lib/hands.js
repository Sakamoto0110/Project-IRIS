/* Iris · local hand rig. The origin is the wrist. +Y points down the palm.
   One unit is one pixel in the original A09 illustration. No assets required. */
(function (global) {
  'use strict';

  // Curl order is anatomical: thumb, index, middle, ring, little.
  // The last two numbers set the spread and the turn toward a side view.
  const poses = {
    relaxed: ['Relaxada',    [.30, .24, .29, .34, .40], .09, .83],
    open:    ['Aberta',      [.00, .00, .02, .04, .06], .95, .00],
    fist:    ['Fechada',     [.99, .98, 1, 1, .98],     .08, .10],
    point:   ['Apontar',     [.75, .00, .98, 1, .96],   .20, .18],
    peace:   ['Paz e amor',  [.94, .00, .00, 1, .98],   .93, .03],
    wave:    ['Acenar',      [.12, .06, .03, .07, .13], .36, .00],
    pinch:   ['Pinça',       [.48, .47, .61, .68, .76], .10, .70],
    thumb:   ['Joinha',      [.00, .98, 1, 1, .98],     .98, .15],
    ok:      ['Tudo bem',    [.44, .51, .03, .05, .10], .73, .16],
    call:    ['Me liga',     [.00, .99, 1, 1, .00],     .97, .00],
    horns:   ['Rock',        [.92, .00, 1, 1, .00],     .77, .00],
    paw:     ['Patinha',     [.56, .61, .65, .66, .69], .62, .22]
  };
  const presets = Object.freeze(Object.entries(poses).map(([id, [label]]) =>
    Object.freeze({id, label})));
  const validId = id => Object.prototype.hasOwnProperty.call(poses, id) ? id : 'relaxed';
  const defaultCurls = id => poses[validId(id)][1].slice();
  const clamp = x => Math.min(1, Math.max(0, x));
  const number = (x, fallback) => Number.isFinite(x) ? clamp(x) : fallback;
  const lerp = (a,b,t) => a + (b-a)*t;
  const ease = (a,b,x) => { const t = clamp((x-a)/(b-a)); return t*t*(3-2*t); };
  const rad = Math.PI / 180;
  function resolve(cfg = {}) {
    if (typeof cfg === 'string') cfg = {preset:cfg};
    const preset = validId(cfg.preset);
    const [,defaults,spread,turn] = poses[preset];
    const fingers = defaults.map((f,i) => number(cfg.fingers?.[i], number(cfg.curl, f)));
    const palm = cfg.palm === true;
    return {preset, fingers, palm, side:cfg.side === 'L' ? 'L' : 'R',
      spread:number(cfg.spread, spread), turn:number(cfg.turn,turn)};
  }

  const ink = '#4e2b24', shade = '#da9977', shadeDeep = '#c5886d';
  const base = '#f9c7a9', crease = '#b0755c';
  const edge = .93;
  function paint(ctx, path, fill, line, width = edge) {
    if (typeof path === 'string') path = new Path2D(path);
    if (fill) { ctx.fillStyle = fill; ctx.fill(path); }
    if (line) { ctx.strokeStyle = line; ctx.lineWidth = width; ctx.stroke(path); }
  }
  function fade(ctx, amount, callback) {
    if (amount <= 0) return;
    const was = ctx.globalAlpha;
    ctx.globalAlpha *= clamp(amount);
    callback();
    ctx.globalAlpha = was;
  }

  // The projected centre line stores the joint radii. Phalanges rotate around
  // local axes before the whole hand is turned around its long axis.
  const node = (x,y,r) => ({x,y,r});
  const distance = (a,b) => Math.hypot(b.x-a.x,b.y-a.y);
  const mixNode = (a,b,t) => node(lerp(a.x,b.x,t),lerp(a.y,b.y,t),lerp(a.r,b.r,t));
  function local(ctx, a, b, scale, callback) {
    ctx.save();
    ctx.translate(b.x, b.y);
    ctx.rotate(-Math.atan2(b.x-a.x,b.y-a.y));
    ctx.scale(scale, scale);
    callback();
    ctx.restore();
  }
  const bones = [
    // Centre, base Y, phalanx lengths, radius at base, angle when spread.
    [17.2, 58, 21.5, 14.8, 10.1, 6.25,  16.2],
    [ 5.3, 60, 23.2, 16.4, 10.9, 6.30,   3.0],
    [-6.3, 59, 21.4, 14.6,  9.9, 5.90, -10.4],
    [-16.7,54, 17.4, 11.4,  8.0, 5.24, -26.8]
  ];
  function joints(state, i) {
    const {preset, fingers, spread, turn} = state;
    const [x0, y0, l1,l2,l3,r,fan] = bones[i];
    const curl = fingers[i+1];
    const isPinch = preset === 'pinch' || preset === 'ok';
    const touch = isPinch && i === 0 ? ease(0,.46,curl)*ease(.95,.59,curl) : 0;
    const fanAngle = preset === 'peace' && i === 1 ? -12 : fan;
    let splay = lerp((i-1)*.5, fanAngle, spread) * (1-ease(.25,.92,curl));
    if (preset === 'peace' && i === 0) splay += 2;
    splay = lerp(splay, preset === 'ok' ? 27 : 5, touch);
    const a = splay*rad;
    const ca = Math.cos(a), sa = Math.sin(a);
    const forward = Math.sqrt(1-Math.min(.89,turn)**2);
    const f = 1 - .045*turn;
    const root = node(x0*forward - 6.5*turn, y0 + (1-i)*turn*1.5, r*f);
    const p = [root];
    let y=0, z=0;
    const mcp = 68 * Math.pow(curl,1.34);
    const pip = 109 * Math.pow(curl,.92);
    const dip = 68 * curl;
    const lengths = [l1,l2,l3];
    const angles = [mcp,mcp+pip,mcp+pip+dip];
    for (let j=0; j<3; j++) {
      const bend = angles[j]*rad;
      y += lengths[j]*Math.cos(bend);
      z += lengths[j]*Math.sin(bend);
      const x = root.x + sa*y*forward + turn*(z - (j?0:3.9)*(1-ease(.24,.62,curl)));
      p.push(node(x, root.y+ca*y, root.r*[.93,.8,.65][j]));
    }
    if (touch) {
      const target = preset === 'ok'
        ? [node(25,77,5.65),node(35,80,4.95),node(42,73,4.18)]
        : [node(14,76,5.05),node(24,82,4.48),node(33,79,3.8)];
      target.forEach((t,j) => p[j+1] = mixNode(p[j+1],t,touch));
    }
    return {p, curl, angles, i, touch};
  }

  // Use a bisector at each joint and soften the corners while keeping a
  // visible, planar knuckle. A vertical base tangent joins the wrist cleanly.
  function profile(points, side, baseTangent=false) {
    return points.map((p,i) => {
      if (baseTangent && i===0 && p.web) return p.web[side<0 ? 0 : 1];
      const a=points[Math.max(0,i-1)], b=points[Math.min(points.length-1,i+1)];
      const la=distance(p,a)||1, lb=distance(b,p)||1;
      let dx=(p.x-a.x)/la+(b.x-p.x)/lb;
      let dy=(p.y-a.y)/la+(b.y-p.y)/lb;
      let mag=Math.hypot(dx,dy)||1;
      const miter = i===0 || i===points.length-1 ? 1 : Math.min(1.25,2/mag);
      if (i===0 && baseTangent) { dx=0; dy=1; mag=1; }
      return node(p.x+side*p.r*dy/mag*miter,p.y-side*p.r*dx/mag*miter,p.r);
    });
  }
  function trace(ctx, points, fullCap, fill, line, width = edge, closeRoot = false, thumb = false) {
    const vertical = !thumb && !closeRoot;
    const l = profile(points,-1,vertical), r = profile(points,1,vertical);
    const a = points.at(-2), b = points.at(-1);
    const d = distance(a,b) || 1;
    const dx=(b.x-a.x)/d, dy=(b.y-a.y)/d;
    const cap = b.r*(fullCap ? 1.16 : .85);
    const path = new Path2D();
    path.moveTo(l[0].x,l[0].y);
    function contour(q) {
      let t=q[0];
      for (let j=1; j<q.length; j++) {
        const u=q[j-1], v=q[j];
        const len=distance(u,v)||1;
        const stop=j===q.length-1 ? v : mixNode(v,u,Math.min(.36,3.6/len));
        const bow=Math.min(.62,len*.039);
        const mx=(v.y-u.y)/len*bow, my=(u.x-v.x)/len*bow;
        path.bezierCurveTo(lerp(t.x,stop.x,.31)+mx,lerp(t.y,stop.y,.31)+my,
          lerp(t.x,stop.x,.78)+mx*.52,lerp(t.y,stop.y,.78)+my*.52,stop.x,stop.y);
        if (j<q.length-1) {
          t=mixNode(v,q[j+1],Math.min(.36,3.6/(distance(v,q[j+1])||1)));
          path.quadraticCurveTo(v.x,v.y,t.x,t.y);
        }
      }
    }
    contour(l);
    const lp=l.at(-1), rp=r.at(-1);
    const endX=b.x+dx*cap, endY=b.y+dy*cap;
    path.bezierCurveTo(lp.x+dx*cap*.71, lp.y+dy*cap*.71,
      endX-dy*b.r*.49, endY+dx*b.r*.49, endX,endY);
    path.bezierCurveTo(endX+dy*b.r*.63, endY-dx*b.r*.63,
      rp.x+dx*cap*.5, rp.y+dy*cap*.5, rp.x,rp.y);
    contour(r.slice().reverse());
    if (closeRoot) {
      const c=points[0], v=points[1], h=distance(c,v)||1;
      const k=1.08*c.r/h;
      path.bezierCurveTo(r[0].x+(c.x-v.x)*k,r[0].y+(c.y-v.y)*k,
        l[0].x+(c.x-v.x)*k,l[0].y+(c.y-v.y)*k,l[0].x,l[0].y);
    }
    paint(ctx,path,fill);
    if (line) paint(ctx,path,null,line,width);
    return {path,l,r};
  }
  function nail(ctx, a, b, strength, thumb = false) {
    fade(ctx, strength, () => local(ctx,a,b,b.r/4, () => {
      ctx.scale(thumb ? .92 : 1, Math.min(1,distance(a,b)/8.2));
      paint(ctx,'M-2.8 -3.8 Q-2.6 -6 .2 -6 Q2.8 -6 2.9 -3.6 L2.7 1.4 Q2.4 3 .3 3.2 Q-2.2 3 -2.65 1.8 Z',
        '#f5baa2', '#af7461', .52);
      paint(ctx,'M-2.6 .65 Q.3 1.75 2.6 .6 L2.3 1.6 Q.2 3.75 -2.35 1.7 Z', '#ffe4cd');
      paint(ctx,'M-1.95 -3.5 Q-.85 -5.5 -.6 -3.9 L-1.45 -.6 Z', '#ffebd7');
    }));
  }
  function digit(ctx, finger, state, foldedPart) {
    const {p, angles, curl, touch} = finger;
    // At the silhouette a folded phalanx changes depth ordering. Draw the
    // returning section behind the palm on the dorsum, in front on the palm.
    let split = 3;
    if (touch < .5 && (!state.palm || state.turn<.5 || curl>.56)) {
      if (p[2].y < p[1].y) split = 1;
      else if (p[3].y < p[2].y) split = 2;
    }
    if (foldedPart && split === 3) return;
    let pts = foldedPart ? p.slice(split) : p.slice(0,split+1);
    pts = pts.filter((v,j) => !j || distance(v,pts[j-1]) > 2.1);
    if (pts.length < 2) return;
    const b = pts.at(-1), a = pts.at(-2);
    const hidden = foldedPart && !state.palm;
    const curled = ease(.30,.79,curl);
    const shadowed = hidden || state.turn > .57 && finger.i >= 1 && !state.palm;
    const isTip = b===p[3];
    const color = ctx.createLinearGradient(pts[0].x,pts[0].y, b.x,b.y);
    color.addColorStop(0,hidden ? shadeDeep : base);
    color.addColorStop(.23,shadowed ? '#e4a382' : foldedPart ? '#f7bb9c' : base);
    color.addColorStop(1,shadowed ? '#d69477' : foldedPart ? '#f9c39c' : '#f9c3a3');
    const {path,l,r} = trace(ctx,pts,isTip,color,hidden?ink:null,edge,foldedPart);
    if (hidden) return;
    ctx.save();
    ctx.clip(path);
    // A warm cel shadow along the edge closest to the neighbouring digit.
    const shadow = new Path2D();
    const side = foldedPart ? l : r;
    side.forEach((v,i) => i ? shadow.lineTo(v.x,v.y) : shadow.moveTo(v.x,v.y));
    shadow.quadraticCurveTo(b.x+.5*b.r,b.y+.7*b.r,b.x,b.y+.94*b.r);
    for (let i=side.length-1; i>=0; i--) {
      const f=i===0 ? (finger.i===0 ? .72 : .99) : i===side.length-1 ? .88 : .68;
      shadow.lineTo(lerp(pts[i].x,side[i].x,f),lerp(pts[i].y,side[i].y,f));
    }
    shadow.closePath();
    paint(ctx,shadow,shadowed ? shadeDeep : shade);
    if (!foldedPart && !shadowed && !state.palm) {
      fade(ctx,curled, () => local(ctx,a,b,b.r/5, () => {
        paint(ctx, 'M-6 -.15 Q-1 3.35 2.7 .2 L5.9 -4 L5.8 6.5 L-6 6.5', '#e1a17e');
      }));
      fade(ctx,1-curled, () => local(ctx,pts[0],pts[1],pts[1].r/5, () => {
        paint(ctx, 'M-3.4 -3 Q-2.9 -5.6 -.2 -4 Q-2.4 -4.5 -3.4 -3', '#fff0db');
      }));
    }
    ctx.restore();
    paint(ctx,path,null,ink,edge);
    if (isTip && !shadowed) {
      const front = state.palm ? ease(96,144,angles[2]) : 1-ease(34,78,angles[2]);
      const visible = lerp(front, state.palm ? 0 : .6, touch);
      nail(ctx,a,b,visible*(1-.94*state.turn));
    }
    // Stylised tapered crease marks, deliberately sparse at source scale.
    if (state.palm && !foldedPart) {
      for (let j=1; j<pts.length-1; j++) {
        local(ctx,pts[j-1],pts[j],pts[j].r/5, () => {
          paint(ctx, 'M-3 -1 Q-.5 .3 2.6 -.85 Q.1 1.25 -3 -1', crease);
        });
      }
    }
    if (!state.palm && !foldedPart && split<3) {
      fade(ctx,curled, () => local(ctx,a,b,b.r/5, () => {
        paint(ctx,'M-4 .7 Q-2.55 -1.65 .65 -1 Q-2 -1 -4 .7', crease);
        paint(ctx,'M-3.1 -1.6 Q-2 -4.2 1 -3.7 Q-1.7 -3 -3.1 -1.6', '#ffe4c9');
      }));
    }
  }

  function handBase(ctx, state, digits) {
    const [i,m,r,p] = digits.map(v=>v.p[0]);
    const xL = p.x-p.r, xR = i.x+i.r;
    const u = state.turn;
    const k = 1.8 + u*1.75;
    const shape = new Path2D();
    shape.moveTo(-14.5,-3);
    shape.bezierCurveTo(-14.35,15,xL+.4,25,xL,p.y+.4);
    for (const digit of [p,r,m,i]) {
      shape.lineTo(digit.x,digit.y+5);
      shape.lineTo(digit.web[1].x, digit.web[1].y+.65);
    }
    shape.bezierCurveTo(xR-1.1,44,22-4*u,27,15.6,12);
    shape.quadraticCurveTo(14.25,6,14.5,-3);
    const light = ctx.createLinearGradient(-13,1,6,49);
    light.addColorStop(0,'#f9c8ac');
    light.addColorStop(1,base);
    paint(ctx,shape,light);
    const silhouette = new Path2D();
    silhouette.moveTo(-14.5,-3);
    silhouette.bezierCurveTo(-14.35,15,xL+.4,25,xL,p.y+.4);
    silhouette.moveTo(xR,i.y+.7);
    silhouette.bezierCurveTo(xR-1.1,44,22-4*u,27,15.6,12);
    silhouette.quadraticCurveTo(14.25,6,14.5,-3);

    ctx.save();
    ctx.clip(shape);
    paint(ctx,`M14.6 -3 L30 -3 L30 63 L${xR-k} 63 Q${xR-1} 48 16 30 Q11 15 14.6 -3`,shade);
    paint(ctx,`M${xL-.2} ${p.y+3} L${xL-.2} 25 Q${xL+.2} 43 ${xL+1.7} ${p.y+3}`, '#ffe0bf');
    ctx.restore();
    paint(ctx,silhouette,null,ink);
    if (state.palm) {
      paint(ctx,`M${xL+3} 40 Q${-6-u*5} 49 ${xR-8} 42 Q${-5-u*5} 51 ${xL+3} 40`, '#c08265');
      paint(ctx,`M${xL+9} 37 Q${xR-9} 40 ${xR-6} 51 Q${xR-10} 41 ${xL+9} 37`, '#dc9674');
      paint(ctx,'M-9 10 Q-3 12 3 9 Q-2 12.9 -9 10', '#db9679');
    } else {
      for (const digit of digits.slice(0,3)) {
        const {x,y,r} = digit.p[0];
        const amount = .3 + .7*ease(.2,.75,digit.curl);
        fade(ctx,amount, () => {
          paint(ctx,`M${x-3} ${y-5} q1 -4 5 -3 q-3 0 -5 3`, '#fff0d9');
          paint(ctx,`M${x+r*.53} ${y-6} q1.6 2 1 5 q-.6 -4 -1 -5`, '#d39375');
        });
      }
    }
  }
  function thumbNodes(state) {
    const {fingers,preset,turn,spread} = state;
    const curl=fingers[0];
    const wide = preset==='thumb' || preset==='call';
    const pinch = preset==='pinch' || preset==='ok';
    const open = [
      node(wide?19:16,wide?26:23,10.75),
      node(lerp(25,37,spread),lerp(48,wide ? 26 : 40,spread),7.1),
      node(lerp(27,wide ? 58 : 51,spread),lerp(67,wide ? 25 : 53,spread),5.6)
    ];
    const rest = [node(16,25,10.4),node(24,51,7.15),node(22,71,5.55)];
    const shut = [node(17.8,29,10.2),node(14,48,7.7),node(-5,54,5.95)];
    const thumb = open.map((v,i) => curl < .33 ? mixNode(v,rest[i],curl/.33) :
      mixNode(rest[i],shut[i],(curl-.33)/.67));
    const side = turn * ease(.8,.35,curl);
    const sideView = [node(10,35,9.65),node(15,60,7.3),node(14,82,5.4)];
    const contact = preset==='pinch'
      ? [node(13,29,10),node(27,52,7.3),node(33,70,5.7)]
      : [node(18,27,10),node(36,45,7.1),node(42,64,5.6)];
    return thumb.map((v,i) => {
      const turned = mixNode(v,sideView[i],side);
      const weight = pinch ? ease(.05,.44,curl)*ease(.94,.5,curl) : 0;
      return mixNode(turned,contact[i],weight);
    });
  }

  function drawThumb(ctx, state, nodes, behind) {
    const [a,b,c] = nodes;
    const f = state.fingers[0];
    const folded = ease(.37,.92,f);
    const {path,r,l} = trace(ctx,nodes,true,behind ? '#efb18d' : base,null,edge,false,true);
    ctx.save();
    ctx.clip(path);
    const shadePath = new Path2D();
    shadePath.moveTo(l[0].x,l[0].y);
    shadePath.quadraticCurveTo(b.x-1,b.y, l[2].x,l[2].y);
    shadePath.lineTo(l[1].x,l[1].y);
    shadePath.lineTo(l[0].x,l[0].y);
    paint(ctx,shadePath, behind ? shadeDeep : shade);
    ctx.restore();
    {
      const join = new Path2D();
      join.moveTo(14.48,2);
      const h=r[0], v=r[1];
      join.bezierCurveTo(14.1,10,h.x+(h.x-v.x)*.2,h.y-(v.y-h.y)*.2,h.x,h.y);
      const outline=new Path2D(join);
      join.lineTo(h.x-.05,h.y+.65);
      join.lineTo(lerp(h.x,v.x,.13)-.95,lerp(h.y,v.y,.13)+.2);
      join.lineTo(lerp(l[0].x,l[1].x,.13)+1,lerp(l[0].y,l[1].y,.13));
      join.lineTo(l[0].x+1,l[0].y+1.8);
      join.lineTo(5,17);
      const color=behind ? '#efb18d' : base;
      paint(ctx,join,color);
      paint(ctx,path,null,ink);
      paint(ctx,outline,null,ink);
      if (state.palm) {
        paint(ctx,`M${l[0].x} ${l[0].y} Q${l[0].x-4} 19 -2 14 Q${l[0].x-1} 20 ${l[0].x} ${l[0].y}`, '#c9896b');
      }
    }
    const visible = state.palm ? folded : (1-folded)*.93;
    nail(ctx,b,c,visible,true);
  }

  function draw(ctx, cfg = {}) {
    const state = resolve(cfg);
    ctx.save();
    try {
      if ((state.side === 'L') !== state.palm) ctx.scale(-1,1);
      ctx.lineCap='round';
      ctx.lineJoin='round';
      const digits = bones.map((_,i) => joints(state,i));
      for (let j=0; j<digits.length; j++) {
        const root=digits[j].p[0];
        root.web=[-1,1].map(side => {
          const n=digits[j-side]?.p[0];
          const out=node(root.x+root.r*side,root.y,root.r);
          if (!n) return out;
          const seam=(root.x+root.r*side+n.x-n.r*side)*.5;
          const web=node(seam,Math.max(root.y,n.y)+1.3,root.r);
          return mixNode(web,out,ease(.18,.86,state.turn)*.78);
        });
      }
      const thumb = thumbNodes(state);
      const behind = state.palm ? 0 : ease(.23,.428,state.fingers[0]) * ease(.67,.45,state.turn);
      if (behind>0) drawThumb(ctx,state,thumb,true);
      if (!state.palm) for (const d of digits) digit(ctx,d,state,true);
      handBase(ctx,state,digits);
      for (let i=digits.length-1; i>=0; i--) {
        digit(ctx,digits[i],state,false);
        if (state.palm) digit(ctx,digits[i],state,true);
      }
      fade(ctx,1-behind,() => drawThumb(ctx,state,thumb,false));
    } finally { ctx.restore(); }
  }
  global.IrisHands = Object.freeze({draw, presets, resolve, defaultCurls});
})(window);
