/** Audit the completed local directory and all relative links in its README. */
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const assert=require('node:assert/strict'),pub=path.resolve(__dirname,'../../artifacts/Depth');
const read=name=>fs.readFileSync(path.join(pub,name));
const json=name=>JSON.parse(read(name));
const digest=bytes=>crypto.createHash('sha256').update(bytes).digest('hex');
const links=Array.from(read('README.md').toString().matchAll(/\]\(([^)]+)\)/g),m=>m[1]);
for(const file of links)assert(fs.existsSync(path.resolve(pub,file)),file);
const html=read('index.html').toString();
const embedded=Buffer.from(html.match(/<script id="file" type="application\/octet-stream">([^<]+)<\/script>/)[1],'base64');
assert.equal(digest(embedded),digest(read('Iris-depth.glb')));
for(const file of ['free-control','sliders','stress','roundtrip','viewer-audit','viewer-checks','viewer-snapshot','recovery-audit','movie-review']){
 assert.equal(json(file+'.json').passed,true,file);
}
for(const file of ['collision-blend','collision-glb']){
 const scan=json(file+'.json');
 assert.equal(scan.sampled,292);
 assert.equal(scan.pairs,44);
 assert.equal(Object.keys(scan.intersections).length,0);
}
for(const [file,hash] of Object.entries(json('roundtrip.json').sha256))assert.equal(digest(read(file)),hash);
assert.equal(json('movie.json').frames,292);
const files=fs.readdirSync(pub,{recursive:true}).map(s=>s.replaceAll('\\','/')).filter(s=>fs.statSync(path.join(pub,s)).isFile()&&s!=='inventory.json').sort();
const items=files.map(file=>{
 const bytes=read(file);
 const record={file,bytes:bytes.length,sha256:digest(bytes)};
 if(file.endsWith('.png')){
   assert.equal(bytes.readUInt32BE(0),0x89504e47,file);
   record.width=bytes.readUInt32BE(16);record.height=bytes.readUInt32BE(20);record.alpha=bytes[25]===6;
   if(file.startsWith('renders/'))assert(record.alpha,file);
 }
 return record;
});
const result={files:items.length,totalBytes:items.reduce((n,p)=>n+p.bytes,0),relativeLinksChecked:links.length,
   embeddedGlbMatches:true,passingNativeAndViewerChecks:true,items};
fs.writeFileSync(path.join(pub,'inventory.json'),JSON.stringify(result,null,2));
console.log('Verified',result.files,'files',result.totalBytes,'bytes',links.length,'relative links.');
