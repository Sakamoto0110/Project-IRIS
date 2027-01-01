'use strict';
const {start,fs,path,sharp}=require('./browser.cjs');
const {pathToFileURL,fileURLToPath}=require('node:url');
const folder='artifacts/benchmarks/Gallery';
fs.mkdirSync(folder,{recursive:true});
(async()=>{
 const {page:p,capture,browser,errors,network,ready}=await start(1366,800,1.25);
 const links=new Set(),bad=[],previews=[],checks=[];
 const verify=(id,result)=>{checks.push([id,result]);if(!result)bad.push(id)};
 const opt=id=>'[data-option="'+id+'"]',tab=id=>'[data-id="'+id+'"]';
 p.setDefaultTimeout(4500);
 try{
  await p.goto(pathToFileURL(path.resolve('artifacts/index.html')).href);
  const inspect=async id=>{
   const result=await p.evaluate(async()=>{
    const pics=Array.from(document.querySelectorAll('#hero,#edge')).filter(x=>!x.hidden);
    const dimensions=await Promise.all(pics.map(async im=>{try{await im.decode()}catch{}return [im.src,im.naturalWidth,im.naturalHeight]}));
    const a=Array.from(document.links,link=>link.href);
    return {dimensions,a};
   });
   result.a.forEach(url=>links.add(url));previews.push([id,...result.dimensions]);
   for(const [src,w,h] of result.dimensions){links.add(src);verify(id+' loaded '+src.split('/').pop(),Boolean(w&&h))}
   if(id.startsWith('compare-')) verify(id+' paired',result.dimensions.length===2&&result.dimensions.every(d=>d[1]===2048&&d[2]===3072));
  };
  const variants=()=>p.locator('.chooser button').evaluateAll(e=>e.map(b=>b.dataset.option));
  const click=async s=>{await p.click(s);verify('active '+s,await p.getAttribute(s,'aria-pressed')==='true')};
  const sweep=async tag=>{for(const id of await variants()){if(process.argv.includes('--partial')&&['deep','turn'].includes(id))continue;await click(opt(id));await inspect(tag+'-'+id)}};
  const size=async(w,h,tag)=>{
   await p.setViewportSize({width:w,height:h});await ready();
   const ok=await p.evaluate(()=>{
    const v=document.querySelector('#viewer').getBoundingClientRect(),stage=document.querySelector('.stage').getBoundingClientRect();
    return v.height>270&&v.width>180&&v.left>=stage.left&&v.right<=stage.right&&v.bottom<=stage.bottom&&document.documentElement.scrollWidth<=innerWidth&&Array.from(document.querySelectorAll('.under,#tabs,nav')).every(e=>e.scrollWidth<=e.clientWidth+1);
   });verify('layout '+w+' '+tag,ok);await capture(tag,folder);
  };
  await p.evaluate(async()=>{const im=new Image();im.src='../upscaled/Stage.png';await im.decode()});
  await inspect('first');await size(1366,800,'Home');
  for(const id of ['light','dark','check','stage'])await click('[data-material="'+id+'"]');
  await sweep('motion');
  await click(tab('poses'));await size(955,658,'Wardrobe');
  for(const id of ['base','sage','pajamas']){await click(opt(id));await sweep(id)}
  await click(tab('compare'));await size(1366,800,'Compare');
  const b=await p.locator('#viewer').boundingBox();
  await p.mouse.move(b.x+b.width/2,b.y+80);await p.mouse.down();await p.mouse.move(b.x+b.width*0.76,b.y+80);await p.mouse.up();
  verify('wipe at 76%',Math.abs(Number(await p.inputValue('#split'))-76)<2);
  for(const id of ['api','local']){await click(opt(id));await sweep('compare-'+id)}
  await click(tab('blender'));await size(1040,670,'Blender');await sweep('blender');
  if(!process.argv.includes('--partial'))await size(1366,800,'Depth');
  await click(tab('motion'));await click(opt('finger'));await size(390,844,'Narrow');
  for(const url of links){
   if(!url.startsWith('file:')){bad.push('External URL '+url);continue}
   const fp=fileURLToPath(url);
   if(!fs.existsSync(fp)||!fs.statSync(fp).size&&!fs.statSync(fp).isDirectory())bad.push('Unresolved '+fp);
  }
  verify('offline',!network.length);verify('no console errors',!errors.length);
 }finally{await browser.close()}
 const out={checked:new Date().toISOString(),partial:process.argv.includes('--partial'),checks:checks.length,previews:previews.length,links:links.size,errors,bad,network,shown:previews};
 fs.writeFileSync(folder+'/results.json',JSON.stringify(out,null,2));delete out.shown;console.log(out);
 if(bad.length)process.exitCode=1;
})().catch(e=>{console.error(e);process.exitCode=1});
