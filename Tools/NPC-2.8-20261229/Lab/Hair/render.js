/* The viewer uploads the GLB skin directly to WebGL2 and projects depth
 * contours in a second pass. Facial morphs are applied in mesh-local space. */
const vs=`#version 300 es
precision highp float;
layout(location=0) in vec3 pos;
layout(location=1) in vec3 normal;
layout(location=2) in vec4 joints;
layout(location=3) in vec4 weights;
layout(std140) uniform IrisPose { mat4 bone[128]; };
uniform mat4 vp;
out vec3 n;
void main(){
 mat4 skin=bone[int(joints.x)]*weights.x+bone[int(joints.y)]*weights.y+
   bone[int(joints.z)]*weights.z+bone[int(joints.w)]*weights.w;
 gl_Position=vp*skin*vec4(pos,1.0);
 n=normalize(mat3(skin)*normal);
}`;
const fs=`#version 300 es
precision highp float;
uniform vec3 color;
uniform int kind;
in vec3 n;
out vec4 pixel;
void main(){
 vec3 normal=normalize(n);
 float light=dot(normal,normalize(vec3(-.31,.44,.85)));
 float edge=kind==1?.01:(kind==2?.20:.1);
 float t=smoothstep(edge-.03,edge+.05,light);
 vec3 shade=kind==1?vec3(.855,.655,.59):kind==2?vec3(.6,.63,.65):vec3(.66,.57,.60);
 vec3 coeff=mix(shade,vec3(.98),t)+.05*max(0.,light);
 coeff*=.78+.22*smoothstep(-.54,-.48,light);
 if(kind==0)coeff=vec3(1.);
 if(kind==4){
    // A soft pair of thresholds keeps the painted planes, with a dim fill
    // from above so the strands remain legible when viewed from the rear.
    float key=.75*light+.25*normal.y;
    float shadeStep=smoothstep(-.02,.16,key);
    float lit=.68+.30*shadeStep+.055*smoothstep(.5,.93,key);
    coeff=vec3(lit,lit-.09*(1.-shadeStep),lit-.025*(1.-shadeStep));
    coeff*=.67+.33*smoothstep(-.62,-.28,key);
 }

 vec3 linear=color*coeff;
 pixel=vec4(mix(linear*12.92,1.055*pow(max(linear,vec3(0.)),vec3(1./2.4))-.055,step(.0031308,linear)),1.);
}`;
const postVS=`#version 300 es
precision highp float;
out vec2 uv;
void main(){
 vec2 p=vec2(gl_VertexID==1?2.:0.,gl_VertexID==2?2.:0.);
 uv=p;gl_Position=vec4(p*2.-1.,0.,1.);
}`;
const postFS=`#version 300 es
precision highp float;
precision highp sampler2D;
uniform sampler2D diffuse;
uniform sampler2D depth;
uniform vec2 delta;
in vec2 uv;
out vec4 pixel;
void main(){
 vec4 source=texture(diffuse,uv);
 if(source.a<.5){pixel=vec4(0.);return;}
 float center=texture(depth,uv).x;
 vec2 dx=vec2(delta.x,0.),dy=vec2(0.,delta.y);
 float farther=max(max(texture(depth,uv-dx).r,texture(depth,uv+dx).r),
                   max(texture(depth,uv-dy).r,texture(depth,uv+dy).r));
 float ink=.76*smoothstep(.0019,.0058,farther-center);
 pixel=vec4(mix(source.rgb,vec3(.175,.103,.122),ink),1.);
}`;
function cameraBasis(c,w,h){
 const yaw=c.yaw*D2R,tilt=c.tilt*D2R;
 const right=[Math.cos(yaw),0,-Math.sin(yaw)];
 const look=[Math.sin(yaw)*Math.cos(tilt),Math.sin(tilt),Math.cos(yaw)*Math.cos(tilt)];
 const up=cross(look,right);
 const ppm=Math.min(h/(c.phone?2.17:2.08),w/1.17)*c.zoom;
 const x=vmul(right,2*ppm/w),y=vmul(up,2*ppm/h),z=vmul(look,-.48);
 const center=c.center;
 const vp=new Float32Array([x[0],y[0],z[0],0,x[1],y[1],z[1],0,x[2],y[2],z[2],0,-dot(center,x),-dot(center,y),-dot(center,z),1]);
 const project=p=>[w*.5+dot(vsub(p,center),right)*ppm,h*.5-dot(vsub(p,center),up)*ppm];
 return {right,up,look,vp,ppm,project};
}
class Display{
 constructor(canvas,model,original){
    const gl=canvas.getContext('webgl2',{alpha:true,antialias:false,preserveDrawingBuffer:true,powerPreference:'low-power'});
    if(!gl)throw Error('WebGL 2 is unavailable. Open Iris-motion.mp4 or use Iris-pose.blend for the full controls.');
    this.canvas=canvas;this.gl=gl;this.model=model;this.sets=[];
    const program=(v,f)=>{
      const p=gl.createProgram();
      for(const [kind,code] of [[gl.VERTEX_SHADER,v],[gl.FRAGMENT_SHADER,f]]){
         const s=gl.createShader(kind);gl.shaderSource(s,code);gl.compileShader(s);
         if(!gl.getShaderParameter(s,gl.COMPILE_STATUS))throw Error(gl.getShaderInfoLog(s));
         gl.attachShader(p,s);
      }
      gl.linkProgram(p);
      if(!gl.getProgramParameter(p,gl.LINK_STATUS))throw Error(gl.getProgramInfoLog(p));
      return p;
    };
    this.p=program(vs,fs);this.post=program(postVS,postFS);
    this.locs={};for(const name of ['vp','color','kind'])this.locs[name]=gl.getUniformLocation(this.p,name);
    if(model.joints.length>128)throw Error('Joint palette exceeds the Iris pose block.');
    this.ubo=gl.createBuffer();
    gl.bindBuffer(gl.UNIFORM_BUFFER,this.ubo);
    gl.bufferData(gl.UNIFORM_BUFFER,128*64,gl.DYNAMIC_DRAW);
    gl.uniformBlockBinding(this.p,gl.getUniformBlockIndex(this.p,'IrisPose'),0);
    gl.bindBufferBase(gl.UNIFORM_BUFFER,0,this.ubo);
    gl.useProgram(this.post);
    gl.uniform1i(gl.getUniformLocation(this.post,'diffuse'),0);
    gl.uniform1i(gl.getUniformLocation(this.post,'depth'),1);
    this.delta=gl.getUniformLocation(this.post,'delta');
    this.original=false;
    // The two cuts use the same deform skeleton. Upload a second copy of
    // the hair meshes only, then sample the original palette for either cut.
    const hairMesh=(doc,node)=>/^(04 |05 )/.test(doc.meshes[node.mesh].name);
    const remap=original?.joints.map(i=>model.joints.indexOf(model.byName[original.nodes[i].name]));
    if(original&&(remap.includes(-1)||!original.bind.every((v,i)=>Math.abs(v-model.bind[16*remap[i>>4]+(i%16)])<1e-5)))throw Error('Joint rest poses differ.');
    const toBuffer=(target,data,usage=gl.STATIC_DRAW)=>{
       const b=gl.createBuffer();gl.bindBuffer(target,b);gl.bufferData(target,data,usage);return b;
    };
    for(const srcModel of (original?[model,original]:[model])){
    const {doc,accessor}=srcModel.glb;
    for(const node of srcModel.nodes){
      if(node.mesh===undefined)continue;
      const hair=hairMesh(doc,node),before=srcModel===original;
      if(before&&!hair)continue;
      for(const primitive of doc.meshes[node.mesh].primitives){
        const vao=gl.createVertexArray();gl.bindVertexArray(vao);
        const a=primitive.attributes;
        const pos=accessor(a.POSITION);
        const dynamic=(primitive.targets||[]).map((t,index)=>{
          const raw=t.POSITION===undefined?null:accessor(t.POSITION);
          if(!raw)return null;
          let begin=0,end=raw.length;
          while(begin<end&&!raw[begin])begin++;
          while(end>begin&&!raw[end-1])end--;
          return begin<end?{index,begin,end,raw}:null;
        }).filter(Boolean);
        let xyz;
        for(const [i,key] of ['POSITION','NORMAL','JOINTS_0','WEIGHTS_0'].entries()){
          const accessorIndex=a[key],src=doc.accessors[accessorIndex];
          const values=accessor(accessorIndex);
          const buffer=toBuffer(gl.ARRAY_BUFFER,before&&key==='JOINTS_0'?values.map(v=>remap[v]):values,i===0&&dynamic.length?gl.DYNAMIC_DRAW:gl.STATIC_DRAW);
          if(i===0)xyz=buffer;
          gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,i<2?3:4,src.componentType,Boolean(src.normalized),0,0);
        }
        const idx=accessor(primitive.indices);
        toBuffer(gl.ELEMENT_ARRAY_BUFFER,idx);
        const mat=doc.materials[primitive.material],name=mat.name.slice(7);
        const kind=hair&&!before?(/^(hair honey|hair glint|hair edge|hair amber)/.test(name)?0:4):node.mesh===1||/^(skin edge|skin glow|nails|lace|hair honey|hair glint)/.test(name)?0:
          name.startsWith('skin')?1:/^(teal|navy)/.test(name)?2:3;
        this.sets.push({hair,before,vao,xyz,node,pos,dynamic,scratch:dynamic.length?new Float32Array(pos.length):null,
           color:mat.pbrMetallicRoughness.baseColorFactor.slice(0,3),kind,count:idx.length,type:doc.accessors[primitive.indices].componentType});
      }
    }
    }
    gl.bindVertexArray(null);
    this.fbo=gl.createFramebuffer();
    this.diffuse=gl.createTexture();this.depth=gl.createTexture();
    this.resize(640,640);
 }
 useOriginal(value){this.original=Boolean(value);}
 resize(w,h){
   if(this.w===w&&this.h===h)return;
   this.w=w;this.h=h;
   const gl=this.gl;
   this.canvas.width=w;this.canvas.height=h;gl.viewport(0,0,w,h);
   gl.bindFramebuffer(gl.FRAMEBUFFER,this.fbo);
   for(const [tex,type,format,channel,attachment] of [
      [this.diffuse,gl.RGBA8,gl.RGBA,gl.UNSIGNED_BYTE,gl.COLOR_ATTACHMENT0],
      [this.depth,gl.DEPTH_COMPONENT24,gl.DEPTH_COMPONENT,gl.UNSIGNED_INT,gl.DEPTH_ATTACHMENT]]){
      gl.bindTexture(gl.TEXTURE_2D,tex);gl.texImage2D(gl.TEXTURE_2D,0,type,w,h,0,format,channel,null);
      for(const [k,v] of [[gl.TEXTURE_MIN_FILTER,gl.NEAREST],[gl.TEXTURE_MAG_FILTER,gl.NEAREST],
                         [gl.TEXTURE_WRAP_S,gl.CLAMP_TO_EDGE],[gl.TEXTURE_WRAP_T,gl.CLAMP_TO_EDGE]])gl.texParameteri(gl.TEXTURE_2D,k,v);
      gl.framebufferTexture2D(gl.FRAMEBUFFER,attachment,gl.TEXTURE_2D,tex,0);
   }
   if(gl.checkFramebufferStatus(gl.FRAMEBUFFER)!==gl.FRAMEBUFFER_COMPLETE)throw Error('The GPU could not allocate the depth buffer.');
   gl.bindFramebuffer(gl.FRAMEBUFFER,null);
 }
 render(cam,pixelRatio){
   const gl=this.gl,u=this.locs;
   gl.bindFramebuffer(gl.FRAMEBUFFER,this.fbo);gl.enable(gl.DEPTH_TEST);
   gl.depthFunc(gl.LESS);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   gl.useProgram(this.p);gl.uniformMatrix4fv(u.vp,false,cam.vp);gl.bindBuffer(gl.UNIFORM_BUFFER,this.ubo);gl.bufferSubData(gl.UNIFORM_BUFFER,0,this.model.palette);
   for(const call of this.sets){
     if(call.hair && call.before!==this.original)continue;
     gl.bindVertexArray(call.vao);
     if(call.scratch){
       const out=call.scratch;out.set(call.pos);
       for(const part of call.dynamic){
          const weight=call.node.weights[part.index];
          if(weight<1e-7)continue;
          for(let j=part.begin;j<part.end;j++)out[j]+=part.raw[j]*weight;
       }
       gl.bindBuffer(gl.ARRAY_BUFFER,call.xyz);gl.bufferSubData(gl.ARRAY_BUFFER,0,out);
     }
     gl.uniform3fv(u.color,call.color);gl.uniform1i(u.kind,call.kind);
     gl.drawElements(gl.TRIANGLES,call.count,call.type,0);
   }
   gl.bindVertexArray(null);gl.bindFramebuffer(gl.FRAMEBUFFER,null);
   gl.disable(gl.DEPTH_TEST);gl.useProgram(this.post);
   gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,this.diffuse);
   gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,this.depth);
   const step=Math.max(1,pixelRatio*.72);
   gl.uniform2f(this.delta,step/this.w,step/this.h);
   gl.drawArrays(gl.TRIANGLES,0,3);
 }
}
