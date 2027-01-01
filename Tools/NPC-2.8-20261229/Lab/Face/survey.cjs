const {read,save,layer}=require("./canvas.cjs");
async function survey(){
  const image=await read("upscaled/A09.png");
  const x=440,y=170,w=140,h=115,z=11;
  const ctx=layer(w*z,h*z);
  ctx.imageSmoothingQuality="high";
  ctx.drawImage(image,x*2,y*2,w*2,h*2,0,0,w*z,h*z);
  ctx.lineWidth=.7;
  ctx.font="13px Consolas";
  for(let i=0;i<=w;i+=5){
    ctx.fillStyle=i%10===0?"rgba(18,169,187,0.6)":"rgba(18,169,187,0.24)";
    ctx.fillRect(i*z,0,1,h*z);
    ctx.fillStyle="#ffefc8";
    ctx.fillText(i+x,i*z+2,16);
  }
  for(let j=0;j<=h;j+=5){
    ctx.fillStyle=j%10===0?"rgba(18,169,187,0.6)":"rgba(18,169,187,0.24)";
    ctx.fillRect(0,j*z,w*z,1);
    ctx.fillStyle="#3bf3e8";
    ctx.fillText(j+y,2,j*z+14);
  }
  save(ctx.canvas,"survey.png");
  const px=layer(w*2,h*2);
  px.drawImage(image,-x*2,-y*2);
  function sample(u,v){return '#'+Buffer.from(px.getImageData((u-x)*2,(v-y)*2,1,1).data.slice(0,3)).toString('hex');}
  const rows=[];
  for(let j=180;j<=275;j+=5){
    let row={y:j};
    for(let i=445;i<=570;i+=5)row["x"+i]=sample(i,j);
    rows.push(row);
  }
  console.table(rows);
}
survey();
