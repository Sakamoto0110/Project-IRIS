/* Assemble the two rigs in a single offline viewer, retaining the v1 UI and pose format.
 * node Lab/Hair/Viewer/pack.cjs                 # draft in this folder
 * node Lab/Hair/Viewer/pack.cjs --publish       # only with both production assets
 */
'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../../..');
const from=path.join(root,'Lab','Depth'),to=path.join(root,'artifacts','Depth-Hair');
const load=name=>fs.readFileSync(path.join(from,name),'utf8');
const extra=name=>fs.readFileSync(path.join(__dirname,name),'utf8');
const publish=process.argv.includes('--publish');
const prototype=path.join(__dirname,'..','proofs','Iris-depth.glb');
const current=!publish&&fs.existsSync(prototype)?prototype:path.join(to,'Iris-depth.glb');
const renderer=path.join(__dirname,'..','render.js'),spring=path.join(__dirname,'..','spring.js');
const previous=fs.readFileSync(path.join(root,'artifacts','Depth','Iris-depth.glb'));
const hasNew=fs.existsSync(current),hasRenderer=fs.existsSync(renderer);
const revised=hasNew?fs.readFileSync(current):previous;
const code=hasRenderer?fs.readFileSync(renderer,'utf8'):load('viewer-render.js');
const hasSpring=fs.existsSync(spring);
const ready=hasNew&&hasRenderer&&hasSpring&&/\buseOriginal\s*\(/.test(code)&&!previous.equals(revised);
if(publish&&!ready)throw Error('Publication requires the revised model, spring solver and dual-model renderer.');
const {parseGlb,IrisModel,NO_EDIT}=require(path.join(from,'viewer-core.js'));
const native=JSON.parse(load('proofs/viewer-calibration.json')),grips=JSON.parse(load('proofs/viewer-grips.json'));
const readModel=b=>new IrisModel(parseGlb(new Uint8Array(b)),grips,native);
const before=readModel(previous),after=readModel(revised);
const names=m=>m.joints.map(i=>m.doc.nodes[i].name);
const oldNames=names(before),newNames=names(after),links=oldNames.map(name=>newNames.indexOf(name));
assert(links.every(i=>i>=0),'An original joint is missing from the revised model.');
assert.equal(new Set(newNames).size,newNames.length,'Duplicate joint name');
const animatedHair=newNames.some(k=>/^Hair\.\d+\.A$/.test(k));
if(publish)assert(animatedHair,'Hair joints required for publication');
const layout=m=>m.doc.meshes.filter(q=>q.extras?.targetNames?.length).map(q=>[q.name,q.extras.targetNames]);
assert.deepEqual(layout(before),layout(after),'Facial channels changed unexpectedly.');
const solver=hasSpring&&animatedHair?fs.readFileSync(spring,'utf8'):extra('draft-signal.js');
for(const frame of [1,35,73,148,231,292]){
 before.pose(frame,NO_EDIT());after.pose(frame,NO_EDIT());
 let largest=0;
 for(const [i,j]of links.entries())for(let k=0;k<16;k++)largest=Math.max(largest,Math.abs(before.palette[i*16+k]-after.palette[j*16+k]));
 assert(largest<.0001,'Different bone maps at frame '+frame+' ('+largest+')');
}
const change=(str,targets)=>{
 for(const [needle,fragment] of targets){
   const first=str.indexOf(needle);
   if(first<0||first!==str.lastIndexOf(needle))throw Error('Viewer contract changed around '+needle.slice(0,68));
   str=str.slice(0,first)+fragment+str.slice(first+needle.length);
 }
 return str;
};
const entry=extra('compare.js')+(!ready?'\n // This proof compares only the original when neither revised input is available.\n':'');
const draft=ready?'':"if(typeof display.useOriginal!=='function')display.useOriginal=()=>{};";
const base=load('viewer-app.js').replace(/\r/g,'');
const timing=base.slice(base.indexOf(' function draw(){'),base.indexOf(' function jump(f){'));
assert(timing.length>800,'Could not identify original draw and playback functions.');
const app=change(base,[
 [timing,extra('motion.js')+'\n'],
 ["document.addEventListener('visibilitychange',()=>{if(document.hidden)setPlay(false);});",''],
 ["current,edit,camera:{","current,edit,hair:{...hairSettings},camera:{"],
 ["unpin();edit=settings;",`stopDemo();
     const reset={active:true,strength:1,wind:0};
     if(record.hair){
       reset.strength=read(record.hair.strength,0,1.5);
       reset.wind=read(record.hair.wind,-1,1);
       reset.active=record.hair.active!==false;
     }
     hairSettings=reset;syncHair();
     unpin();edit=settings;`],
 ["edit=NO_EDIT();syncAll();refresh();","stopDemo();edit=NO_EDIT();syncAll();resetHair();refresh();"],
 ["const source=$('#file');\n const glb=parseGlb(Uint8Array.from(atob(source.textContent.trim()),c=>c.charCodeAt(0)));source.remove();\n const model=new IrisModel(glb,fingerLibrary,nativeControls),display=new Display($('#mesh'),model);",entry+'\n '+draft],
 ['playing=false,current=35','playing=false,current=1'],
 ['yaw:-20,tilt:3,center:[0,.88,0],zoom:1','yaw:32,tilt:3,center:[0,.88,0],zoom:4.58'],
 ['turn:[-24,3]','turn:[32,3]'],
 ["active='hand.R',focus=null","active='hand.R',focus='face'"],
 ["if(focus){c.zoom=1;c.center=[0,.88,0];focus=null;}","if(focus==='active'){c.zoom=1;c.center=[0,.88,0];focus=null;}"],
 ["c.zoom=focus==='face'?4.3:5.1","c.zoom=focus==='face'?4.58:5.1"],
 ["$('#save').onclick=()=>{","$('#save').onclick=()=>{\n   if(viewOriginal)return;"],
 ["setPlay(false);draw();\n   const name=","setPlay(false);draw(performance.now(),true);\n   const name="],
 ["'Iris-view-'+String(current)","'Iris-'+(viewOriginal?'antes':'depois')+'-'+String(current)"],
 ["'Iris-pose-'+String(current)","'Iris-bob-'+String(current)"],
 ["draw();new ResizeObserver(refresh).observe(scene);","chooseHair(false);draw();new ResizeObserver(refresh).observe(scene);"]
]);
const selector=[
 '<div class="hairToolbar" role="group" aria-label="Comparar cabelo">',
 ' <span>Cabelo</span>',
 ' <div class="hairSwitch">',
 '  <button id="before" data-hair="before" type="button" aria-pressed="false" aria-controls="mesh" title="Ver o cabelo original · B">Antes</button>',
 '  <button id="after" data-hair="after" type="button" aria-pressed="true" aria-controls="mesh" title="Ver o novo cabelo · B">Depois</button>',
 ' </div>',
 ' <span id="hairStatus" role="status" aria-live="polite" class="assist"></span>',
 '</div>'
].join('\n');
let site=change(load('viewer.html'),[
 ['<title>Iris · Estúdio de poses 3D</title>','<title>Iris · Cabelo em 3D'+(ready?'':' · TESTE DE INTERFACE')+'</title>'],
 ['<div class="spacer"></div>','<div class="spacer"></div>\n '+selector+'\n <div class="spacer fill"></div>'],
 ['<button data-focus="face">','<button class="on" data-focus="face">'],
 ['value="35" aria-label="Quadro da animação"','value="1" aria-label="Quadro da animação"'],
 ['035 / 292','001 / 292'],
 ['<footer>A referência','<footer>Use B para alternar entre os cabelos sem mover a câmera. O PNG mostra a versão selecionada. O GLB é salvo com o cabelo novo. A referência'],
 ['<aside>','<aside>\n'+extra('hair-controls.html')],
 ['/* __STYLE__ */',load('viewer.css')+'\n'+extra('compare.css')+'\n'+extra('motion.css')],
 ['__BINARY__</script>',revised.toString('base64')+'</script>\n<script id="original" type="application/octet-stream">'+previous.toString('base64')+'</script>'],
 ['__NATIVE__',JSON.stringify(native)],['__GRIPS__',JSON.stringify(grips)],
 ['/* __CORE__ */',load('viewer-core.js')+'\n;'+solver+'\n;'], ['/* __VIEW__ */',code+'\n'+app]
]);
const target=path.join(publish?to:__dirname,'index.html');
fs.writeFileSync(target,site);
const sha=x=>crypto.createHash('sha256').update(x).digest('hex');
console.log(JSON.stringify({target,ready,animatedHair,source:hasNew?current:null,joints:newNames.length,bytes:Buffer.byteLength(site),inputs:{before:sha(previous),after:sha(revised),renderer:sha(code),spring:sha(solver)}}));
