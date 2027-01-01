/* The viewer uploads the GLB skin directly to WebGL2 and projects depth
 * contours in a second pass. Facial morphs are applied in mesh-local space. */
const vs=`#version 300 es
precision highp float;
layout(location=0) in vec3 pos;
layout(location=1) in vec3 normal;
layout(location=2) in vec4 joints;
layout(location=3) in vec4 weights;
layout(location=4) in vec2 texcoord;
uniform mat4 bone[62];
uniform mat4 vp;
out vec3 n;
out vec2 uv;
void main(){
 mat4 skin=bone[int(joints.x)]*weights.x+bone[int(joints.y)]*weights.y+
   bone[int(joints.z)]*weights.z+bone[int(joints.w)]*weights.w;
 gl_Position=vp*skin*vec4(pos,1.0);
 n=normalize(mat3(skin)*normal);
 uv=texcoord;
}`;
const fs=`#version 300 es
precision highp float;
uniform highp sampler2D baseColor;
uniform vec4 color;
uniform float cutoff;
uniform int kind;
in vec3 n;
in vec2 uv;
out vec4 pixel;
void main(){
 vec4 albedo=color*texture(baseColor,uv);
 if(albedo.a<cutoff)discard;
 vec3 normal=normalize(n);
 float light=dot(normal,normalize(vec3(-.31,.44,.85)));
 float edge=kind==1?.01:(kind==2?.20:.1);
 float t=smoothstep(edge-.03,edge+.05,light);
 vec3 shade=kind==1?vec3(.855,.655,.59):kind==2?vec3(.6,.63,.65):vec3(.66,.57,.60);
 vec3 coeff=mix(shade,vec3(.98),t)+.05*max(0.,light);
 coeff*=.78+.22*smoothstep(-.54,-.48,light);
 if(kind==4){
   // Match the softer facial shading of the native cel material.
   coeff=mix(vec3(.74,.55,.49),vec3(.925,.835,.79),smoothstep(-.58,-.35,light));
   coeff=mix(coeff,vec3(.98),smoothstep(-.17,.16,light))+.05*max(0.,light);
 }
 if(kind==0)coeff=vec3(1.);
 vec3 linear=albedo.rgb*coeff;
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
 constructor(canvas,model){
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
    this.locs={};for(const name of ['vp','bone[0]','color','kind','cutoff'])this.locs[name]=gl.getUniformLocation(this.p,name);
    gl.useProgram(this.p);
    gl.uniform1i(gl.getUniformLocation(this.p,'baseColor'),2);
    gl.useProgram(this.post);
    gl.uniform1i(gl.getUniformLocation(this.post,'diffuse'),0);
    gl.uniform1i(gl.getUniformLocation(this.post,'depth'),1);
    this.delta=gl.getUniformLocation(this.post,'delta');
    const {doc,accessor,bin}=model.glb;
    const textures=new Map(),pending=[];
    const materialTexture=info=>{
      const id=info?.index;
      if(textures.has(id))return textures.get(id);
      const map=gl.createTexture();
      textures.set(id,map);
      gl.activeTexture(gl.TEXTURE2);
      gl.bindTexture(gl.TEXTURE_2D,map);
      // Neutral color for plain materials and the first frame during PNG decoding.
      gl.texImage2D(gl.TEXTURE_2D,0,gl.SRGB8_ALPHA8,1,1,0,gl.RGBA,gl.UNSIGNED_BYTE,new Uint8Array([255,255,255,255]));
      gl.activeTexture(gl.TEXTURE0);
      if(!info)return map;
      const texture=doc.textures[id],src=doc.images[texture.source];
      const view=doc.bufferViews[src.bufferView];
      if(src.mimeType!=='image/png'||view?.buffer!==0)throw Error('Expected an embedded PNG texture');
      const start=view.byteOffset||0,end=start+view.byteLength;
      if(start<0||end>bin.length)throw Error('Image outside the embedded GLB buffer');
      const blob=new Blob([bin.subarray(start,end)],{type:src.mimeType});
      const sampler=doc.samplers?.[texture.sampler]||{};
      // glTF UVs start at the top. Keep the first PNG row at v=0. Hardware
      // decodes sRGB to linear before multiplying by glTF's linear color factor.
      pending.push(createImageBitmap(blob,{colorSpaceConversion:'none',premultiplyAlpha:'none'}).then(bitmap=>{
        try{
          if(Math.max(bitmap.width,bitmap.height)>gl.getParameter(gl.MAX_TEXTURE_SIZE))throw Error('Base color image too large for this GPU');
          gl.activeTexture(gl.TEXTURE2);
          gl.bindTexture(gl.TEXTURE_2D,map);
          gl.texImage2D(gl.TEXTURE_2D,0,gl.SRGB8_ALPHA8,gl.RGBA,gl.UNSIGNED_BYTE,bitmap);
          gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_S,sampler.wrapS??gl.REPEAT);
          gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_WRAP_T,sampler.wrapT??gl.REPEAT);
          gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MAG_FILTER,sampler.magFilter??gl.LINEAR);
          gl.texParameteri(gl.TEXTURE_2D,gl.TEXTURE_MIN_FILTER,sampler.minFilter??gl.LINEAR_MIPMAP_LINEAR);
          gl.generateMipmap(gl.TEXTURE_2D);
        }finally{
          gl.activeTexture(gl.TEXTURE0);
          bitmap.close();
        }
      }));
      return map;
    };
    const toBuffer=(target,data,usage=gl.STATIC_DRAW)=>{
       const b=gl.createBuffer();gl.bindBuffer(target,b);gl.bufferData(target,data,usage);return b;
    };
    for(const node of model.nodes){
      if(node.mesh===undefined)continue;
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
          const buffer=toBuffer(gl.ARRAY_BUFFER,accessor(accessorIndex),i===0&&dynamic.length?gl.DYNAMIC_DRAW:gl.STATIC_DRAW);
          if(i===0)xyz=buffer;
          gl.enableVertexAttribArray(i);gl.vertexAttribPointer(i,i<2?3:4,src.componentType,Boolean(src.normalized),0,0);
        }
        const idx=accessor(primitive.indices);
        toBuffer(gl.ELEMENT_ARRAY_BUFFER,idx);
        const mat=doc.materials[primitive.material],name=(mat.name||'').replace(/^.*? \/ /,'');
        const pbr=mat.pbrMetallicRoughness||{},info=pbr.baseColorTexture;
        if(info){
          const src=doc.accessors[a.TEXCOORD_0];
          if((info.texCoord??0)!==0||src?.type!=='VEC2'||src.count*3!==pos.length)throw Error('Expected one TEXCOORD_0 pair per vertex');
          toBuffer(gl.ARRAY_BUFFER,accessor(a.TEXCOORD_0));
          gl.enableVertexAttribArray(4);
          gl.vertexAttribPointer(4,2,src.componentType,Boolean(src.normalized),0,0);
        }
        const kind=node.mesh===1||/^(skin edge|skin glow|nails|lace|hair honey|hair glint)/.test(name)?0:
          name==='skin face'?4:name.startsWith('skin')?1:/^(teal|navy)/.test(name)?2:3;
        this.sets.push({vao,xyz,node,pos,dynamic,scratch:dynamic.length?new Float32Array(pos.length):null,
           map:materialTexture(info),color:pbr.baseColorFactor??[1,1,1,1],cutoff:mat.alphaMode==='MASK'?(mat.alphaCutoff??.5):-1,
           kind,count:idx.length,type:doc.accessors[primitive.indices].componentType});
      }
    }
    gl.bindVertexArray(null);
    this.faceInk=this.sets.some(call=>call.kind===4);
    this.fbo=gl.createFramebuffer();
    this.diffuse=gl.createTexture();this.depth=gl.createTexture();
    this.resize(640,640);
    this.ready=Promise.all(pending).then(()=>{
      if(pending.length&&this.lastView)this.render(...this.lastView);
    });
 }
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
   this.lastView=[cam,pixelRatio];
   gl.bindFramebuffer(gl.FRAMEBUFFER,this.fbo);gl.enable(gl.DEPTH_TEST);
   gl.depthFunc(gl.LESS);gl.clearColor(0,0,0,0);gl.clear(gl.COLOR_BUFFER_BIT|gl.DEPTH_BUFFER_BIT);
   gl.useProgram(this.p);gl.uniformMatrix4fv(u.vp,false,cam.vp);gl.uniformMatrix4fv(u['bone[0]'],false,this.model.palette);
   gl.activeTexture(gl.TEXTURE2);
   let bound=null;
   for(const call of this.sets){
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
     if(bound!==call.map){bound=call.map;gl.bindTexture(gl.TEXTURE_2D,bound);}
     gl.uniform4fv(u.color,call.color);gl.uniform1f(u.cutoff,call.cutoff);gl.uniform1i(u.kind,call.kind);
     gl.drawElements(gl.TRIANGLES,call.count,call.type,0);
   }
   gl.bindVertexArray(null);gl.bindFramebuffer(gl.FRAMEBUFFER,null);
   gl.disable(gl.DEPTH_TEST);gl.useProgram(this.post);
   gl.activeTexture(gl.TEXTURE0);gl.bindTexture(gl.TEXTURE_2D,this.diffuse);
   gl.activeTexture(gl.TEXTURE1);gl.bindTexture(gl.TEXTURE_2D,this.depth);
   // Preserve definition on the cheeks and jaw when zoomed in. In the
   // full-body view keep the one-pixel depth stroke on small features.
   const stroke=this.faceInk?Math.max(.72,Math.min(1.62,cam.ppm*.00105)):.72;
   const step=Math.max(1,pixelRatio*stroke);
   gl.uniform2f(this.delta,step/this.w,step/this.h);
   gl.drawArrays(gl.TRIANGLES,0,3);
 }
}
