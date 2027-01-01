const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const root=path.resolve(__dirname,'../../artifacts/Depth-Long'),tests=path.join(root,'checks');
fs.mkdirSync(tests,{recursive:true});
const sha=f=>crypto.createHash('sha256').update(fs.readFileSync(f)).digest('hex');
const check={};
for(const [key,f] of Object.entries({clearance:'proofs/clearance',bake:'Bake/checks',viewer:'Viewer/proofs/checks',paths:'Viewer/proofs/paths',effect:'proofs/effect',decoded:'proofs/decoded'})){
 const source=path.join(__dirname,f+'.json');check[key]=JSON.parse(fs.readFileSync(source));
 fs.copyFileSync(source,path.join(tests,key+'.json'));
}
for(const [n,digest] of Object.entries(check.bake.sha256))assert.equal(sha(path.join(n==='motion.json'?__dirname:root,n)),digest);
const glb=sha(path.join(root,'Iris-long.glb'));
assert.equal(check.viewer.model,glb);assert.equal(check.viewer.html,sha(path.join(root,'index.html')));
assert(check.viewer.pass&&check.viewer.checks>=41&&check.paths.finite&&check.paths.samples===900);
const result=check.clearance.summary;
assert(result.sha256===glb&&result.frames===900&&['back','shoulder','front'].every(k=>result[k].violations===0));
assert(check.decoded.length===11&&check.decoded.every(q=>q.meanAbsoluteError<4));
const files=fs.readdirSync(root,{recursive:true}).map(n=>n.replaceAll('\\','/')).sort().filter(n=>n!=='inventory.json'&&fs.statSync(path.join(root,n)).isFile());
const inventory=files.map(n=>({name:n,size:fs.statSync(path.join(root,n)).size,sha256:sha(path.join(root,n))}));
for(const m of fs.readFileSync(path.join(root,'README.md'),'utf8').matchAll(/\]\(([^)]+)\)/g))assert(fs.existsSync(path.resolve(root,m[1])),m[1]);
fs.writeFileSync(path.join(root,'inventory.json'),JSON.stringify(inventory,null,2));
console.log('Verified',files.length,'files, '+result.samples+' contact samples, '+check.decoded.length+' decoded frames.');
