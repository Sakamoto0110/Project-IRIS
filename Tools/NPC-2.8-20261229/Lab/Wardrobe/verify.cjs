// Offline wardrobe checks using the shared kinematics and renderer.
'use strict';
const {root,fs,path,canvas,source,destination,garments,baseAtlas}=require('./lib.cjs');
const {pose,loadSets,render,probes}=require('./proof.cjs');
const {components}=require('./components.cjs');
const {Rig}=require('../Body/runtime.cjs');
const assert=require('node:assert/strict');
const hash=name=>require('node:crypto').createHash('sha256').update(fs.readFileSync(name)).digest('hex');
const required=['top','hips',...['upper','sleeve','fore','thigh','shin','foot'].flatMap(part=>[part+'R',part+'L'])].sort();
const excluded=['hairFace','earR','earL','handR','handL','tail'];
const landmarks=['neck','spine','hip',...['shoulder','elbow','wrist','hip','knee','ankle'].flatMap(j=>[j+'R',j+'L'])];
const links=['R','L'].flatMap(s=>[['shoulder','elbow'],['elbow','wrist'],['hip','knee'],['knee','ankle']].map(([a,b])=>[a+s,b+s]));
const width=1024,height=1024;
function measure(body,set,full){
  const c=canvas(width,height);
  c.setTransform(.5,0,0,.5,256,128);
  const {p}=Rig.draw(c,body,set);
  const pixels=c.getImageData(0,0,width,height).data;
  const alpha=(x,y)=>pixels[(Math.floor(y*.5+128)*width+Math.floor(x*.5+256))*4+3]||0;
  let minimum=255,linkMinimum=255;
  const gaps=[];
  for(const id of landmarks){
    const [x,y]=p[id];
    for(let dx=-4;dx<=4;dx+=2)for(let dy=-4;dy<=4;dy+=2){
      if(dx*dx+dy*dy>16)continue;
      const value=alpha(x+dx,y+dy);
      minimum=Math.min(minimum,value);
      if(value<220)gaps.push(id);
    }
  }
  for(const [a,b] of links){
    const [x,y]=p[a],[u,v]=p[b];
    for(let i=1;i<21;i++){
      const t=i/21;
      const value=alpha((1-t)*x+t*u,(1-t)*y+t*v);
      linkMinimum=Math.min(linkMinimum,value);
      if(value<220)gaps.push(a+'-'+b);
    }
  }
  const result={jointMinimum:minimum,linkMinimum,gaps:[...new Set(gaps)]};
  if(full){
    const {items}=components(pixels,width,height,64);
    result.connectedRegions=items.filter(item=>item.size>=36).length;
    result.minorFragments=items.slice(1).filter(item=>item.size<36).reduce((sum,it)=>sum+it.size,0);
    result.minorBounds=items.slice(1).filter(item=>item.size<36).map(item=>item.rect);
    result.otherRegions=items.filter(item=>item.size>=36).slice(1);
  }
  return result;
}
function difference(a,b,[x,y,w,h]){
  const aa=a.getImageData(x*2,y*2,w*2,h*2).data;
  const bb=b.getImageData(x*2,y*2,w*2,h*2).data;
  let changed=0,peak=0,total=0;
  for(let i=0;i<aa.length;i+=4){
    const delta=Math.max(Math.abs(aa[i]-bb[i]),Math.abs(aa[i+1]-bb[i+1]),Math.abs(aa[i+2]-bb[i+2]),Math.abs(aa[i+3]-bb[i+3]));
    if(delta>0)changed++;
    total+=delta;peak=Math.max(peak,delta);
  }
  return {changed,peak,meanMaximumChannelDelta:+(total/(w*h*4)).toFixed(3)};
}
async function main(){
  const set=await loadSets();
  const base=render(set,'base','neutral',2);
  for(const [key,id] of Object.entries(garments)){
    const folder=destination(key),atlas=JSON.parse(fs.readFileSync(path.join(folder,'atlas.json'),'utf8'));
    assert.equal(atlas.reference,id);
    assert.equal(atlas.scale,baseAtlas.scale);
    assert.deepEqual(atlas.stage,baseAtlas.stage);
    assert.deepEqual(Object.keys(atlas.parts).sort(),required);
    const report={input:id,inputHash:hash(path.join(root,'upscaled',id+'-alpha.png')),
      atlasHash:hash(path.join(folder,'atlas.json')),rigHash:hash(path.join(root,'artifacts/Iris/lib/rig.js')),
      inherited:excluded,parts:{},poses:{},sweep:{frames:0,errors:[]}};
    for(const name of required){
      const value=atlas.parts[name],img=set[key][name].image;
      assert.deepEqual(value.origin,baseAtlas.parts[name].origin);
      const [x,y,w,h]=value.rect;
      assert.deepEqual([img.width,img.height],[w*2,h*2]);
      assert.ok(x>=0&&y>=0&&x+w<=1024&&y+h<=1536);
      const c=canvas(img.width,img.height);
      c.drawImage(img,0,0);
      const {items}=components(c.getImageData(0,0,img.width,img.height).data,img.width,img.height,12);
      assert.equal(items.length,1,name);
      assert.ok(items[0].size>5000,name);
      report.parts[name]={nontransparentPixels:items[0].size,connectedComponents:items.length,hash:hash(path.join(folder,value.file))};
    }
    for(const name of excluded)assert.ok(!set[key][name]);
    const data=await source(id);
    const master=canvas(2048,3072);master.drawImage(data.image,0,0);
    const neutral=render(set,key,'neutral',2);
    const preserved={head:[375,57,257,214],face:[435,151,143,128],neck:[488,301,43,13],
      handR:[332,773,38,73],handL:[639,778,38,73],tail:[686,491,90,168]};
    report.original={};
    for(const [name,roi] of Object.entries(preserved)){
      const result=difference(neutral,base,roi);
      report.original[name]={roi,...result};
    }
    for(const name of Object.keys(preserved))assert.equal(report.original[name].changed,0,name);
    report.garment={};
    for(const [name,roi] of Object.entries({collar:[458,330,100,67],shirt:[437,408,140,213],armR:[375,431,25,106],
      armL:[612,432,30,100],thighR:[407,819,58,154],thighL:[547,819,51,155],
      shinR:[397,1106,38,183],shinL:[568,1106,26,179],shoeR:[397,1392,41,64],shoeL:[565,1392,37,64]})){
      const result=difference(neutral,master,roi);
      report.garment[name]={roi,...result};
      assert.ok(result.peak<=1,name+' lost its source color');
    }
    for(const id of Rig.examples.map(e=>e.id).concat(Object.keys(probes))){
      const result=measure(pose(id,key),set,true);
      if(result.minorFragments){
        const fallback=measure(pose(id,'base'),set,true);
        assert.deepEqual(result.minorBounds,fallback.minorBounds,id+' has a new isolated fragment');
        result.sameMinorBoundsAsA09=true;
      }
      report.poses[id]=result;
    }
    for(let i=0;i<36;i++){
      const t=Math.PI*2*i/36;
      const model=pose('neutral',key);
      model.body={upperR:179*Math.sin(t),upperL:-162*Math.sin(t+.5),flexR:154*Math.cos(t+.6),flexL:-156*Math.cos(t),
        handR:92*Math.cos(t),handL:-86*Math.sin(t),thighR:47*Math.sin(t+1.2),thighL:-53*Math.sin(t+.7),
        kneeR:123*Math.sin(t*2),kneeL:-115*Math.cos(t*2),footR:72*Math.sin(t),footL:-69*Math.cos(t),
        torso:22*Math.cos(2*t),head:-22*Math.sin(2*t),hips:11*Math.sin(t),liftR:18*Math.sin(t),liftL:18*Math.cos(t)};
      const result=measure(model,set,false);
      report.sweep.frames++;
      if(result.gaps.length)report.sweep.errors.push({frame:i,...result});
    }
    fs.writeFileSync(path.join(folder,'verification.json'),JSON.stringify(report,null,2)+'\n');
    for(const [name,test] of Object.entries(report.poses)){
      assert.equal(test.connectedRegions,1,name+' contains detached pieces');
      assert.deepEqual(test.gaps,[],name+' has uncovered joints or links');
    }
    assert.deepEqual(report.sweep.errors,[]);
    console.log(key,required.length,'connected layers,',Object.keys(report.poses).length,
      'fixed poses,',report.sweep.frames,'motion probes, no gaps');
  }
}
main().catch(error=>{console.error(error);process.exitCode=1});
