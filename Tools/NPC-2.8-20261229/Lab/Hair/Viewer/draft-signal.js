/* No production assets used in this fallback. Only test scheduling and
   control integration against the older, unmodified character. */
globalThis.IrisHair=class DraftTiming{
 constructor(model){this.model=model;this.left=0;this.head=null}
 step(dt,settings){
   const head=this.model.nodes[this.model.byName.head].world;
   if(this.head&&this.head.some((v,i)=>Math.abs(head[i]-v)>1e-6))this.left=.32;
   this.head=Array.from(head);this.left-=dt;
   return settings.active&&settings.strength>0&&(settings.wind!==0||this.left>0);
 }
};
