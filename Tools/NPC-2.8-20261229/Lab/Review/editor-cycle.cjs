/* Endurance runner for the standalone editor in file:// mode. The browser
   has no network access. Each action invokes real DOM events. */
'use strict';
const {fs,start,path}=require('./browser.cjs'),os=require('node:os'),crypto=require('node:crypto');
const [name,duration='15',rate='3']=process.argv.slice(2);
if(!name||!/^[\w-]+$/.test(name)||!(+duration>0&&+duration<=300)||!(+rate>=1&&+rate<=12))throw Error('Provide run ID, minutes and actions per second');
const out='artifacts/benchmarks/'+name,ev='evidence/'+name;
if(fs.existsSync(out))throw Error('A run with this ID already exists');
fs.mkdirSync(out,{recursive:true});fs.mkdirSync(ev,{recursive:true});
const hash=s=>crypto.createHash('sha256').update(s).digest('hex');
const files={};for(const f of ['index.html','style.css','assets/bundle.js',...fs.readdirSync('artifacts/Iris/lib').filter(k=>k.endsWith('.js')).map(k=>'lib/'+k)]){
 const content=fs.readFileSync('artifacts/Iris/'+f);files[f]=hash(content);
 if(f!=='assets/bundle.js')fs.writeFileSync(ev+'/'+path.basename(f),content);
}
for(const f of ['browser.cjs','scenarios.cjs','editor-cycle.cjs']){
 const content=fs.readFileSync('Lab/Review/'+f);files['test/'+f]=hash(content);fs.writeFileSync(ev+'/'+f,content);
}
const time=()=>new Date().toISOString(),sleep=ms=>new Promise(done=>setTimeout(done,ms));
const rec={started:time(),durationMinutes:+duration,rate:Number(rate),name,files,status:'launching',samples:[],assertions:0};
const sync=()=>{const f=out+'/result.json';fs.writeFileSync(f+'.tmp',JSON.stringify(rec,null,2));fs.renameSync(f+'.tmp',f)};
const {install}=require('./scenarios.cjs');
if(require.main===module)(async()=>{
 const {page,browser,errors,network,capture}=await start(1290,795,1.25);
 const t0=Date.now(),target=t0+Number(duration)*60000;
 let nextLog=0,seq=0,next=t0,shown=-1;
 try{
  await page.evaluate(install);rec.status='running';rec.browser=browser.version();
  while(Date.now()<target){
   if(fs.existsSync('sessions/'+name+'.stop')){rec.status='stopped';break}
   const r=await page.evaluate(()=>window.cycleRigTest.act());
   const now=Date.now();
   if(r.issues&&shown!==r.issues){shown=r.issues;await capture('issue-'+shown,out)}
   if(now>=nextLog){
    const report=await page.evaluate(()=>window.cycleRigTest.report());rec.report=report;rec.elapsedS=(now-t0)/1000;rec.checked=time();
    rec.samples.push({t:rec.elapsedS,action:report.counters.actions,jsMiB:report.jsMiB,visibleNodes:report.dom,assertions:report.counters.checks,issues:report.misses.length});
    console.log(time(),name,rec.status,report.counters.actions,'actions',report.counters.checks,'checks',report.misses.length,'misses',report.jsMiB.toFixed(1),'MiB JS');
    rec.errors=errors;rec.network=network;sync();
    if(seq%10===0)await capture('checkpoint-'+seq,ev);
    if(report.jsMiB>530||errors.length||network.length)throw Error('Health guard tripped');
    if(seq%5===2)await page.setViewportSize({width:984,height:640});
    if(seq%5===3)await page.setViewportSize({width:1330,height:815});
    nextLog=t0+(++seq)*60000;
   }
   next=Math.max(next+1000/+rate,Date.now()+3);await sleep(Math.max(1,next-Date.now()));
  }
  if(rec.status==='running')rec.status='finished';
 }catch(e){
  rec.status='failed';rec.error=e.stack;console.error(e);process.exitCode=1;
 }finally{
  rec.elapsedS=(Date.now()-t0)/1000;rec.finished=time();rec.errors=errors;rec.network=network;
  try{rec.report=await page.evaluate(()=>window.cycleRigTest.report())}catch(e){rec.closeError=e.message}
  rec.assertions=rec.report?.counters.checks;rec.pass=rec.status==='finished'&&!rec.errors.length&&!rec.network.length&&!rec.report?.misses.length;
  sync();await browser.close();console.log(rec.status,rec.assertions,rec.pass);
 }
})().catch(e=>{rec.status='failed';rec.error=e.stack;sync();console.error(e);process.exitCode=1});
