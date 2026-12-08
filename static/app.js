const byId=id=>document.getElementById(id);
let stream=null;
const video=byId("video"),canvas=byId("canvas");
async function request(path,options={}){const r=await fetch(path,options);const data=await r.json();if(!r.ok)throw new Error(data.error||r.statusText);return data;}
function toast(message){const n=byId("toast");n.textContent=message;n.classList.add("show");setTimeout(()=>n.classList.remove("show"),2200);}
async function startCamera(){
  try{
    stream=await navigator.mediaDevices.getUserMedia({video:{facingMode:"environment"},audio:false});
    video.srcObject=stream;video.hidden=false;byId("placeholder").hidden=true;
    byId("camera-state").textContent="Camera active";byId("start-camera").disabled=true;byId("stop-camera").disabled=false;byId("capture").disabled=false;
  }catch(error){toast(`Camera permission or device error: ${error.message}`);}
}
function stopCamera(){if(stream)stream.getTracks().forEach(t=>t.stop());stream=null;video.hidden=true;byId("placeholder").hidden=false;byId("camera-state").textContent="Camera off";byId("start-camera").disabled=false;byId("stop-camera").disabled=true;byId("capture").disabled=true;}
async function capture(){
  if(!stream)return;
  canvas.width=video.videoWidth;canvas.height=video.videoHeight;
  canvas.getContext("2d").drawImage(video,0,0);
  const image=canvas.toDataURL("image/jpeg",0.82);
  byId("status").textContent="Analyzing one local frame…";
  try{
    const result=await request("/api/analyze",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({image,prompt:byId("prompt").value})});
    byId("status").textContent=`Local analysis complete: ${result.detections.length} detections`;
    byId("summary").textContent=result.summary;
    byId("objects").replaceChildren(...result.detections.map(item=>{const d=document.createElement("div");d.className="object";d.innerHTML=`<strong>${item.label}</strong><div>${Math.round(item.confidence*100)}% confidence</div><div>box ${item.x}, ${item.y}, ${item.width}×${item.height}</div>`;return d;}));
    byId("notes").innerHTML=`<strong>Privacy and safety</strong><ul>${result.safetyNotes.map(note=>`<li>${note}</li>`).join("")}</ul>`;
  }catch(error){byId("status").textContent="Analysis failed";toast(error.message);}
}
async function loadActions(){
  const actions=await request("/api/actions"),root=byId("action-list");
  if(!actions.length){root.textContent="No actions configured. This is the safe default.";return;}
  root.replaceChildren(...actions.map(action=>{
    const row=document.createElement("div");row.className="action";row.innerHTML=`<div><strong>${action.id}</strong><div>${action.active?"active":"inactive"} • ${action.type}${action.destructive?" • blocked physical/destructive":""}</div></div>`;
    const button=document.createElement("button");button.textContent="Validate dry run";button.onclick=async()=>{const result=await request("/api/action",{method:"POST",headers:{"Content-Type":"application/json"},body:JSON.stringify({action:action.id,approved:true,dryRun:true})});toast(`${result.status}: ${result.message}`);};row.append(button);return row;
  }));
}
byId("start-camera").onclick=startCamera;byId("stop-camera").onclick=stopCamera;byId("capture").onclick=capture;
window.addEventListener("beforeunload",stopCamera);loadActions().catch(e=>toast(e.message));
