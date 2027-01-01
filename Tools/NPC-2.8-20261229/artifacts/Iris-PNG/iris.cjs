/* Local data packaging demonstration for Iris A09, Node.js 24.
   node iris.cjs pack       Create the example from the adjacent original files.
   node iris.cjs verify     Inspect the PNG and verify the extracted GLB in memory.
   node iris.cjs unpack     Write Iris-recovered.glb without replacing an existing file.
   piXG is an experimental private chunk. Its payload is the zlib stream of
   the entire Iris GLB. Only the known local asset is accepted by this reader. */
'use strict';
const fs=require('node:fs'),path=require('node:path'),z=require('node:zlib'),crypto=require('node:crypto'),assert=require('node:assert/strict');
const file=name=>path.join(__dirname,name);
const input=file('Iris-preview.png'),mode=process.argv[2]||'verify';
const fingerprint='1af17ffbf7ff312d9b8bf8eaa378e9baba127378822f93bc0b24139151ef059f';
const sha=b=>crypto.createHash('sha256').update(b).digest('hex');
const max=32*1024*1024;
function extract(b){
 assert(b.subarray(0,8).equals(Buffer.from('89504e470d0a1a0a','hex')));
 let glb,done=false;
 for(let i=8;i<b.length;){
   const n=b.readUInt32BE(i),end=i+n+12;
   assert(end<=b.length&&!done);
   const id=b.toString('ascii',i+4,i+8);
   assert.equal(z.crc32(b.subarray(i+4,end-4)),b.readUInt32BE(end-4));
   if(id==='piXG'){
     assert(!glb);
     glb=z.inflateSync(b.subarray(i+8,end-4),{maxOutputLength:max});
   }
   if(id==='IEND')done=true;
   i=end;
 }
 assert(done&&glb,'Missing private GLB data or PNG end marker');
 assert.equal(sha(glb),fingerprint);
 assert.equal(glb.readUInt32LE(8),glb.length);
 return glb;
}
assert(['pack','verify','unpack'].includes(mode));
if(mode==='pack'){
 const png=fs.readFileSync(file('../Depth-Long/Iris-long.png')),glb=fs.readFileSync(file('../Depth-Long/Iris-long.glb'));
 const body=z.deflateSync(glb),chunk=Buffer.alloc(body.length+12);
 chunk.writeUInt32BE(body.length);chunk.write('piXG',4);body.copy(chunk,8);
 chunk.writeUInt32BE(z.crc32(chunk.subarray(4,-4)),chunk.length-4);
 assert.equal(png.toString('ascii',png.length-8,png.length-4),'IEND');
 const packageBytes=Buffer.concat([png.subarray(0,-12),chunk,png.subarray(-12)]);
 assert(extract(packageBytes).equals(glb));
 fs.writeFileSync(input,packageBytes,{flag:'wx'});
}
assert(fs.statSync(input).size<=max);
const glb=extract(fs.readFileSync(input));
if(mode==='unpack')fs.writeFileSync(file('Iris-recovered.glb'),glb,{flag:'wx'});
console.log('Verified Iris GLB,',glb.length,'bytes, SHA-256',sha(glb));
