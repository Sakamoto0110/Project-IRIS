'use strict';
// Assemble the pose review and draw the actual saved widget wireframes.
const {createCanvas,loadImage}=require('@napi-rs/canvas');
const assert=require('node:assert/strict');
const fs=require('node:fs');
const path=require('node:path');
const base=path.resolve(__dirname,'../../artifacts/Blender');
const join=(...p)=>path.join(base,...p);
const saved=JSON.parse(fs.readFileSync(join('controls.json'),'utf8'));
const report=JSON.parse(fs.readFileSync(join('validation.json'),'utf8'));
assert.equal(report.result,'passed');
const scenes=report.poses.filter(p=>p.renders);
const colors={bg:'#12282f',text:'#f6f5f0',accent:'#78dfc9',sub:'#b7d3d1',
  line:'#48666d',faint:'#779597',field:'#223f48',shade:'#0f2026'};
function rect(g,x,y,w,h,c){
  g.fillStyle=c; g.fillRect(x,y,w,h);
}
function text(g,txt,x,y,size,c=colors.text,weight='normal',align='left'){
  g.textAlign=align;
  g.font=weight+' '+size+'px "Segoe UI", Arial';
  g.fillStyle=c;
  g.fillText(txt,x,y);
}
function line(g,points,color,width=2){
  g.beginPath();
  points.forEach(([x,y],i)=>i===0?g.moveTo(x,y):g.lineTo(x,y));
  g.strokeStyle=color;g.lineWidth=width;g.stroke();
}
function dot(g,x,y,r,color){
  g.beginPath();g.arc(x,y,r,0,Math.PI*2);g.fillStyle=color;g.fill();
}
function canvas(w,h,title,tag){
  const c=createCanvas(w,h);
  const g=c.getContext('2d');
  g.imageSmoothingEnabled=true;
  g.imageSmoothingQuality='high';
  g.lineJoin='round';g.lineCap='round';
  rect(g,0,0,w,h,colors.bg);
  text(g,'IRIS    /    A09',53,53,24,colors.accent,'bold');
  text(g,title,50,119,54,colors.text,'bold');
  text(g,'BLENDER    /    5.3',w-53,53,22,colors.accent,'bold','right');
  text(g,tag,w-53,115,25,colors.sub,'normal','right');
  rect(g,53,148,w-106,2,colors.line);
  return [c,g];
}
const png=(c,file)=>fs.writeFileSync(join(file+'.png'),c.toBuffer('image/png'));
const rgb=c=>'rgb('+c.join(',')+')';
function controlMap(image) {
  const w=1820,h=1632;
  const [c,g]=canvas(w,h,'Pose controls','Widget geometry from the saved neutral pose');
  const ox=450,oy=174,k=.9;
  const centerX=ox+512*k;
  rect(g,630,173,560,1397,colors.field);
  g.drawImage(image,ox,oy,1024*k,1536*k);
  const labels=[
    // Bone, guide side, label baseline, heading, gesture and effect.
    ['Head',0,314,'Head','R tilts the head. Select it to edit the face.'],
    ['Shoulder.R',0,463,'Shoulder.R','G moves the upper arm and the shirt seam.'],
    ['Sleeve.R',0,575,'Sleeve.R','R adjusts the sleeve above the elbow.'],
    ['Elbow.R',0,686,'Elbow.R','G changes the direction of the elbow bend.'],
    ['Wrist.R',0,870,'Wrist.R','G reaches a target. R turns the hand.'],
    ['Knee.R',0,1100,'Knee.R','G chooses the direction of the knee bend.'],
    ['Ankle.R',0,1377,'Ankle.R','G places the foot. R turns the shoe.'],
    ['Ear.L',1,272,'Ear.L','R tilts this ear independently.'],
    ['Torso',1,528,'Torso','R turns the chest at the waist.'],
    ['Tail.04',1,703,'Tail.01 – Tail.06','R bends the chain from the selected link.'],
    ['Hips',1,913,'Hips','G or R shifts the pelvis between fixed goals.'],
    ['Root',1,1518,'Root','G or R moves the whole character.'],
  ];
  for(const [name,right,cy,title,body] of labels) {
    const shape=saved[name];
    const hue=rgb(shape.color);
    const xs=shape.verts.map(v=>v[0]),ys=shape.verts.map(v=>v[1]);
    const tx=name==='Hips' ? ox+548*k : ox+(right?Math.max(...xs):Math.min(...xs))*k;
    const ty=name==='Torso'?oy+490*k:name==='Hips'?oy+738*k:oy+(Math.min(...ys)+Math.max(...ys))/2*k;
    const hook=right?1212:608;
    const from=right?1240:579;
    const end=right?1167:655;
    const ly=cy-11;
    const route=name==='Hips' ? [[from,ly],[hook,ly],[1166,913],[1010,913],[tx,ty]] : [[from,ly],[hook,ly],[end,ty],[tx,ty]];
    line(g,route,'rgba(13,32,38,.52)',4);
    line(g,route,'rgba(187,216,214,.84)',1.45);
    dot(g,from,ly,5.2,hue);
    const x=right?1260:53;
    text(g,title,x,cy,31,hue,'bold');
    text(g,body,x,cy+38,22,colors.text);
    assert.ok(g.measureText(body).width<505,'Too long '+body);
  }
  for(const shape of Object.values(saved)){
    const verts=shape.verts.map(([x,y])=>[ox+x*k,oy+y*k]);
    for(const [ink,thickness] of [['rgba(8,27,35,.88)',5.4],[rgb(shape.color),2.4]]){
      g.beginPath();
      for(const [a,b] of shape.edges){
        g.moveTo(...verts[a]);g.lineTo(...verts[b]);
      }
      g.strokeStyle=ink;g.lineWidth=thickness;g.stroke();
    }
  }
  for(const [mark,name,key,x] of [['.R','Character right','Wrist.R',53],['.L','Character left','Wrist.L',322]]){
    text(g,mark,x,1593,24,rgb(saved[key].color),'bold');
    text(g,name,x+39,1593,22,colors.sub);
  }
  rect(g,1245,960,520,414,colors.field);
  text(g,'Bone properties',1272,1010,30,colors.text,'bold');
  text(g,'WRIST',1272,1062,20,colors.accent,'bold');
  text(g,'Pose    0 original, 2 open, 3 fist',1272,1097,22);
  text(g,'Palm flips the hand. Front raises the layer.',1272,1130,22);
  text(g,'HEAD',1272,1182,20,colors.accent,'bold');
  text(g,'Expression and Speech choose drawings.',1272,1217,22);
  text(g,'Blink.R and Blink.L close individual eyes.',1272,1250,22);
  text(g,'ROOT',1272,1302,20,colors.accent,'bold');
  text(g,'Backdrop switches the room on or off.',1272,1337,22);
  text(g,'POSE MODE',centerX,1597,19,colors.accent,'bold','center');
  png(c,'Controls');
}
async function overview(){
  const width=2420,height=1296;
  const [c,g]=canvas(width,height,'Pose examples','Five held poses from the timeline');
  const labels=['Neutral','Greeting','Peace','Explain','Thumbs-up'];
  const lower=['Original A09','Happy · wave','Wink · peace sign','Curious · speech A','Smile · right eye closed'];
  const faces=[[506,188],[480,184],[551,182],[520,191],[486,187]];
  const checks={};
  for(const [j,p] of scenes.entries()){
    const x=53+j*466;
    const w=450;
    const [cutout,backdrop]=await Promise.all(p.renders.map(f=>loadImage(join('renders',f))));
    for(const img of [cutout,backdrop]) assert.deepEqual([img.width,img.height],[2048,3072]);
    const test=createCanvas(512,768), q=test.getContext('2d');
    q.drawImage(cutout,0,0,512,768);
    const d=q.getImageData(0,0,512,768).data;
    let minX=512,maxX=0,minY=768,maxY=0,opaque=0;
    for(let y=0;y<768;y++) for(let i=0;i<512;i++){
      const a=d[4*(y*512+i)+3];
      if(a>96) {
        minX=Math.min(minX,i);maxX=Math.max(maxX,i);
        minY=Math.min(minY,y);maxY=Math.max(maxY,y);
        opaque++;
      }
    }
    assert(minX>5&&maxX<506&&minY>5&&maxY<762);
    assert(d[3]===0&&opaque>35000);
    q.clearRect(0,0,512,768);
    q.drawImage(backdrop,0,0,512,768);
    assert(q.getImageData(0,0,1,1).data[3]===255);
    checks[p.name]={frame:p.frame,transparentBoundsAtQuarterScale:[minX,minY,maxX,maxY],occupiedPixels:opaque};
    if(j===0) controlMap(cutout);
    rect(g,x,177,w,1043,colors.field);
    text(g,'F '+String(p.frame).padStart(3,'0'),x+17,221,21,colors.accent,'bold');
    text(g,labels[j],x+109,223,29,colors.text,'bold');
    g.drawImage(backdrop,x,246,w,675);
    const [fx,fy]=faces[j];
    g.drawImage(cutout,(fx-155)*2,(fy-146)*2,620,584,x+101,928,248,233.6);
    rect(g,x,1167,w,54,colors.field);
    text(g,lower[j],x+18,1201,22,colors.sub);
  }
  text(g,'Select a frame to inspect its controls. Frame 120 returns to the neutral pose.',53,1269,22,colors.sub);
  text(g,'2048 × 3072     /     RGBA + STAGE',width-53,1269,20,colors.accent,'bold','right');
  png(c,'Poses');
  fs.writeFileSync(join('render-checks.json'),JSON.stringify(checks,null,2)+'\n');
}
overview().catch(error=>{ console.error(error); process.exitCode=1; });
