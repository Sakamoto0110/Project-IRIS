/* Standalone offline adapter for this Iris rig. Run "node game.cjs" for a
 * two-second smoke test. One actor owns its animation state and solver.
 * A host renders the corresponding skinned mesh with the returned palette.
 */
'use strict';
const fs=require('node:fs'),path=require('node:path');
const Hair=require('./spring.js');
const {IrisModel,parseGlb,NO_EDIT}=require('./viewer-core.js');
const grips=require('./viewer-grips.json'),calibration=require('./viewer-calibration.json');
const files=['Iris-depth','Iris-game','Iris-distance','Iris-crowd'];
function create(level=1){
  if(!files[level])throw RangeError('Expected detail level 0 to 3');
  const bytes=fs.readFileSync(path.join(__dirname,'..',files[level]+'.glb'));
  const model=new IrisModel(parseGlb(bytes),grips,calibration);
  const hair=new Hair(model);
  const pose=NO_EDIT();
  return {model,pose,hair,
    sample(frame,seconds,{baked=false,strength=1,wind=0}={}){
      model.pose(frame,pose);
      if(baked)hair.reset();
      else hair.step(seconds,{strength,wind});
      return model.palette;
    }
  };
}
module.exports={create};
if(require.main===module){
  const actor=create(1);
  let peak=0;
  for(let i=0;i<120;i++){
    actor.pose.body.yaw=30*Math.sin(Math.PI*i/30);
    const bones=actor.sample(1,1/60);
    if(!bones.every(Number.isFinite))throw Error('Invalid joint transform');
    peak=Math.max(peak,actor.hair.deflection);
  }
  if(peak<.01)throw Error('No response to turning');
  console.log('Active guides',actor.hair.chains.length,'Peak deflection (degrees)',(peak*180/Math.PI).toFixed(2));
}
