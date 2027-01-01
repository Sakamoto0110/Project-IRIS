'use strict';
const {fs,sharp}=require('./runtime.cjs');
const {clean}=require('./islands.cjs');
(async()=>{
 const file='artifacts/wardrobe/pajamas/top.png';
 const {data,info}=await sharp(file).ensureAlpha().raw().toBuffer({resolveWithObject:true});
 clean(data,info.width,info.height);
 fs.writeFileSync(file,await sharp(data,{raw:info}).png().toBuffer());
})();
