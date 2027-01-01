/* A finite, pixel-level face stability check. Read the delivered RGBA pixels,
   without regenerating the images or using a face-recognition model. */
'use strict';
const {fs,sharp,K}=require('../Body/runtime.cjs');
const crypto=require('node:crypto');
const folder='artifacts/reports/Wardrobe',actions=['neutral','hello','hold','effort','peace','why','stretch','bravo','point','shy','shock','walk','proud','cat','rock','show','cuddle','play'];
fs.mkdirSync(folder,{recursive:true});
const read=f=>JSON.parse(fs.readFileSync(f+'.json'));
const looks=['base','sage','pajamas'];
const test={units:'2048 × 3072 delivered pixels',method:'An ellipse with radii 152 and 163 px centered on the projected facial landmark. Same source pixel coordinates across outfits in each row.',observed:[],notes:[],atRest:null};
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
async function region(path,box){
 const bytes=await sharp(path+'.png').extract(box).ensureAlpha().raw().toBuffer();
 const arr=[];
 const cx=box.width/2,cy=box.height/2;
 let clear=0;
 for(let y=0;y<box.height;y++)for(let x=0;x<box.width;x++){
  if(((x+.5-cx)/152)**2+((y+.5-cy)/163)**2>1)continue;
  const at=(y*box.width+x)*4;
  if(bytes[at+3]<255)clear++;
  for(let i=0;i<4;i++)arr.push(bytes[at+i]);
 }
 return {rgba:Buffer.from(arr),clear};
}
function diff(ref,sample){
 let max=0,changed=0,pixels=0,sum=0;
 for(let i=0;i<ref.length;i+=4){
  let d=0;for(let dx=0;dx<4;dx++){const err=Math.abs(ref[i+dx]-sample[i+dx]);sum+=err;d=Math.max(d,err)}
  max=Math.max(max,d);if(d)changed++;pixels++;
 }
 return {pixels,changed,max,mae:sum/(4*pixels)};
}
(async()=>{
 const panels=[];
 for(const [i,id] of actions.entries()){
  const stems=looks.map(tag=>'artifacts/exports/'+(i<14?'Poses/'+tag+'/'+id:'Contact/'+id+'-'+tag));
  const records=stems.map(f=>read(f).pose);
  const {p}=K.forward(records[0].body);
  const box={left:Math.round(p.face[0]*2)-196,top:Math.round(p.face[1]*2)-196,width:392,height:392};
  const data=await Promise.all(stems.map(f=>region(f,box)));
  const hashes=data.map(r=>sha(r.rgba));
  const observed={id,box,hashes,uncovered:data.map(k=>k.clear),controlsEqual:records.every(r=>JSON.stringify(r.body)===JSON.stringify(records[0].body)&&JSON.stringify(r.face)===JSON.stringify(records[0].face)),
   sage:diff(data[0].rgba,data[1].rgba),pajamas:diff(data[0].rgba,data[2].rgba)};
  test.observed.push(observed);
  if(i===0)test.atRest=diff((await region('upscaled/A09',box)).rgba,data[0].rgba);
  const x=16+Math.floor(i/6)*576,y=57+i%6*190;
  for(const [j,file]of stems.entries()){
   const item=await sharp(file+'.png').extract(box).resize(175,175).png().toBuffer();
   panels.push({input:item,top:y,left:x+j*181});
  }
 }
 const label=x=>looks.map((k,i)=>'<text x="'+(x+181*i)+'" y="33" font-size="18" fill="#b2e8d8" font-family="Segoe UI">'+['A09','Sage','Pajamas'][i]+'</text>').join('');
 const graphic=Buffer.from('<svg width="1728" height="1200" xmlns="http://www.w3.org/2000/svg">'+label(16)+label(592)+label(1168)+'</svg>');
 panels.push({input:graphic,top:0,left:0});
 await sharp({create:{width:1728,height:1200,channels:3,background:'#202e30'}}).composite(panels).png().toFile(folder+'/Faces.png');
 test.same=test.observed.filter(s=>s.controlsEqual&&s.sage.max===0&&s.pajamas.max===0).length;
 test.pixels=test.observed.reduce((s,x)=>s+x.sage.pixels+x.pajamas.pixels,0);
 test.limits='This measures face stability under clothing changes with other controls held constant. The sampled ellipse excludes most of the ears, the hair ends and the collar. It includes up to 19 non-opaque edge pixels per sample at some angles. The 3D rig and the independently generated images are outside its scope.';
 test.checked=new Date();
 fs.writeFileSync(folder+'/Results.json',JSON.stringify(test,null,2));
 console.log({atRest:test.atRest,same:test.same,rows:test.observed.length,pixels:test.pixels,nonopaque:test.observed.flatMap(u=>u.uncovered).filter(v=>v>0).length});
})().catch(e=>{console.error(e);process.exitCode=1});
