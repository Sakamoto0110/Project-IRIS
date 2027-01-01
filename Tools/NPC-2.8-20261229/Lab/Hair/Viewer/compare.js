function hairModel(selector){
 const source=$(selector);
 const text=source.textContent.trim();
 const bytes=typeof Uint8Array.fromBase64==='function'?Uint8Array.fromBase64(text):Uint8Array.from(atob(text),c=>c.charCodeAt(0));
 source.remove();
 return new IrisModel(parseGlb(bytes),fingerLibrary,nativeControls);
}
const model=hairModel('#file'),modelOriginal=hairModel('#original');
const display=new Display($('#mesh'),model,modelOriginal);
const currentSaveTitle=$('#save').title;
let viewOriginal=false;
function chooseHair(original){
 viewOriginal=original;
 display.useOriginal(original);syncHair();
 $('#before').setAttribute('aria-pressed',String(original));
 $('#after').setAttribute('aria-pressed',String(!original));
 const save=$('#save');
 save.disabled=original;
 save.title=original?'Selecione Depois para salvar o GLB com o novo cabelo.':currentSaveTitle;
 save.textContent=original?'GLB só em Depois':'Salvar pose .glb';
 $('#hairStatus').textContent=original?'Cabelo original. Para salvar o GLB, selecione Depois.':'Novo cabelo. A exportação GLB está disponível.';
 refresh();
}
$('#before').onclick=()=>chooseHair(true);
$('#after').onclick=()=>chooseHair(false);
document.addEventListener('keydown',e=>{
 if(e.key.toLowerCase()!=='b'||e.altKey||e.ctrlKey||e.metaKey||e.repeat||e.target.isContentEditable||/INPUT|SELECT|TEXTAREA/.test(e.target.tagName))return;
 e.preventDefault();chooseHair(!viewOriginal);
 if(e.target.closest?.('[data-hair]'))$(viewOriginal?'#before':'#after').focus({preventScroll:true});
});
