/* Evaluate the actual exported glTF clip for both the video and vertex audit. */
class LongClip{
 constructor(glb){
   this.glb=glb;
   const {doc,accessor}=glb;
   this.nodes=doc.nodes.map(n=>({...n,world:new Float64Array(16)}));
   const skin=doc.skins[0];this.joints=skin.joints;this.bind=accessor(skin.inverseBindMatrices);
   this.palette=new Float32Array(skin.joints.length*16);
   this.roots=doc.scenes[doc.scene??0].nodes;
   this.animation=doc.animations[0].channels.map(c=>{
      const s=doc.animations[0].samplers[c.sampler],values=accessor(s.output),key=c.target.path,times=accessor(s.input);
      const count=times.length,dim=values.length/count;
      if(![2,900,1].includes(count))throw Error('Unexpected key count '+count);
      return {values,key,node:this.nodes[c.target.node],dim,count};
   });
   this.pose(0);
 }
 pose(frame){
   const {nodes,joints}=this;
   for(const {node,key,dim,count,values} of this.animation){
     const i=count===900?frame*dim:0;
     node[key]=values.subarray(i,i+dim);
   }
   function visit(i,parent){
     const node=nodes[i];
     times(parent,trs(node.translation,node.rotation,node.scale),node.world);
     for(const child of node.children||[])visit(child,node.world);
   }
   for(const i of this.roots)visit(i,trs());
   for(let j=0;j<joints.length;j++)times(nodes[joints[j]].world,this.bind.subarray(16*j,16*j+16),this.palette.subarray(16*j,16*j+16));
 }
}
if(typeof module==='object'&&module.exports)module.exports=LongClip;
