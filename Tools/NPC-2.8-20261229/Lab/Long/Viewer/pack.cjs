/* Pack a local viewer without changing any rig or renderer source files.
   node Lab/Long/Viewer/pack.cjs               # draft, inside this directory
   node Lab/Long/Viewer/pack.cjs --publish     # final, uses the baked GLB */
const path=require('node:path'),fs=require('node:fs'),assert=require('node:assert/strict'),crypto=require('node:crypto');
const read=name=>fs.readFileSync(path.resolve(__dirname,name),'utf8');
const target=path.resolve(__dirname,'../../../artifacts/Depth-Long');
const final=process.argv.includes('--publish');
const draft=path.resolve(__dirname,'../rig.glb');
const file=final?path.join(target,'Iris-long.glb'):fs.existsSync(draft)?draft:path.resolve(__dirname,'../../../artifacts/Depth-Hair/Iris-depth.glb');
const binary=fs.readFileSync(file);
const {parseGlb}=require('../../Depth/viewer-core.js');
const {doc,accessor}=parseGlb(binary);
const anim=doc.animations[0];
const frames=Math.max(...anim.samplers.map(s=>doc.accessors[s.input].count));
const fps=frames===900?30:24;
const names=doc.skins[0].joints.map(i=>doc.nodes[i].name);
const groups=names.filter(k=>/^Long\.\d+\.09$/.test(k));
const count=names.length;
if(final){
 assert.equal(frames,900);
 assert.equal(groups.length,20);
 assert.equal(doc.skins.length,1);
}
assert(count<=256);
let duration=0;
const start=Math.min(...anim.samplers.map(s=>accessor(s.input)[0]));
for(const s of anim.samplers){
 assert(['LINEAR','STEP'].includes(s.interpolation));
 const times=accessor(s.input);
 duration=Math.max(duration,times.at(-1));
 if(times.length===frames)assert(times.every((v,i)=>Math.abs(v-start-i/fps)<.0001),'Animation clock mismatch');
}
assert(Math.abs(duration-start-(frames-1)/fps)<.0001);
const base=read('../../Depth/viewer-core.js');
const cut=base.indexOf('function encodeGlb(');
assert(cut>0);
const core=base.slice(0,cut);
let renderer=read('../../Hair/render.js');
for(const [old,value] of [['bone[128]','bone[256]'],['length>128','length>256'],['128*64','256*64'],
 ['WebGL 2 is unavailable. Open Iris-motion.mp4 or use Iris-pose.blend for the full controls.','O navegador precisa de WebGL 2. Abra o vídeo para ver a demonstração.']]){
 assert(renderer.includes(old));renderer=renderer.replace(old,()=>value);
}
const wind=final?require('../trace.json').map(({windX,windZ})=>Math.hypot(windX,windZ)):new Array(frames).fill(0);
const peak=Math.max(...wind)||1;
assert(wind.length===frames&&wind.every(Number.isFinite));
const scripts=[core,renderer,read('take.js'),read('app.js')].join('\n;\n');
let site=read('viewer.html');
for(const [key,text] of [['<!--STYLE-->',read('viewer.css')],['BINARY',binary.toString('base64')],['SCRIPTS',scripts],['TAKE_INFO',JSON.stringify({frames,fps,start,groups:groups.length,wind:wind.map(x=>Math.round(100*x/peak))})]]){
 const tag='__'+key+'__';
 assert.equal(site.split(tag).length,2);site=site.replace(tag,()=>text);
}
const dest=path.join(final?target:__dirname,'index.html');
fs.writeFileSync(dest,site);
const sha=f=>crypto.createHash('sha256').update(f).digest('hex');
console.log({file,bytes:binary.length,count,groups:groups.length,frames,fps,dest,source:sha(binary),page:sha(site)});
