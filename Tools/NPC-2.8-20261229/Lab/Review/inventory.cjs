/* Hash only deliverables and direct inputs. Run after every long test has stopped. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),crypto=require('node:crypto');
const root=path.resolve(__dirname,'../..');process.chdir(root);
const verify=process.argv.includes('--verify'),preview=process.argv.includes('--preview');
const manifest='artifacts/reports/Inventory.json',summary='artifacts/reports/Session.json';
const read=p=>JSON.parse(fs.readFileSync(p,'utf8').replace(/^\uFEFF/,''));
const hash=p=>crypto.createHash('sha256').update(fs.readFileSync(p)).digest('hex');
const list=[],bad=[],docs=[],counts={};
function visit(p){
 const s=fs.lstatSync(p);
 if(s.isSymbolicLink())throw Error('Unexpected link '+p);
 if(s.isDirectory()){for(const e of fs.readdirSync(p).sort())visit(p+'/'+e);return}
 if(!s.isFile()||p===manifest)return;
 const key=p.startsWith('artifacts/')?p.split('/').slice(0,2).join('/'):p.split('/')[0];
 counts[key]??={count:0,bytes:0};counts[key].count++;counts[key].bytes+=s.size;
 if(s.size===0&&!p.endsWith('.log'))bad.push('empty '+p);
 if(p.endsWith('.md'))docs.push(p);
 if(p.endsWith('.json'))try{read(p)}catch(e){bad.push('json '+p)}
 list.push({path:p,bytes:s.size,sha256:hash(p)});
}
for(const dir of ['README.md','experiment.json','artifacts','sources','manifests','requests','generated','upscaled'])visit(dir);
let links=0;
for(const p of docs){
 const content=fs.readFileSync(p,'utf8');
 for(const m of content.matchAll(/\]\(([^)]+)\)/g)){
  if(/^(https?:|#|mailto:)/.test(m[1]))continue;
  const target=path.resolve(path.dirname(p),decodeURIComponent(m[1].split('#')[0]));
  if(!target.startsWith(root+path.sep)||!fs.existsSync(target))bad.push(p+' -> '+m[1]);
  links++;
 }
}
const bytes=list.reduce((n,f)=>n+f.bytes,0);
if(verify){
 const saved=read(manifest);
 if(saved.files.length!==list.length)bad.push('size');
 for(const [i,file]of list.entries())if(file.path!==saved.files[i]?.path||saved.files[i]?.sha256!==file.sha256)bad.push('changed '+file.path);
}else if(!preview&&!bad.length){
 if(read(summary).status!=='complete')throw Error('Session is still open');
 fs.writeFileSync(manifest,JSON.stringify({date:new Date().toISOString(),algorithm:'SHA-256',scope:'Deliverables, sources and image-generation records only. Inventory excludes its own file and experimental working data.',counts,links,bytes,files:list},null,2)+'\n');
}
console.log({files:list.length,docs:docs.length,links,bytes,verify,preview,problems:bad.slice(0,20),totalIssues:bad.length});
if(bad.length)process.exitCode=1;
