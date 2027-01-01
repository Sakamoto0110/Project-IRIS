/* Small tabby companion drawn at the attachment origin. The front paws pass
   above Iris' hands, while the body and hind paws sit behind her fingers. */
(function(host){
'use strict';
const tau=2*Math.PI,D=Math.PI/180;
const ink='#563632',russet='#b65a36',peach='#f4a661',shadow='#d47b49',cream='#fff0d7',bone='#e8c4a6';
function draw(c,v,front){
 const {t,roll,pos:[x,y,a],blink,sleep,play,wave,happy,meow}=v;
 function shape(p,fill,stroke=ink,w=1.34){
   const line=new Path2D(p);
   if(fill){c.fillStyle=fill;c.fill(line)}
   if(stroke){c.strokeStyle=stroke;c.lineWidth=w;c.stroke(line)}
 }
 const dec=(p,col)=>shape(p,col,null);
 const outline=(p,col=ink,w=1.1)=>shape(p,null,col,w);
 function oval(x,y,w,h,col,edge=null,angle=0,line=1.4){
   c.beginPath();c.ellipse(x,y,w,h,angle*D,0,tau);
   if(col){c.fillStyle=col;c.fill()}
   if(edge){c.strokeStyle=edge;c.lineWidth=line;c.stroke()}
 }
 function shade(x,y,x2,y2,colors){
  const g=c.createLinearGradient(x,y,x2,y2);
  colors.forEach((k,i)=>g.addColorStop(i/(colors.length-1),k));return g;
 }
 function twins(f){for(const n of [-1,1]){c.save();c.scale(n,1);f(n);c.restore()}}
 c.save();c.lineCap='round';c.lineJoin='round';c.translate(x,y);c.rotate(a*D);
 if(!front){
  c.save();c.translate(51,76);c.rotate((Math.sin(t*1.7)*12-10*play)*D);
  const trunk='M-5 0 C46 31 89 16 91 -18 S71 -72 99 -93';
  outline(trunk,ink,26);outline(trunk,shadow,23.6);
  outline('M-4 -5 C49 24 83 13 86 -19 S67 -73 99 -93',peach,11);
  outline('M90 -7 L91 -12 M88 -35 L87 -40 M88 -58 L88 -63',russet,16);
  outline('M91 -83 Q91 -87 99 -93',cream,23.6);c.restore();
  shape('M-41 -45 Q-80 -32 -74 11 L-82 2 Q-82 28 -72 37 Q-85 71 -62 91 C-38 106 43 105 62 91 Q84 75 72 37 Q82 25 82 2 L75 11 Q80 -29 43 -45Z',shade(0,-38,0,101,[shadow,peach,'#ffbd72',shadow]));
  dec('M-45 -27 Q-48 -8 -60 13 L-52 9 Q-55 16 -52 27 C-72 95 -42 95 -8 97 Q50 99 53 75 Q57 52 50 26 L58 31 Q48 9 45 -27Z',shade(0,-30,0,76,[bone,cream,'#ffe7c9']));
  twins(n=>{
    dec('M74 -2 Q61 -6 52 7 Q64 0 73 9 M79 14 Q68 16 63 26 Q71 19 76 22 M69 68 Q54 59 43 64 Q64 64 67 79',russet);
    c.save();c.translate(43,88);c.rotate((8+Math.cos(t*2+n*2)*6)*D);
    shape('M-18 -8 C-20 5 -24 22 -13 32 Q0 44 14 35 Q25 29 20 9 L16 -14',shade(0,-12,0,35,[bone,cream,cream]));
    outline('M-10 34 Q-13 29 -10 26 M2 38 Q-1 34 2 29','#a57865',1.15);c.restore();
  });
  c.save();c.translate(0,-55+1.25*Math.sin(t*2.7)+sleep*4);c.rotate(roll*D);
  oval(0,40,57,15,'rgba(104,51,30,.14)');
  twins(n=>{
   c.save();c.translate(53,-28);c.rotate((happy*8+sleep*12+Math.pow(.5+.5*Math.cos(t*2.2+n),18)*12)*D);
   shape('M-27 -9 Q-7 -35 18 -55 Q23 -58 24 -49 Q31 -11 13 17Z',shade(6,-55,0,-4,[russet,peach]));
   shape('M-16 -6 Q-3 -28 17 -45 Q21 -24 11 6Z','#f29383','#994d41',.95);
   dec('M3 4 L-8 -17 Q-3 -16 0 -12 L2 -24 L5 -18 L15 -23 L8 -10 L16 -11 L10 3',cream);c.restore();
  });
  shape('M-69 5 Q-72 -31 -43 -45 C-27 -54 -13 -53 -4 -52 L-14 -59 Q-1 -60 9 -53 L9 -59 Q17 -56 20 -51 Q73 -47 69 4 L75 -1 L70 14 L78 18 L65 26 C38 65 -41 64 -65 26 L-77 18 L-69 15 L-76 0Z',shade(0,-52,12,54,['#ffc27e',peach,'#e68c51']));
  dec('M-62 23 Q-39 26 -19 6 L-7 -11 L0 -24 L10 -7 Q24 23 64 24 Q43 53 0 53 Q-40 51 -62 23Z',cream);
  dec('M-7 -51 Q-3 -45 0 -31 Q5 -38 8 -51Z M-23 -50 Q-14 -38 -14 -29 Q-22 -31 -31 -47Z M23 -50 Q14 -38 14 -29 Q24 -31 30 -47Z',russet);
  twins(n=>{
   dec('M66 -9 Q55 -11 47 -4 Q60 -6 68 2 L68 -10 M69 7 Q52 7 50 9 Q61 11 64 17 L69 11',russet);
   dec('M44 -22 Q31 -29 22 -22 Q32 -25 44 -18','#fff1cb');
   oval(40,18,12,4.7,'#f7ad8a',null,-8);
   c.save();c.translate(30,3);
   if(blink<.93){
     c.scale(1,1-blink*.96);
     oval(0,0,10.3,13.3,shade(0,-13,0,13,['#303133','#37695f','#88bb76']),ink,0,1.35);
     oval(-1,0,4.2+play*1.45,10.6,'#232733');oval(-n*4,-6.5,3.8,3.45,'#fffef7');
     oval(n*4.7,6.6,1.8,1.9,'#daffdb');
     outline('M-10 -4 Q-3 -18 10 -8 L13 -10','#4b2e2c',2.6);
   }else outline('M-11 2 Q0 -6 11 1','#492927',2.7);
   c.restore();
   outline('M43 21 Q68 16 84 19 M42 26 Q62 25 77 31','#714338',.86);
   for(const [dx,dy] of [[18,21],[22,25],[25,20]])oval(dx,dy,.96,.96,'#bc8767');
  });
  if(meow>.06)oval(0,26,6,meow*9,'#db7168',ink);
  shape('M-5.6 14 Q0 12 5.6 14 Q5.4 17 0 19 Q-5 17 -5.6 14Z','#b65b4f',ink,1.08);
  outline('M-11 22 Q-6 28 0 21 L0 19 M0 21 Q7 28 11 22',ink,1.34);
  c.restore();
 }else{
  twins(n=>{
   c.save();c.translate(48,4);const lift=n>0?wave:0;
   c.rotate((-13-12*play+Math.sin(t*2.2+n)*5-lift*(111+10*Math.sin(6*t)))*D);
   shape('M-15 4 Q-19 19 -16 37 C-15 60 14 61 16 39 Q24 16 11 0',shade(0,0,0,46,[shadow,peach,peach]));
   dec('M-16 15 Q-7 23 3 20 Q-11 18 -15 11 M-16 26 Q-5 32 7 29 Q-9 27 -16 21',russet);
   shape('M-16 35 C-22 62 14 61 16 39 L16 34 Q7 29 -2 35 Q-11 30 -16 35',cream,null);
   outline('M-16 34 C-23 61 13 62 16 39',ink,1.21);
   if(lift>.55){
    oval(0,40,6,4,'#e59182');for(const [xx,yy] of [[-8,45],[-2,49],[5,48],[10,43]])oval(xx,yy,2.2,2.7,'#e59182');
   }else outline('M-8 53 Q-10 47 -7 45 M2 55 Q0 49 3 46','#a57865',1);
   c.restore();
  });
 }
 c.restore();
}
host.IrisKitten=Object.freeze({draw});
})(typeof window!=='undefined'?window:globalThis);
