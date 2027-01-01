/** Compare exported neutral face cross-sections in the Iris authoring frame. */
'use strict';
const fs = require('node:fs'), path = require('node:path');
const assert = require('node:assert/strict');
const {parseGlb}=require('../generator/viewer/viewer-core.js');
function head(dir) {
  const {doc,accessor}=parseGlb(fs.readFileSync(path.join(dir,'actor.glb')));
  const recipe=JSON.parse(fs.readFileSync(path.join(dir,'recipe.json'),'utf8'));
  const mesh=doc.meshes.find(m=>m.name.startsWith('01 '));
  assert.ok(mesh);
  const prim=mesh.primitives.find(p=>/\/ skin( face)?$/.test(doc.materials[p.material].name));
  const vertices=accessor(prim.attributes.POSITION);
  const scale=recipe.heightCm*.01/1365;
  function width(row) {
    let left=Infinity,right=-Infinity;
    for(let i=0;i<vertices.length;i+=3){
      if(Math.abs((1465-vertices[i+1]/scale)-row)>.003)continue;
      left=Math.min(left,vertices[i]);right=Math.max(right,vertices[i]);
    }
    assert.ok(right>left,'Missing section '+row);
    return Number(((right-left)/scale).toFixed(2));
  }
  return {vertices,width};
}
const [oldPath,newPath,control]=process.argv.slice(2);
const old=head(oldPath),updated=head(newPath),iris=head('artifacts/iris');
assert.deepEqual(iris.vertices,head(control).vertices,'Iris head geometry changed');
const widths=[205,222,238,247,258,267,270].map(row=>({
  row,previous:row===270?null:old.width(row),
  current:row===267?null:updated.width(row),
  iris:row===267?null:iris.width(row)
}));
for(const row of [205,222])assert.equal(old.width(row),updated.width(row));
for(const row of [247,258,270])assert.ok(Math.abs(iris.width(row)-updated.width(row))<.05);
assert.ok(updated.width(258)>old.width(258)+7);
console.log(JSON.stringify({irisVerticesUnchanged:true,units:'authoring pixels',widths},null,2));
