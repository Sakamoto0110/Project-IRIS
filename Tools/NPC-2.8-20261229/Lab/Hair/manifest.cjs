/* Freeze only the independent experiment. Never write to the source rig. */
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../../artifacts/Depth-Hair');
const get=n=>fs.readFileSync(path.resolve(root,n));
const sha=n=>crypto.createHash('sha256').update(get(n)).digest('hex');
const viewer=JSON.parse(get('viewer-checks.json')),native=JSON.parse(get('BlenderHair.json'));
assert.equal(viewer.pass,true);assert.equal(viewer.checks,44);
assert.equal(sha('index.html'),viewer.html);assert.equal(sha('Iris-depth.glb'),viewer.revised);
assert.equal(sha('../Depth/Iris-depth.glb'),viewer.original);
assert.equal(sha('IrisHair.py'),native.scriptSha256);
for(const [file,hash] of Object.entries(native.delivery.sha256))assert.equal(sha(file),hash);
let checked=0;
for(const row of String(get('Performance/SHA256SUMS.txt')).trim().split(/\r?\n/)){
 const [hash,rel]=row.split('  ');assert.equal(sha('Performance/'+rel),hash);checked++;
}
for(const doc of ['README.md','BlenderHair.md','Performance/README.md']){
 for(const match of String(get(doc)).matchAll(/\]\(([^)]+)\)/g)){
   assert(fs.existsSync(path.resolve(root,path.dirname(doc),match[1])),match[1]);
 }
}
for(const name of ['spring.js','render.js','game.cjs'])assert.equal(sha('runtime/'+name),sha(path.join(__dirname,name)));
const records=fs.readdirSync(root,{recursive:true}).map(n=>n.replaceAll('\\','/')).sort().filter(n=>n!=='inventory.json'&&!n.includes('__pycache__')&&fs.statSync(path.join(root,n)).isFile()).map(n=>({file:n,bytes:fs.statSync(path.join(root,n)).size,sha256:sha(n)}));
fs.writeFileSync(path.join(root,'inventory.json'),JSON.stringify(records,null,2));
for(const r of records)assert.equal(sha(r.file),r.sha256);
console.log('Validated',records.length,'files,',records.reduce((a,b)=>a+b.bytes,0),'bytes, including',checked,'benchmark hashes.');
