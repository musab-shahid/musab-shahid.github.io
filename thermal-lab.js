'use strict';
(() => {
function inspectCell(coarse,fine,row,col,width=189,ratio=9){const pr=Math.floor(row/ratio),pc=Math.floor(col/ratio),cw=width/ratio,reference=coarse[pr*cw+pc],estimate=fine[row*width+col];let sum=0,n=0;for(let r=0;r<ratio;r++)for(let c=0;c<ratio;c++){const v=fine[(pr*ratio+r)*width+pc*ratio+c];if(Number.isFinite(v)&&v!==-9999){sum+=v;n++}}const mean=n===ratio*ratio?sum/n:NaN;return {pr,pc,reference,estimate,delta:estimate-reference,mean,error:Math.abs(mean-reference)}}
function colorAt(v,min,max){if(!Number.isFinite(v)||v===-9999)return [235,235,235];const palette=[[49,54,149],[69,117,180],[171,217,233],[255,255,191],[253,174,97],[215,48,39],[165,0,38]];const q=Math.max(0,Math.min(1,(v-min)/(max-min)))*(palette.length-1),i=Math.min(palette.length-2,Math.floor(q)),f=q-i;return palette[i].map((a,j)=>Math.round(a+(palette[i+1][j]-a)*f))}
const scenarios=[{"label":"270 → 90 m","ratio":"3×","values":[1.017,1.41,1.253],"note":"Bicubic had the lowest RMSE on every date at the matched 90 m cells."},{"label":"810 → 90 m","ratio":"9×","values":[1.873,2.256,1.658],"note":"Random Forest had the lowest overall RMSE on every date; bicubic remained best on built-up land on average."},{"label":"810 → 270 m","ratio":"3×","values":[1.453,1.287,0.973],"note":"Random Forest led at this coarser absolute scale, despite the same threefold ratio. The target is 270 m rather than 90 m."}];
const names=["Bicubic interpolation","TsHARP","Random Forest"];
const byId=id=>document.getElementById(id);
const scaleChoice=byId('scale-choice');
scaleChoice.addEventListener('change',()=> {
 const s=scenarios[Number(scaleChoice.value)];
 const rows=byId('method-bars').querySelectorAll('.result-row');
 rows.forEach((row,i)=>{const val=s.values[i],bar=row.querySelector('.bar-fill');bar.style.width=(val/2.5*100)+'%';bar.classList.toggle('best',val===Math.min(...s.values));row.querySelector('strong').textContent=val.toFixed(3)+' K';});
 byId('method-note').textContent=s.note;
});
function decodeRaster(record) {
 const bytes=atob(record.data), buffer=new ArrayBuffer(bytes.length), raw=new Uint8Array(buffer);
 for(let i=0;i<bytes.length;i++)raw[i]=bytes.charCodeAt(i);
 if(raw.length!==record.width*record.height*4)throw Error('Unexpected raster length');
 const view=new DataView(buffer), values=new Float32Array(record.width*record.height);
 for(let i=0;i<values.length;i++)values[i]=view.getFloat32(i*4,true);
 return values;
}
async function setup() {
 const status=byId('raster-status');
 try {
  const response=await fetch('assets/thermal-sample.json');
  if(!response.ok)throw Error('Raster request failed');
  const d=await response.json(),w=d.fine.width,h=d.fine.height,ratio=d.fine.width/d.coarse.width;
  if(w!==189||h!==189||ratio!==9||d.coarse.height!==21)throw Error('Unexpected grid geometry');
  const coarse=decodeRaster(d.coarse),fine=decodeRaster(d.fine);
  const min=d.sample.minK,max=d.sample.maxK,canvas=byId('thermal-canvas'),ctx=canvas.getContext('2d');
  if(!ctx)throw Error('Canvas unavailable');
  const size=canvas.width,cell=size/w,split=byId('divider'),rowInput=byId('cell-row'),colInput=byId('cell-col'),grid=byId('footprints');
  const offscreen=(isFine)=>{const c=document.createElement('canvas');c.width=w;c.height=h;const x=c.getContext('2d'),pixels=x.createImageData(w,h);for(let r=0;r<h;r++)for(let c=0;c<w;c++){const v=isFine?fine[r*w+c]:coarse[Math.floor(r/ratio)*d.coarse.width+Math.floor(c/ratio)],rgb=colorAt(v,min,max),i=(r*w+c)*4;pixels.data.set([...rgb,255],i)}x.putImageData(pixels,0,0);return c};
  const fineCanvas=offscreen(true),coarseCanvas=offscreen(false);
  let row=94,col=94;
  function draw(){
   const x=size*Number(split.value)/100;ctx.imageSmoothingEnabled=false;ctx.drawImage(fineCanvas,0,0,size,size);
   ctx.save();ctx.beginPath();ctx.rect(0,0,x,size);ctx.clip();ctx.drawImage(coarseCanvas,0,0,size,size);ctx.restore();
   if(grid.checked){ctx.strokeStyle='rgba(25,59,53,.45)';ctx.lineWidth=1;ctx.beginPath();for(let i=ratio;i<w;i+=ratio){ctx.moveTo(i*cell,0);ctx.lineTo(i*cell,size);ctx.moveTo(0,i*cell);ctx.lineTo(size,i*cell)}ctx.stroke();}
   if(x>0&&x<size){ctx.strokeStyle='white';ctx.lineWidth=3;ctx.beginPath();ctx.moveTo(x,0);ctx.lineTo(x,size);ctx.stroke();}
   const pr=Math.floor(row/ratio)*ratio,pc=Math.floor(col/ratio)*ratio;
   ctx.strokeStyle='#fff';ctx.lineWidth=3;ctx.strokeRect(pc*cell+1,pr*cell+1,ratio*cell-2,ratio*cell-2);ctx.strokeStyle='#193b35';ctx.lineWidth=2;ctx.strokeRect(col*cell-1,row*cell-1,cell+2,cell+2);
   ctx.strokeStyle='#fff';ctx.lineWidth=1;ctx.strokeRect(col*cell,row*cell,cell,cell);
   byId('divider-value').textContent=split.value+'%';
  }
  const fmtTemp=v=>Number.isFinite(v)&&v!==-9999?(v-273.15).toFixed(2)+' °C':'No data';
  function select(r,c){
   row=Math.max(0,Math.min(h-1,r));col=Math.max(0,Math.min(w-1,c));
   rowInput.value=row+1;colInput.value=col+1;
   const s=inspectCell(coarse,fine,row,col,w,ratio);
   byId('ref-temp').textContent=fmtTemp(s.reference);byId('fine-temp').textContent=fmtTemp(s.estimate);
   byId('fine-delta').textContent=Number.isFinite(s.delta)?(s.delta>=0?'+':'')+s.delta.toFixed(2)+' K':'—';
   byId('child-mean').textContent=fmtTemp(s.mean);byId('parent-error').textContent=Number.isFinite(s.error)?s.error.toFixed(8)+' K':'—';
   byId('parent-cell').textContent=(s.pr+1)+' / '+(s.pc+1);
   byId('cell-coords').textContent=(d.fine.tie[3]+(col+.5)*d.fine.scale[0]).toFixed(0)+' / '+(d.fine.tie[4]-(row+.5)*d.fine.scale[1]).toFixed(0);
   draw();
  }
  split.addEventListener('input',draw);grid.addEventListener('change',draw);
  document.querySelectorAll('[data-split]').forEach(b=>b.addEventListener('click',()=>{split.value=b.dataset.split;draw()}));
  [rowInput,colInput].forEach(input=>input.addEventListener('change',()=>{const r=Number(rowInput.value),c=Number(colInput.value);if(!Number.isInteger(r)||!Number.isInteger(c)||r<1||r>h||c<1||c>w){rowInput.value=row+1;colInput.value=col+1;return}select(r-1,c-1)}));
  canvas.addEventListener('click',event=>{const b=canvas.getBoundingClientRect();select(Math.floor((event.clientY-b.top)/b.height*h),Math.floor((event.clientX-b.left)/b.width*w))});
  byId('scale-min').textContent=(min-273.15).toFixed(1)+' °C';byId('scale-max').textContent=(max-273.15).toFixed(1)+' °C';
  byId('sample-diagnostics').textContent='Sample check: '+d.sample.completeParents+' complete 90 m footprints; maximum absolute mean disagreement '+d.sample.maxMeanDifferenceK.toFixed(8)+' K. This is a sample-specific consistency check, not 10 m accuracy.';
  byId('raster-controls').disabled=false;byId('cell-controls').disabled=false;status.textContent='Published sample loaded. Select a cell to inspect its values.';select(row,col);
 }catch(e){status.textContent='The raster sample could not load. Use the original research figure and GeoTIFF links below.';byId('raster-controls').disabled=true;byId('cell-controls').disabled=true;}
}
setup();
})();
