// P11/P12 clothing decomposition in the original A09 bind pose.
// The supplied alpha masters are read-only. The marks between adjacent garments
// are separated along their local ink contours rather than by a color key.
'use strict';
const {fs,path,root,canvas,Path2D,loadImage,source,destination,baseAtlas,garments}=require('./lib.cjs');
const {trim}=require('./components.cjs');
const clamp=(v,lo=0,hi=1)=>Math.max(lo,Math.min(hi,v));
const lerp=(a,b,t)=>a+(b-a)*t;
function interp(knots,v){
  if(!knots||v<knots[0][0]||v>knots.at(-1)[0])return null;
  let lo=0,hi=knots.length-1;
  while(hi>lo+1){let m=(hi+lo)>>1;if(knots[m][0]>v)hi=m;else lo=m;}
  const [x,y]=knots[lo],[u,w]=knots[hi];
  return lerp(y,w,(v-x)/(u-x));
}
function shape(c,p,color,stroke,width=1){
  const d=new Path2D(p);
  if(color){c.fillStyle=color;c.fill(d);}
  if(stroke){c.strokeStyle=stroke;c.lineWidth=width;c.stroke(d);}
}
function ellipse(c,x,y,rx,ry,color,stroke){
  c.beginPath();c.ellipse(x,y,rx,ry,0,0,Math.PI*2);c.fillStyle=color;c.fill();
  if(stroke){c.strokeStyle=stroke;c.lineWidth=.88;c.stroke();}
}
function clipped(c,mask,fn){
  if(!mask){fn();return;}
  c.save();c.clip(new Path2D(mask));fn();c.restore();
}
function rectContext([x,y,w,h]){
  const c=canvas(w*2,h*2);
  c.setTransform(2,0,0,2,-x*2,-y*2);c.lineJoin='round';c.lineCap='round';
  return c;
}
// Snap nearby estimates to the center of an ink stroke. An alpha discontinuity
// on the outside of the source artwork already has its own antialiasing.
function trace(input,knots,v,vertical=false){
  const guess=interp(knots,v);
  if(guess===null)return null;
  const sample=u=>vertical?input.luma(v,u):input.luma(u,v);
  let best=Infinity,x=guess;
  for(let n=Math.round(guess*2)-7;n<=Math.round(guess*2)+7;n++){
    const u=n/2+.25,score=sample(u)+Math.abs(guess-u)*6;
    if(score<best){best=score;x=u;}
  }
  if(best>98)return guess;
  const a=sample(x-.5),b=sample(x),d=sample(x+.5);
  const curvature=a+d-2*b;
  return curvature<=0?x:x+clamp((a-d)*.25/curvature,-.23,.23);
}
function separate(input,rect,{left,right,top,bottom,mask}={}){
  const [x,y,w,h]=rect,c=rectContext(rect);
  clipped(c,mask,()=>c.drawImage(input.image,0,0,1024,1536));
  c.resetTransform();
  if(left||right||top||bottom){
    const image=c.getImageData(0,0,w*2,h*2),data=image.data;
    const columns=Array.from({length:w*2},(_,u)=>[trace(input,top,x+u*.5+.25,true),trace(input,bottom,x+u*.5+.25,true)]);
    for(let j=0;j<h*2;j++){
      const v=y+j*.5+.25;
      const lo=trace(input,left,v),hi=trace(input,right,v);
      for(let i=0;i<w*2;i++){
        const k=(j*w*2+i)*4+3;
        if(data[k]===0)continue;
        const u=x+i*.5+.25,[a,b]=columns[i];
        const d=Math.min(lo===null?Infinity:u-lo,hi===null?Infinity:hi-u,a===null?Infinity:v-a,b===null?Infinity:b-v);
        if(d<-.29)data[k]=Math.round(data[k]*clamp(1+(d+.29)*2));
      }
    }
    c.putImageData(image,0,0);
  }
  return c.canvas;
}
function kept(c,texture,[x,y,w,h],mask){
  clipped(c,mask,()=>c.drawImage(texture,x,y,w,h));
}
// Round the terminal half of a limb at the joint. Together, the two
// overlapping halves remain a bearing when the distal section turns.
function bearing(c,rect,x,y,r,lower,under,paint){
  const [u,v,w,h]=rect;
  const end=lower?v:v+h;
  c.save();
  c.beginPath();
  c.moveTo(u,end);c.lineTo(u,y);c.lineTo(x-r,y);
  c.arc(x,y,r,Math.PI,lower?0:2*Math.PI,lower);
  c.lineTo(u+w,y);c.lineTo(u+w,end);c.closePath();c.clip();
  paint();
  c.restore();
  if(under){
    c.save();
    c.globalCompositeOperation='source-atop';
    c.beginPath();c.arc(x,y,r-.43,Math.PI,lower?0:2*Math.PI,lower);
    c.strokeStyle='#232536';c.lineWidth=1.04;c.stroke();
    c.restore();
  }
}

const seams={
  sage:{
    chestRight:[[416,413],[423,412],[434,408.5],[449,407],[468,410],[480,416],[484,418],[495,420],[510,422],[527,426],[536,428],[541,427],[547,424.5],[554,427],[560,428.5],[565,425],[572,419],[580,419.5],[588,420],[600,413],[620,402],[638,392],[646,389],[656,391],[671,388],[683,386]],
    chestLeft:[[416,601],[432,605],[446,606],[465,603],[482,595.5],[495,593],[511,590.5],[539,583],[552,584.5],[563,582],[571,589],[585,588],[600,595.5],[620,606],[641,616],[649,618],[659,616],[683,620]],
    shirtHem:[[386,683],[397,687],[420,692],[454,696.5],[500,699],[542,698.2],[573,695],[599,691],[621,684]],
    sleeveRight:[[350,403],[382,409],[394,413],[407,413],[420,412.5],[438,407.5],[455,407],[468,410],[480,416],[486,418],[501,417.5],[510,416.5],[531,413],[550,409.6],[564,410],[580,407],[600,402.5],[620,398.5],[640,390.5],[650,389],[671,382.5],[691,377],[700,374.5],[716,376],[726,369.5],[743,366.5],[760,367]],
    sleeveLeft:[[350,610],[383,602],[404,601],[420,601],[438,605],[452,605.5],[468,602],[480,596.5],[490,593.6],[504,592],[515,593],[535,596],[553,598.5],[564,597.5],[580,602],[600,604],[620,607],[640,616],[650,618],[665,621],[680,626],[700,631],[718,630],[728,638],[742,639],[760,639]],
    cuffRight:[[330,758],[340,758],[351,758],[361,759.5],[368,761]],
    cuffLeft:[[637,762],[646,760],[658,759],[668,759],[676,762]],
    cuffOuterLeft:[[688,670],[697,670.5],[707,676.3],[713,677.5],[720,674],[725,672],[730,672],[744,672.5],[755,673.5],[764,673]],
    denimRight:[[682,388],[690,386.5],[700,383.5],[720,379.5],[743,375.5],[765,373.5],[800,375],[855,381.8],[887,388],[903,391]],
    denimLeft:[[682,618],[700,623],[720,627.5],[743,631],[767,632.5],[793,632],[850,625.5],[885,620.5],[902,616.5]],
    ankleRight:[[392,1331],[396,1332],[405,1336],[415,1337.5],[425,1336.3],[433,1334],[440,1330]],
    ankleLeft:[[560,1330],[565,1333],[575,1336.5],[585,1338],[595,1336],[602,1334],[609,1331]]
  },
  pajamas:{
    chestRight:[[413,407],[425,408],[439,405],[452,405],[468,407.5],[480,411],[495,416],[503,419.5],[510,421],[540,426],[553,427],[562,422],[571,419.5],[580,422],[598,415],[620,404],[640,394.5],[656,388.5],[670,383.5],[680,381],[690,378],[700,376],[709,374],[722,372]],
    chestLeft:[[413,603],[420,605],[438,608.5],[452,608.6],[468,606],[480,602],[495,596.5],[506,592.2],[528,588],[553,583],[565,588],[580,587],[600,595],[620,604],[640,612.5],[656,618],[670,622],[680,625],[690,627.5],[700,629.5],[709,631.5],[722,634]],
    shirtHem:[[371,720],[379,724],[395,730],[412,734.5],[440,737.5],[480,740],[511,741.5],[552,740],[587,737],[610,732.3],[634,721.5]],
    sleeveRight:[[347,387],[359,389.5],[370,391.5],[380,394],[400,400],[416,405.8],[420,407],[425,408],[438,405.5],[452,405],[468,407.5],[480,411],[495,416],[504,419],[510,418],[540,413.5],[553,411.5],[570,409],[580,407.5],[600,404],[620,399],[640,394.5],[656,388.5],[670,383.5],[680,380.5],[690,378],[700,376],[709,374],[720,372],[727,376.5],[739,375.5],[750,374.5],[765,372.5],[775,370.3]],
    sleeveLeft:[[347,627],[359,623.8],[370,619.5],[380,616.5],[400,610.5],[420,605],[438,608.5],[452,608.5],[468,606],[480,602],[495,596.5],[506,592],[520,593],[538,595],[552,596.5],[570,598.5],[580,599],[600,602.5],[620,608],[640,612.5],[656,618],[670,622],[680,625],[690,627.5],[700,629.5],[709,631.5],[721,633.5],[726,630],[739,630.5],[750,632],[769,632.5],[776,633]],
    cuffRight:[[313,762],[323,763],[333,764],[345,766],[356,768.6],[365,771],[374,774]],
    cuffLeft:[[631,775],[643,771],[656,768],[665,766],[675,765],[690,765]],
    cuffOuterLeft:[[683,677.5],[699,680],[709,681.5],[719,684],[727,683.5],[730,685.5],[739,686.5],[750,687.5],[763,688],[772,685]],
    denimRight:[[721,378],[730,376],[739,375.5],[750,374.5],[765,373],[785,373.5],[800,373.5],[850,376.5],[888,378.6],[904,379.5]],
    denimLeft:[[721,629],[730,630],[739,630.5],[750,632],[765,632.5],[785,633],[800,632],[850,628.5],[900,625]],
  }
};

async function build(key,id){
  const input=await source(id),s=seams[key],dir=destination(key),pj=key==='pajamas';
  fs.mkdirSync(dir,{recursive:true});
  const parts={};
  const baseTop=await loadImage(path.join(root,'artifacts/fragments/top.png'));
  const cloth=pj?'#75859c':'#909d78',shade=pj?'#526178':'#636d50';
  const denim=pj?'#73839b':'#556a87',denimShadow=pj?'#506079':'#35445f';
  const edge=pj?'#151520':'#151a12';
  function part(name,rect,paint){
    const c=rectContext(rect);
    paint(c);
    c.resetTransform();trim(c);
    const base=baseAtlas.parts[name];
    if(!base)throw new Error(name);
    parts[name]={rect,origin:base.origin,file:name+'.png'};
    fs.writeFileSync(path.join(dir,name+'.png'),c.canvas.toBuffer('image/png'));
  }
  function panel(c,rect,opts,clip){
    kept(c,separate(input,rect,opts),rect,clip);
  }

  const torsoRect=[366,269,274,pj?479:437];
  part('top',torsoRect,c=>{
    // Place the original shoulder fabric behind the rotating arm. The
    // hidden inner rounding stays inside the reference silhouette.
    const cap=pj?
      'M395 350 C378 365 399 397 408 426 L428 460 L580 460 L605 426 C623 382 636 366 618 349 Q509 318 395 350Z':
      'M397 352 C382 361 400 405 413 421 L428 460 L580 460 L601 421 C619 392 637 368 620 351 Q510 317 397 352Z';
    shape(c,cap,cloth,edge,.96);
    const mask=pj?
      'M478 308 L541 308 L544 305 Q562 303 584 321 C628 336 644 345 606 413 L635 449 L636 721.6 Q536 789 370 721.6 L380 441 L407 413 C374 354 375 341 440 327 L462 305 L478 305Z':
      'M478 315 L543 315 L552 321 C630 341 642 342 601.5 416 L628 448 L624 683 Q512 734 384 683 L390 435 L412.5 416 C371 344 378 338 455 325 L474 317Z';
    panel(c,torsoRect,{left:s.chestRight,right:s.chestLeft,bottom:s.shirtHem,mask});
    const [x,y,w,h]=baseAtlas.parts.top.rect;
    const collar=pj?'M476 271 L540 271 L540 307 L535 314 L531 320 L487 320 L481 311 L477 307Z':
      'M477 271 L540 271 L540 309 L536 321 L481 321 L478 311Z';
    clipped(c,collar,()=>c.drawImage(baseTop,x,y,w,h));
  });
  for(const side of ['R','L']){
    const r=side==='R';
    const sleeveRect=r?[351,327,76,145]:[585,327,79,145];
    const line=r?s.sleeveRight:s.sleeveLeft;
    const seam=r?{right:line.filter(([y])=>y>=418)}:{left:line.filter(([y])=>y>=418)};
    const shoulder=pj?
      (r?'M343 349 C383 334 405 339 410 381 C411 397 409 414 408 421 L428 457 L350 459Z':
        'M672 342 C629 338 605 338 602 383 Q602 403 605 421 L593 456 L680 454Z'):
      (r?'M345 347 Q382 339 393 347 Q416 354 412.4 420 L425 451 L349 457Z':
        'M678 347 Q645 339 620 347 Q598 354 601 420 L587 451 L678 456Z');
    part('sleeve'+side,sleeveRect,c=>{
      panel(c,sleeveRect,{...seam,mask:shoulder});
    });
    const upperRect=r?[340,422,88,180]:[583,422,91,180];
    const [ax,ay,ar]=pj?(r?[380.3,564,30.8]:[627.5,564,30]):(r?[382.5,564,28.2]:[625.5,564,28.72]);
    part('upper'+side,upperRect,c=>{
      bearing(c,upperRect,ax,ay,ar,true,true,()=>{
        panel(c,upperRect,seam);
      });
    });
    const distal=r?[306,527,119,254]:[584,527,112,254];
    const cuff=r?s.cuffRight:s.cuffLeft;
    const foreMask=r?
      (pj?'M327 527 H427 L414 642 L385 737 L373 777 L307 777 L309 652Z':
        'M327 527 H427 L416 659 L376 744 L369 765 L319 767 L315 667Z'):
      (pj?'M589 527 H673 L699 670 L693 780 L631 779 L627 744 L602 660Z':
        'M589 527 H673 L685 661 L681 766 L636 766 L610 689Z');
    const armOpts={...seam,bottom:cuff,mask:foreMask};
    if(!r)armOpts.right=s.cuffOuterLeft;
    const originalFore=separate(input,distal,armOpts);
    if(pj){
      const patch=originalFore.getContext('2d');
      patch.save();
      patch.setTransform(2,0,0,2,-distal[0]*2,-distal[1]*2);
      patch.lineJoin='round';patch.lineCap='round';
      // Extend the inside fold that was concealed by the shirt hem.
      const fold=r?'M373 684 Q381 652 393.2 641 Q379 690 376 727 L370 725 Q375 694 373 684Z':
        'M614 642 Q630 669 639 727 L630 729 Q627 683 614 642Z';
      shape(patch,fold,shade);
      const edgePath=r?'M392.9 643 Q379 690 376 727':'M614 642 Q627 683 630 729';
      shape(patch,edgePath,null,edge,1.06);
      patch.restore();
    }
    const foreRect=r?[305,525,124,246]:[584,525,114,246];
    part('fore'+side,foreRect,c=>{
      const wrist=baseAtlas.parts['hand'+side].origin;
      if(pj){
        const rim=r?'M317.7 738 Q318 746 372.9 749 L375 740 Q352 729 317.7 738Z':
          'M633.1 748 Q683 745 688.6 741 L687 736 Q657 733 633.1 742Z';
        shape(c,rim,'#414c61','#171925',.77);
      }
      ellipse(c,wrist[0],751.5,12.85,12.1,'#f9c9a8','#4d2822');
      const anchor=593, from=pj?(r?767:768):(r?758:759),desired=pj?743:746;
      const dx=pj?(r?3.3:.4):1.44;
      const [x,y,w,h]=distal;
      bearing(c,foreRect,ax,ay,ar,false,false,()=>{
        c.drawImage(originalFore,0,0,w*2,(anchor-y)*2,x,y,w,anchor-y);
        c.save();
        c.translate(0,anchor);c.transform(1,0,dx/(from-anchor),(desired-anchor)/(from-anchor),0,0);
        const strip=y+h-anchor;
        c.drawImage(originalFore,0,(anchor-y)*2,w*2,strip*2,x,0,w,strip);
        c.restore();
      });
    });
  }

  const hipRect=[366,637,278,172];
  const hipsMask=pj?
    'M376 724 L630 724 L637 746 Q634 772 621 778 Q544 794 504 783 Q460 794 390 778 Q374 771 371 746 Z':
    'M385 683 L623 683 L635 738 Q574 755 522 770 Q505 758 491 772 Q462 765 413 751 L375 741Z';
  part('hips',hipRect,c=>{
    const band=pj?
      'M397 665 Q504 626 612 667 Q627 696 629 739 Q501 762 379 738 Q383 699 397 665Z':
      'M402 658 Q507 636 607 657 L621 699 L387 702Z';
    shape(c,band,denimShadow,'#192332',1);
    panel(c,hipRect,{left:s.denimRight,right:s.denimLeft,top:s.shirtHem,mask:hipsMask});
    if(pj){
      // The static waistband and rotating pleats share a feathered join.
      const w=c.canvas.width,h=c.canvas.height,buffer=c.getImageData(0,0,w,h);
      for(let j=0;j<h;j++){
        const t=clamp((hipRect[1]+j/2-744)/31);
        const opacity=1-t*t*(3-2*t);
        for(let i=0;i<w;i++){
          const k=(j*w+i)*4+3;
          buffer.data[k]=Math.round(buffer.data[k]*opacity);
        }
      }
      c.save();
      c.resetTransform();
      c.putImageData(buffer,0,0);
      c.restore();
      shape(c,'M479 742 Q485 759 490 766 Q504 759 519 766 Q523 756 529 742 L518 740 L485 740Z',
        denimShadow);
      shape(c,'M504.7 742 L504.7 763',null,'#273249',.91);
    }
  });
  for(const side of ['R','L']){
    const r=side==='R';
    const thighRect=r?[363,665,145,404]:[502,665,142,404];
    // The two trouser hems start at different heights in the bind pose.
    const pantsMask=pj?
      (r?'M366 724 H504 V1072 H366Z':'M504 724 H641 V1072 H504Z'):
      (r?'M366 683 H474 Q499 726 498 778 L504 812 V1072 H366Z':'M531 683 H641 V1072 H504 V812 L509.4 778 Q507 728 531 683Z');
    const [kx,ky,kr]=pj?(r?[430.1,1014,48.03]:[572.5,1014,46.1]):(r?[434.8,1014,35.29]:[571.6,1014,35.98]);
    const [fx,fy,fr]=pj?(r?[417.35,1336,43.8]:[576.67,1336,43.8]):(r?[416,1336,18.1]:[581,1336,18.3]);
    const legCut=r?{left:s.denimRight}:{right:s.denimLeft};
    const thighTexture=separate(input,thighRect,{...legCut,top:s.shirtHem,mask:pantsMask});
    part('thigh'+side,thighRect,c=>{
      const [hx,hy]=baseAtlas.parts['thigh'+side].origin;
      // Hidden hip fabric continues each leg into its own rotation.
      ellipse(c,hx,hy,pj?56:52,pj?57:48,denim);
      bearing(c,thighRect,kx,ky,kr,true,false,()=>kept(c,thighTexture,thighRect));
      if(pj){
        c.save();
        c.globalCompositeOperation='source-atop';
        const mask=c.createLinearGradient(0,742,0,764);
        mask.addColorStop(0,denimShadow);
        mask.addColorStop(1,'rgba(81,96,119,0)');
        c.fillStyle=mask;c.fillRect(...thighRect);
        c.restore();
      }
    });
    const shinRect=r?[361,950,129,441]:[515,950,125,441];
    part('shin'+side,shinRect,c=>{
      const mask=pj?
        (r?'M360 965 H486 L485 1348 L465 1352 Q452 1378 417 1379 Q380 1378 368 1356 L360 1349Z':
          'M514 965 H639 L636 1347 L626 1357 Q612 1379 579 1379 Q541 1378 528.6 1354 L517 1348Z'):
        'M355 965 H652 V1339 H355Z';
      bearing(c,shinRect,kx,ky,kr,false,true,()=>{
        panel(c,shinRect,{bottom:pj?null:(r?s.ankleRight:s.ankleLeft),mask});
      });
    });
    const footRect=r?[358,1276,133,201]:[511,1276,133,201];
    part('foot'+side,footRect,c=>{
      if(pj){
        bearing(c,footRect,fx,fy,fr,false,true,()=>panel(c,footRect,{}));
        // Keep the contrast band on one side of the articulation only.
        // Reuse the blue fabric just below it for the hidden side of the cuff.
        c.save();
        c.globalCompositeOperation='source-atop';
        c.fillStyle=denim;c.fillRect(fx-56,1345,112,17.5);
        c.drawImage(input.image,(fx-34)*2,2726,136,9,fx-46,1345,92,17.5);
        c.restore();
      }else{
        ellipse(c,fx,fy,fr,16.75,'#f9cba8','#361d1a');
        panel(c,footRect,{mask:'M362 1338 H644 V1475 H362Z'});
      }
    });
  }
  const ink={shirt:cloth,sleeve:cloth,pants:denim,ankle:pj?denim:'#f9cba8',elbowRadius:pj?26.4:24.5};
  const atlas={reference:id,scale:2,stage:[1024,1536],parts,ink};
  fs.writeFileSync(path.join(dir,'atlas.json'),JSON.stringify(atlas,null,2)+'\n');
  console.log(key,Object.keys(parts).length,'parts');
}
(async()=>{for(const [key,id] of Object.entries(garments))await build(key,id)})().catch(error=>{
  console.error(error);
  process.exitCode=1;
});
