/** Inline the local rig and code so the interaction works on file://. */
const fs=require('node:fs'),path=require('node:path');
const pub=path.resolve(__dirname,'../../artifacts/Depth');
const local=p=>fs.readFileSync(path.join(__dirname,p),'utf8');
const bytes=fs.readFileSync(path.join(pub,'Iris-depth.glb'));
let site=local('viewer.html');
for(const [key,val] of Object.entries({
   '/* __STYLE__ */':local('viewer.css'),
   '__BINARY__':bytes.toString('base64'),
   '__NATIVE__':JSON.stringify(JSON.parse(local('proofs/viewer-calibration.json'))),
   '__GRIPS__':JSON.stringify(JSON.parse(local('proofs/viewer-grips.json'))),
   '/* __CORE__ */':local('viewer-core.js'),
   '/* __VIEW__ */':local('viewer-render.js')+'\n'+local('viewer-app.js')
}))site=site.replace(key,()=>val);
const target=process.argv.includes('--publish')?pub:path.join(__dirname,'proofs');
fs.writeFileSync(path.join(target,'index.html'),site);
console.log('Packed',bytes.length,'bytes in',Buffer.byteLength(site),'bytes of offline HTML');
