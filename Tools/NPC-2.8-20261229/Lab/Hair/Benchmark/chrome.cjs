/* Offline, disposable Chrome launch. The production viewer requests low-power
   WebGL 2, so the test and the renderer probe do the same. */
'use strict';
const fs=require('node:fs'),path=require('node:path');
const {chromium}=require(require.resolve('playwright',{paths:[__dirname,path.dirname(path.dirname(process.execPath))]}));
const tmp=path.join(__dirname,'temp');
fs.mkdirSync(tmp,{recursive:true});
process.env.TEMP=process.env.TMP=tmp;
const flags=['--disable-background-networking','--disable-component-update','--disable-sync','--no-first-run','--disable-default-apps','--disable-breakpad','--disable-extensions','--enable-webgl','--disable-gpu-shader-disk-cache','--disable-crash-reporter'];
const choices=[['default',[]],['ANGLE D3D11',['--use-angle=d3d11','--enable-gpu']],['SwiftShader',['--use-angle=swiftshader','--enable-unsafe-swiftshader']]];
function details(){
 const canvas=document.createElement('canvas');
 const gl=canvas.getContext('webgl2',{alpha:true,antialias:false,preserveDrawingBuffer:true,powerPreference:'low-power'});
 if(!gl)return null;
 const ext=gl.getExtension('WEBGL_debug_renderer_info');
 const renderer=ext?gl.getParameter(ext.UNMASKED_RENDERER_WEBGL):gl.getParameter(gl.RENDERER);
 const meta={renderer,vendor:ext?gl.getParameter(ext.UNMASKED_VENDOR_WEBGL):gl.getParameter(gl.VENDOR),
   webgl:gl.getParameter(gl.VERSION),timerAvailable:!!gl.getExtension('EXT_disjoint_timer_query_webgl2'),
   maxUniformVectors:gl.getParameter(gl.MAX_VERTEX_UNIFORM_VECTORS),software:/swiftshader|llvmpipe|software|basic render/i.test(renderer),
   clockResolutionMs:null};
 const begin=performance.now();let sample=0;while(!sample)sample=performance.now()-begin;meta.clockResolutionMs=sample;
 gl.getExtension('WEBGL_lose_context')?.loseContext();return meta;
}
async function launch(){
 const rejects=[];
 for(const [strategy,extra]of choices){
  let browser;
  try{
   browser=await chromium.launch({headless:true,executablePath:process.env.IRIS_CHROME||path.join(process.env.ProgramFiles||'C:/Program Files','Google/Chrome/Application/chrome.exe'),
     downloadsPath:tmp,args:[...flags,...extra]});
   const context=await browser.newContext({offline:true,viewport:{width:1024,height:768},acceptDownloads:false});
   const page=await context.newPage();
   const requested=[];
   context.on('request',r=>{if(/^https?:/i.test(r.url()))requested.push(r.url().split('/')[2])});
   const meta=await page.evaluate(details);
   if(meta&&(!meta.software||strategy==='SwiftShader')){
    return {browser,context,page,requested,metadata:{strategy,chrome:browser.version(),...meta,rejects}};
   }
   rejects.push([strategy,meta?.renderer||'No WebGL2']);
  }catch(e){rejects.push([strategy,String(e.message).split('\n')[0]])}
  await browser?.close();
 }
 throw Error('No graphics context '+JSON.stringify(rejects));
}
module.exports={launch};
if(require.main===module)(async()=>{const g=await launch();console.log(g.metadata);await g.browser.close()})().catch(e=>{console.error(e);process.exitCode=1});
