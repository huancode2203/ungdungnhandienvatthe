const $ = id => document.getElementById(id);
const board = $("board"), ctx = board.getContext("2d");
const sounds = new Audio(), scenes = [...document.querySelectorAll(".scene")];
const icons = {cup:"☕",bowl:"🥣",bottle:"🍼",spoon:"🥄",fork:"🍴",book:"📖",chair:"🪑",toothbrush:"🪥",apple:"🍎",banana:"🍌",orange:"🍊",dog:"🐶",cat:"🐱",bird:"🐦",horse:"🐴",sheep:"🐑",cow:"🐮",elephant:"🐘"};
let soundOn=true, audioVersion=0, version=0, stream=null, timer, picture=null, lastBlob=null;
let items=[], target=null, bag=[], solved=false, stars=0, hint=false, mistakes=0, sceneIndex=-1;
let allowedLabels=null, currentPrompt=null, playlist=[], playlistIndex=-1;
const lastLine=new Map();
function chooseLine(key){
  const lines=voiceLines[key];
  const prev=lastLine.get(key);
  const choices=lines.map((_,i)=>i).filter(i=>i!==prev || lines.length===1);
  const i=choices[Math.floor(Math.random()*choices.length)];
  lastLine.set(key,i);
  return [i===0?key:key+"-"+(i+1),lines[i]];
}
function replayPrompt(){
  if(target && currentPrompt)voice(...currentPrompt);
}
let uploadedPlaylist = [], uploadedIndex = -1;
function newPlaylist(first){
  uploadedPlaylist = [];
  playlist=scenes.map((_,i)=>i).filter(i=>!scenes[i].hidden && i!==first);
  for(let i=playlist.length-1;i>0;i--){
    const j=Math.floor(Math.random()*(i+1));
    [playlist[i],playlist[j]]=[playlist[j],playlist[i]];
  }
  if(first!==undefined)playlist.unshift(first);
  playlistIndex=-1;
}
function nextScene(){
  if(uploadedPlaylist.length){
    uploadedIndex = (uploadedIndex + 1) % uploadedPlaylist.length;
    const id = ++version;
    allowedLabels = null;
    waiting();
    detect(uploadedPlaylist[uploadedIndex].file, id);
    return;
  }
  if(playlistIndex+1>=playlist.length)newPlaylist();
  loadScene(playlist[++playlistIndex]);
}
document.querySelectorAll(".themes [data-theme]").forEach(btn=>btn.onclick=()=>{
  document.querySelectorAll(".themes [data-theme]").forEach(b=>b.setAttribute("aria-pressed",String(b===btn)));
  for(const scene of scenes)scene.hidden=btn.dataset.theme!=="all" && scene.dataset.theme!==btn.dataset.theme;
  newPlaylist();
  voice("theme-"+btn.dataset.theme,btn.textContent.trim());
});
function stopVoice(){
  audioVersion++; sounds.onended=null; sounds.onerror=null; sounds.pause(); window.speechSynthesis?.cancel();
}
function voice(key,text,done){
  stopVoice(); const id=audioVersion;
  if(!soundOn){done?.();return;}
  let ended=false;
  function finish(){if(id===audioVersion&&!ended){ended=true;done?.();}}
  function fallback(){
    if(id!==audioVersion||ended)return;
    sounds.onerror=null;
    if(window.speechSynthesis){
      const u=new SpeechSynthesisUtterance(text);u.lang="vi-VN";u.rate=.86;
      u.onend=finish;u.onerror=finish;window.speechSynthesis.speak(u);
    }else finish();
  }
  sounds.src="/static/audio/"+key+".mp3";sounds.onended=finish;sounds.onerror=fallback;
  sounds.play().catch(e=>{if(e.name!=="AbortError")fallback();});
}
function clearTimers(){pauseClock();clearTimeout(timer);stopVoice();}
function showStars(){
  $("stars").hidden=mode==="explore";
  if(mode==="race"){$("stars").textContent="⭐ "+stars;$("stars").setAttribute("aria-label",stars+" ngôi sao");return;}
  $("stars").innerHTML="<b>"+"★".repeat(stars)+"</b>"+"☆".repeat(3-stars);
  $("stars").setAttribute("aria-label",stars+" trên 3 sao");
}
function endCamera(){
  if(stream)stream.getTracks().forEach(t=>t.stop());
  stream=null;$("video").srcObject=null;$("video").hidden=$("capture").hidden=true;
}
function showHome(){
  version++;clearTimers();endCamera();picture=null;target=null;items=[];lastBlob=null;stars=0;solved=false;
  if($("prize").open)$("prize").close();
  $("game").hidden=true;$("lobby").hidden=false;showStars();$("start").focus({preventScroll:true});
}
function draw(){
  if(!picture)return;ctx.drawImage(picture,0,0);
  for(const i of items)if($("reveal").checked||((hint||solved)&&i.name===target))ctx.drawImage(i.overlay,i.x,i.y);
}
async function imageFrom(src){const im=new Image();im.src=src;await im.decode();return im;}
async function decodeItem(item){
  const mask=await imageFrom("data:image/png;base64,"+item.mask),overlay=document.createElement("canvas");
  overlay.width=mask.width;overlay.height=mask.height;
  const c=overlay.getContext("2d");c.drawImage(mask,0,0);
  const pixels=c.getImageData(0,0,mask.width,mask.height), bits=new Uint8Array(mask.width*mask.height);
  let area=0;
  for(let k=0;k<bits.length;k++){
    const pos=4*k;bits[k]=pixels.data[pos]>127;
    if(bits[k])area++;
    pixels.data[pos]=40;pixels.data[pos+1]=195;pixels.data[pos+2]=117;pixels.data[pos+3]=bits[k]?130:0;
  }
  c.putImageData(pixels,0,0);return {...item,bits,overlay,area};
}
function question(){
  clearTimers();solved=false;hint=false;mistakes=0;target=bag.pop();
  const word=items.find(i=>i.name===target).word;
  $("clue-icon").textContent=icons[target]||"🔍";$("prompt").textContent="Tìm "+word+" nhé!";
  $("status").textContent="Chạm vào vật trong tranh."; $("hint").disabled=false;$("repeat").disabled=false;
  if(mode==="explore"){
    $("prompt").textContent="Con muốn khám phá gì?";$("clue-icon").textContent="🦋";
    $("hint").disabled=true;currentPrompt=["mode-explore",modeText.explore];
  }else currentPrompt=chooseLine(target);
  draw();replayPrompt();runClock();
}
function waiting(){
  clearTimers();target=null;bag=[];items=[];picture=null;solved=false;
  $("lobby").hidden=true;$("game").hidden=false;board.hidden=true;
  $("waiting").textContent="🦊";$("waiting").hidden=false;
  $("prompt").textContent="Cáo đang tìm…";$("clue-icon").textContent="🔎";$("status").textContent="";
  $("hint").disabled=$("repeat").disabled=true;showStars();
}
function failed(message){
  target=null;$("prompt").textContent="Đổi tranh nhé!";$("clue-icon").textContent="🖼️";
  $("waiting").hidden=!!picture;$("waiting").textContent="🖼️";$("status").textContent=message;
  voice("empty","Mình thử bức tranh khác nhé.");$("skip").focus({preventScroll:true});
}
async function detect(blob,id){
  try{
    lastBlob=blob;
    const form=new FormData();form.append("image",blob,"scene");form.append("model",$("model").value);
    const r=await fetch("/api/detect",{method:"POST",body:form});
    if(!r.ok)throw Error((await r.json().catch(()=>({}))).error||"Chưa đọc được ảnh.");
    const data=await r.json();
    const [img,parsed]=await Promise.all([imageFrom("data:image/jpeg;base64,"+data.image),Promise.all(data.items.map(decodeItem))]);
    if(id!==version)return;
    picture=img;items=parsed;board.width=data.width;board.height=data.height;board.hidden=false;$("waiting").hidden=true;
    // Prefer a clear, large object for a preschooler's first prompt.
    bag=[...new Set(parsed.filter(i=>!allowedLabels || allowedLabels.includes(i.name)).sort((a,b)=>b.area*b.score-a.area*a.score).map(i=>i.name))].reverse();
    if(bag.length)question();else{draw();failed("Bấm nút đổi tranh ở phía trên.");}
  }catch(e){if(id===version)failed(e.message);}
}
async function loadScene(index){
  if(!scenes.length){failed("Chưa có ảnh mẫu.");return;}
  const id=++version;waiting();sceneIndex=(index+scenes.length)%scenes.length;
  allowedLabels=scenes[sceneIndex].dataset.labels.split(" ");
  try{
    const r=await fetch(scenes[sceneIndex].dataset.src);if(!r.ok)throw Error("Không đọc được tranh.");
    const b=await r.blob();if(id===version)await detect(b,id);
  }catch(e){if(id===version)failed(e.message);}
}
function advance(){
  if($("adult").open)return;
  if(mode==="classic" && stars===3){
    finishRound();return;
  }
  if(bag.length)question();else nextScene();
}
board.onclick=e=>{
  if(!target||solved)return;
  const r=board.getBoundingClientRect(),x=Math.floor((e.clientX-r.left)*board.width/r.width),y=Math.floor((e.clientY-r.top)*board.height/r.height);
  const hits=items.filter(i=>{
    const dx=x-i.x,dy=y-i.y;
    return dx>=0&&dy>=0&&dx<i.overlay.width&&dy<i.overlay.height&&i.bits[dy*i.overlay.width+dx];
  });
  const names=new Set(hits.map(i=>i.name));
  const explore=mode==="explore";
  const found=names.size===1 && hits.find(i=>explore ? (!allowedLabels || allowedLabels.includes(i.name)) : i.name===target);
  if(found){
    remember(found);
    if(explore){
      $("clue-icon").textContent=icons[found.name];$("prompt").textContent=found.word;
      $("status").textContent="📒 "+found.word;currentPrompt=["name-"+found.name,found.word];replayPrompt();return;
    }
    pauseClock();$("prompt").textContent=found.word;
    solved=true;stars++;showStars();draw();$("hint").disabled=$("repeat").disabled=true;
    $("status").textContent="⭐ Đúng rồi, giỏi quá!";voice(...chooseLine("win"));
    timer=setTimeout(advance,2100);
  }else{
    mistakes++;if(!explore && mistakes>=2){hint=true;draw();}
    $("status").textContent="🦊 Chưa đúng rồi. Con chọn lại nhé!";
    voice("try-again","Chưa đúng rồi. Con chọn lại nhé!",()=>{if(!solved && !explore)replayPrompt();});
  }
};
$("start").onclick=()=>{resetRound();newPlaylist();nextScene();voice("intro","Chào con! Cùng Cáo tìm đồ vật nhé.");};
scenes.forEach((b,i)=>b.onclick=()=>{resetRound();newPlaylist(i);nextScene();voice("intro","Cùng Cáo tìm đồ vật nhé.");});
$("skip").onclick=()=>{if(mode==="classic" && stars===3){clearTimers();advance();}else nextScene();};
$("repeat").onclick=()=>{if(target)replayPrompt();};
$("hint").onclick=()=>{hint=true;draw();$("repeat").click();};
$("home").onclick=$("back").onclick=$("done").onclick=showHome;
$("again").onclick=()=>{$("prize").close();resetRound();nextScene();};
$("prize").oncancel=e=>{e.preventDefault();showHome();};
$("sound").onclick=()=>{
  soundOn=!soundOn;stopVoice();$("sound").textContent=soundOn?"🔊":"🔇";
  $("sound").setAttribute("aria-pressed",String(soundOn));$("sound").setAttribute("aria-label",soundOn?"Tắt âm thanh":"Bật âm thanh");
  if(soundOn){if(target)replayPrompt();else voice("intro","Chào con!");}
};
$("grown").onclick=()=>{clearTimers();$("adult").showModal();};
let restartOnClose=false,cameraRequest=0;
$("adult").onclose=()=>{
  if(restartOnClose&&lastBlob){restartOnClose=false;const id=++version;waiting();detect(lastBlob,id);}
  else if(solved&&!$("game").hidden)advance();
  else if(target){replayPrompt();runClock();}
};
$("close").onclick=()=>$("adult").close();
$("model").onchange=()=>{restartOnClose=!!lastBlob;};
$("reveal").onchange=draw;
function customScene(blob){
  uploadedPlaylist = [];
  allowedLabels=null;
  restartOnClose=false;solved=false;target=null;resetRound();$("camera-dialog").close();
  const id=++version;waiting();detect(blob,id);
}
$("close-camera").onclick = () => $("camera-dialog").close();
$("camera-dialog").onclose = () => { cameraRequest++; endCamera(); };
$("camera").onclick=async()=>{
  $("camera-dialog").showModal();
  $("camera-msg").textContent="Đang mở camera…";
  const id=++cameraRequest;endCamera();
  try{
    const s=await navigator.mediaDevices.getUserMedia({video:{facingMode:"environment"},audio:false});
    if(id!==cameraRequest||!$("camera-dialog").open){s.getTracks().forEach(t=>t.stop());return;}
    stream=s;const v=$("video");v.srcObject=s;await v.play();v.hidden=$("capture").hidden=false;$("camera-msg").textContent="";
  }catch{if(id===cameraRequest){endCamera();$("camera-msg").textContent="Chưa mở được camera. Bạn có thể chọn ảnh từ máy.";}}
};
$("capture").onclick=()=>{const id=cameraRequest,v=$("video"),c=document.createElement("canvas");if(!v.videoWidth)return;c.width=v.videoWidth;c.height=v.videoHeight;c.getContext("2d").drawImage(v,0,0);c.toBlob(b=>{if(b&&id===cameraRequest&&$("camera-dialog").open)customScene(b);},"image/jpeg",.9);};

