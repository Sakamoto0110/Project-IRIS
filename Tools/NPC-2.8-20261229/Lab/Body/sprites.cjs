/*
 * A09 drawing decomposition. All masks are traced from the 2x TTA master.
 * Coordinates are expressed on the 1024 by 1536 stage. This file only targets
 * the specific Iris reference. No color key is applied to the artwork.
 */
'use strict';
const fs = require('node:fs'), path = require('node:path');
const base=path.resolve(__dirname,'../..');
process.chdir(base);
const external=n=>require(require.resolve(n,{paths:[path.resolve(path.dirname(process.execPath),'..'),__dirname]}));
const {createCanvas,Path2D,loadImage}=external('@napi-rs/canvas');
const out='artifacts/fragments', scale=2, parts={};
fs.mkdirSync(out,{recursive:true});
let master;
const guides={
  thighR:[[680,389,0],[710,381,0],[760,373,0],[770,373,499],[805,374,498],[855,382,491],[890,388,485],[920,394,480],[950,400,477],[980,403,474],[1005,403,470],[1024,402,467]],
  thighL:[[680,0,622],[710,0,630],[760,0,636],[770,509,636],[805,510,634],[855,515,626],[890,521,620],[920,527,614],[950,530,609],[980,533,605],[1005,536,604],[1024,539,605]],
  shinR:[[995,403,473],[1030,401,466],[1060,393,458],[1090,385,454],[1134,380,453],[1160,379,451],[1220,386,441],[1260,391,438],[1297,396,435],[1328,398,435]],
  shinL:[[995,534,604],[1030,540,605],[1060,546,611],[1090,550,618],[1134,548,622],[1160,549,621],[1220,558,614],[1260,562,608],[1297,563,603],[1328,562,601]],
  upperR:[[461,369,0],[473,369,419],[500,369,415],[530,370,411],[550,369,408],[563,366,407],[570,364,406]],
  foreR:[[552,368,408],[570,364,406],[600,354,404],[620,350,399],[642,348,392],[664,347,384],[700,345,373],[730,340,365],[748,337,363],[757,338,363]],
  upperL:[[464,0,644],[477,595,644],[500,597,643],[532,601,642],[550,602,643],[570,605,648]],
  foreL:[[553,603,643],[570,605,648],[600,606,657],[624,611,660],[651,619,661],[690,633,662],[716,640,665],[721,641,666],[728,643,667],[738,645,670],[750,646,672],[757,646,671]],
  top:[[482,419,594],[508,425,588],[540,434,579],[549,430,580],[560,434,580],[571,428,585],[582,429,583],[604,416,594],[621,407,604],[647,398,614]],
};
// Fit the exterior of each trace to the nearest low-luminance outline.
// The geometric guides disambiguate neighbouring skin and shirt contours.
function fit(g,id,[x,y,w,h]){
 if(!guides[id])return;
 const data=g.getImageData(0,0,w*2,h*2),p=data.data,s=master;
 const list=guides[id];
 for(let r=0;r<h*2;r++){
  const v=r/2+y;
  let j=list.findIndex(([yy])=>yy>=v);
  if(j<1)continue;
  const a=list[j-1],b=list[j];
  for(const side of [1,2]){
   if(!a[side]||!b[side])continue;
   const dir=side===1?-1:1;
   const guess=2*(a[side]+(b[side]-a[side])*(v-a[0])/(b[0]-a[0]));
   function luma(u){const k=((r+2*y)*2048+u)*4;return (s[k]+s[k+1]+s[k+2])/3}
   let best=1e6,edge=0;
   for(let u=Math.floor(guess)-11;u<guess+12;u++){
    let score=luma(u)-.11*luma(u+2*dir)+4.4*Math.abs(u-guess);
    if(score<best){edge=u;best=score}
   }
   if(luma(edge)>114)continue;
   if(id==='foreL'&&v>704&&v<740&&side===2&&edge>guess+3)edge=Math.round(guess);
   const center=edge-2*x;
   let start=center-dir*13;
   if(start<0||start>=w*2||p[(r*w*2+start)*4+3]<150)continue;
   for(let i=start;i>=0&&i<2*w;i+=dir){
    let dst=(r*w*2+i)*4,k=((r+2*y)*2048+i+2*x)*4;
    const d=(i-center)*dir;
    if(d>1){p[dst+3]=0;continue;}
    for(let q=0;q<3;q++)p[dst+q]=s[k+q];
    p[dst+3]=d<1?255:Math.max(0,Math.min(255,Math.round((130-luma(i+2*x))*3.2)));
   }
  }
 }
 // Remove isolated protrusions introduced where a second contour crosses the guide.
 const spans=[];
 for(let r=0;r<2*h;r++){
  let l=0,t=2*w-1;
  while(l<t&&p[(r*2*w+l)*4+3]<65)l++;
  while(t>l&&p[(r*2*w+t)*4+3]<65)t--;
  spans.push([l,t]);
 }
 for(let r=3;r<2*h-3;r++){
  const y0=y+r/2;
  if(y0<list[0][0]+1||y0>list.at(-1)[0]-1)continue;
  for(const side of [0,1]){
   const edge=spans[r][side],dir=side?1:-1;
   const near=spans.slice(r-3,r+4).map(v=>v[side]).sort((a,b)=>a-b);
   const median=near[3];
   if((edge-median)*dir>=3){
    for(let x=median+dir;x>=0&&x<w*2;x+=dir)p[(r*2*w+x)*4+3]=0;
    p.set(p.slice(((r-2)*2*w+spans[r-2][side])*4,((r-2)*2*w+spans[r-2][side])*4+4),(r*2*w+median)*4);
   }
  }
 }
 g.putImageData(data,0,0);
}
function save(id,rect,paint,origin=null){
  const [x,y,w,h]=rect;
  const c=createCanvas(w*scale,h*scale),g=c.getContext('2d');
  g.scale(scale,scale);g.translate(-x,-y);
  g.lineJoin='round';g.lineCap='round';g.save();paint(g);g.restore();g.resetTransform();fit(g,id,rect);require('./edges.cjs')(g,id,rect);
  fs.writeFileSync(out+'/'+id+'.png',c.toBuffer('image/png'));
  parts[id]={rect,origin:origin||[x+w/2,y+h/2],file:id+'.png'};
}
function fill(g,d,color,line=null,width=1){
  const p=new Path2D(d);
  if(color){g.fillStyle=color;g.fill(p)}
  if(line){g.lineWidth=width;g.strokeStyle=line;g.stroke(p)}
}
async function run(){
 const a=await loadImage('upscaled/A09.png');
 if(a.width!==2048||a.height!==3072)throw Error('Use 2x A09');
 const ref=createCanvas(2048,3072).getContext('2d');ref.drawImage(a,0,0);
 master=ref.getImageData(0,0,2048,3072).data;
 function ink(g,d,detail=false){
  g.save();
  if(detail)g.scale(.5,.5);
  g.clip(new Path2D(d));
  if(detail)g.drawImage(a,700,100,600,650,700,100,600,650);
  else g.drawImage(a,0,0,1024,1536);
  g.restore();
 }
 function from(id,rect,origin,d){save(id,rect,g=>{
   if(id.startsWith('sleeve')){
     g.save();
     if(id==='sleeveL'){g.translate(1013,0);g.scale(-1,1)}
     fill(g,'M371 387 Q374 344 394 347 Q423 349 419 380 L414 443 L402 461 L365 445Z','#3b797d');
     g.restore();
   }
   if(id.startsWith('upper')){
    g.save();if(id==='upperL'){g.translate(1013,0);g.scale(-1,1)}
    fill(g,'M371 461 L376 437 Q392 429 404 442 L410 476 L373 474Z','#e8ac8d','#532e2d',.9);
    g.restore();
   }
   ink(g,d)
 },origin)}
 // The head path has its own 600 by 650 tracing grid. Ears can rotate independently.
 const head=(id,rect,o,d)=>save(id,rect,g=>{
   g.translate(350,50);g.scale(.5,.5);
   g.clip(new Path2D(d));g.drawImage(a,-700,-100);
 },o);
 head('hairFace',[382,79,249,228],[509,282],
 'M230 86 C274 68 326 49 343 76 Q362 65 393 82 L378 101 Q443 134 478 211 L492 188 C499 196 505 232 516 275 C539 316 575 364 538 395 Q536 441 502 450 Q524 435 523 390 Q514 422 501 428 Q488 472 459 476 Q483 461 484 424 Q467 464 449 472 Q432 495 411 499 Q423 492 428 476 Q410 481 401 480 Q401 493 407 502 Q393 500 389 484 Q380 501 387 509 Q378 507 372 500 L372 467 Q339 490 320 497 Q309 496 265 468 L265 506 L252 509 Q260 496 247 480 Q247 499 229 503 Q238 494 234 487 Q218 487 200 476 Q208 499 222 504 Q199 500 183 479 Q175 491 152 488 Q173 484 173 470 Q171 463 165 459 Q146 450 139 427 Q135 452 157 471 Q130 464 123 424 Q108 410 106 379 Q93 428 122 442 Q87 436 89 379 Q46 359 101 274 Q110 261 115 240 Q119 213 132 188 L152 220 Q191 132 246 102 Z M90 374 Q91 337 107 290 Q56 357 90 374 Z M537 390 Q564 365 526 318 Q539 354 537 390 Z');
 // Crown front. Those strokes follow the visible edge of the hair, with a
 // small filled overlap on the underside to prevent cracks when ears lean.
 head('earR',[395,63,81,100],[424,126],
 'M95 36 L100 37 L100 32 Q203 49 247 102 Q189 132 152 222 C142 217 140 209 137 212 L127 190 L118 189 L120 181 L112 157 L105 155 L109 151 Q91 91 95 36 Z');
 head('earL',[537,61,75,99],[588,124],
 'M377 101 Q415 50 515 28 L515 34 L518 35 Q524 94 509 147 L514 151 L506 151 L501 178 L503 182 L498 183 L491 200 L477 215 Q436 130 377 101 Z');
 save('top',[381,272,250,422],g=>{
  // Reconstruct the neck under the chin and the fabric obscured by each sleeve.
  fill(g,'M482 273 L536 273 L536 307 L530 320 L492 322 L484 307 L482 302 Z','#df9e7c','#502e29',1);
  fill(g,'M391 348 Q423 337 456 327 L555 326 Q584 335 622 346 Q630 375 616 398 L593 473 L418 473 L397 398Z','#39757b');
  ink(g,'M482 285 Q498 297 509 299 Q525 295 536 285 L536 302 Q536 315 542 319 L551 324 Q557 322 563 327 Q578 335 604 339 Q619 341 626 347 L599 420 Q611 450 596 475 C592 495 580 534 580 542 Q578 548 581 554 L579 561 Q589 567 583 581 C602 610 610 630 616 649 L620 666 Q589 686 508 690 Q435 691 392 666 L395 650 L398 647 Q405 623 430 582 Q424 574 433 566 Q437 560 429 551 L433 539 L417 473 Q405 451 413 420 L389 347 Q396 342 409 340 Q438 336 453 327 Q460 322 465 323 Q480 317 482 304 Z');
 },[507,678]);
 from('sleeveR',[360,344,63,131],[394,377],'M389.5 346 Q371 356 369 396 Q368 427 362 454 Q380 466 417 472 Q407 444 415 419 Q405 391 389.5 346 Z');
 from('sleeveL',[590,343,64,134],[619,377],'M625 346 Q644 353 645.5 401 Q646 435 651 456 Q634 470 595 474 Q607 447 600 420 Z');
 from('upperR',[359,403,63,180],[394,377],'M369 458 Q389 466 418 471 Q415 510 408 550 L405 563 Q404 585 383 584 Q364 581 364 565 C374 531 366 492 369 458 Z');
 from('upperL',[591,403,58,181],[619,377],'M595 473 Q628 467 644 459 C645 510 638 534 646 564 Q645 585 625 585 Q607 585 605 565 Q597 531 595 473 Z');
 from('foreR',[332,537,77,226],[385,564],'M368 551 Q386 541 408 554 C405 584 405 607 393 638 Q361 733 364 758 L338 759 L336.5 747 Q346 700 347 643 Q347 622 351 606 Z');
 from('foreL',[599,537,78,226],[625,564],'M603 550 Q616 539 643 551 C649 582 661 586 661 650 Q663 711 672.5 750 L671 759 L645 759 Q647 741 614 641 C604 611 605 583 603 550 Z');
 from('handR',[326,741,60,136],[350,753],'M337 746 L363 746 Q362 757 367 768 C376 788 371 822 371 839 Q382 846 375 848 Q377 854 371 852 Q388 867 376 866 Q379 877 368 871 L344 854 L330 816 Q340 773 337 746 Z M354 820 L357 810 L360 840 L355 835 Z');
 from('handL',[626,741,58,134],[658,753],'M646 746 L671.5 746 L670.5 762 Q674 802 679 815 L667 852 L638 871 Q634 869 637 864 Q625 869 635 856 Q629 854 637 847 Q630 845 639 839 Q632 788 645 762 Z M655 810 L658 818 L656 837 L651 842 Z');
 save('hips',[380,635,253,173],g=>{
  fill(g,'M400 655 Q498 636 609 655 L623 703 L389 699Z','#363953');
  ink(g,'M392.8 666 Q501 714 619 667 Q627 692 631 723 L606 776 L525 782 L510 770 Q505 761 498 767 L485 786 L388 775 L380 725 Z');
 },[506,718]);
 from('thighR',[368,676,139,368],[437,735],'M389 680 Q444 690 504 694 L504 762 Q499 765 499 774 C498 869 482 873 477 951 Q475 994 463 1031 Q432 1053 401 1027 C410 938 349 808 383 705 Z');
 from('thighL',[504,677,136,366],[572,735],'M505 693 Q562 695 622 680 C664 806 602 923 604 1004 L605 1027 Q582 1051 541 1030 Q535 1014 532 973 C527 888 506 877 508 773 L505 762 Z');
 from('shinR',[374,975,107,371],[435,1014],'M403 993 Q430 980 474 994 C470 1035 451 1060 453.5 1118 C454 1192 433 1211 435 1290 L434 1307 L436 1312 L435 1316 L436 1335 Q415 1342 397 1336 L397 1317 Q393 1313 396 1307 L394 1292 C390 1238 367 1155 386 1086 Q390 1064 401 1033 Z');
 from('shinL',[528,976,100,370],[571,1014],'M534 993 Q571 984 604 994 L606 1037 C637 1141 613 1178 604 1299 L601 1306 L603 1312 L602 1318 L601 1335 Q584 1342 562 1334 L563 1317 L561 1310 L562 1304 C562 1222 543 1188 548 1117 Q554 1089 534 993 Z');
 from('footR',[372,1323,78,145],[416,1336],'M399 1329 L434 1329 Q443 1360 438 1367 Q446 1370 444 1389 L447 1418 L446 1433 L444 1437 L444 1454 Q443 1465 415 1465.5 Q379 1466 377 1455 Q376 1439 380 1432 Q387 1422 392 1391 Q381 1375 394 1371 L398 1366 Q395 1354 399 1329 Z');
 from('footL',[548,1322,86,146],[581,1336],'M564 1328 L599 1329 L601 1367 L605 1372 Q616 1377 612 1391 L606 1392 Q612 1417 627 1433 Q632 1443 628 1457 Q622 1467 591 1465 Q562 1465 561 1452 L561 1441 L552 1433 L552 1416 L555 1387 Q553 1373 561 1366 Q558 1355 564 1328 Z');
 save('tail',[594,490,190,257],g=>{
  fill(g,'M601 696 C651 734 690 701 705 660 C724 605 674 557 721 513 C743 492 771 490 778 504 Q783 515 772 521 C737 519 717 549 725 585 C766 724 640 768 598 726Z','#95898d','#382936',1.2);
  ink(g,'M665 709 C737 670 698 598 700 563 C700 517 756 480 776 501 Q784 513 772 522 C740 517 715 548 726 585 C748 665 716 710 668 733 Z');
 },[602,711]);
 fs.writeFileSync(out+'/atlas.json',JSON.stringify({reference:'A09',scale,stage:[1024,1536],parts},null,2));
 console.log('Sprites',Object.keys(parts).length);
}
run().catch(e=>{console.error(e);process.exitCode=1});
