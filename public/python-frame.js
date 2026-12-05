// This document must only run under an opaque-origin, sandboxed iframe.
if (self.origin==='null') {
 const base='https://cdn.jsdelivr.net/pyodide/v0.27.7/full/';
 let worker=null, timer=null;
 const post=x=>parent.postMessage(x,'*');
 function stop(){if(worker){worker.terminate();worker=null}clearTimeout(timer)}
 addEventListener('message',e=>{
  if(e.source!==parent)return;
  const d=e.data;if(d?.type==='stop'){stop();return}
  if(d?.type!=='run'||typeof d.code!=='string'||d.code.length>48000)return;
  stop();const src=`let out='',count=0; const say=(s)=>{if(count++<600)out+=(s+'\\n').slice(0,2000)}; onmessage=async ({data:d})=>{try{importScripts(${JSON.stringify(base+'pyodide.js')}); const py=await loadPyodide({indexURL:${JSON.stringify(base)},stdout:say,stderr:say}); if(d.packages?.length)await py.loadPackage(d.packages.filter(x=>['numpy','pandas','matplotlib','scikit-learn'].includes(x)));for(const [n,v] of Object.entries(d.files||{})){if(/^[\\w.-]{1,60}$/.test(n)&&!['.','..'].includes(n))py.FS.writeFile(n,v)};await py.runPythonAsync(d.code);let image=null;try{const bytes=py.FS.readFile('plot.png'); if(bytes.length<750000&&bytes[0]===137&&bytes[1]===80)image='data:image/png;base64,'+btoa(Array.from(bytes,x=>String.fromCharCode(x)).join(''))}catch{};postMessage({ok:true,out:out.slice(0,48000),image})}catch(e){postMessage({ok:false,out:out.slice(0,48000),error:String(e).slice(0,8000)})}};`;
  const u=URL.createObjectURL(new Blob([src],{type:'text/javascript'}));worker=new Worker(u);URL.revokeObjectURL(u);worker.onmessage=ev=>{post({...ev.data,id:d.id,type:'result'});stop()};worker.onerror=()=>{post({type:'result',id:d.id,ok:false,error:'تعذر تحميل Python WebAssembly في هذا المتصفح أو الشبكة.'});stop()};timer=setTimeout(()=>{post({type:'result',id:d.id,ok:false,error:'انتهت مهلة التنفيذ وأوقفت البيئة.'});stop()},45000);worker.postMessage(d);
 });post({type:'ready'});
}
