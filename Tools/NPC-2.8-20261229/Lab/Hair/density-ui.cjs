/* Package the measured stills into a local, network-free A/B viewer. */
const path=require('node:path'),fs=require('node:fs');
const pub=path.resolve(__dirname,'../../artifacts/Depth-Hair');
const files=path.join(pub,'Performance');
const models={crowd:require(path.join(files,'crowd.json')).models.crowd,...require(path.join(files,'suite.json')).models};
const rows=['crowd','baseline','light','medium','dense','extreme'].map((id,i)=>{
  const m=models[id];
  return {id,name:['Multidão','Base','Jogo','Close','Denso','Extremo'][i],
    threads:m.extraLocks||0,tris:m.hairTriangles,median:m.metrics.gpuMs.p50,tail:m.metrics.gpuMs.p95,
    src:'Performance/'+id+'.png'};
});
const page=fs.readFileSync(path.join(__dirname,'density.html'),'utf8');
fs.writeFileSync(path.join(pub,'Densidade.html'),page.replace('__DATA__',JSON.stringify(rows)));
