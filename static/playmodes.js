let mode="classic", remaining=60000, tickStart=null, tickId=null;
const modeText={
  classic:"Tìm ba ngôi sao. Nghe tên rồi chạm vào đồ vật nhé!",
  race:"Săn sao trong một phút. Con tìm được bao nhiêu ngôi sao nào?",
  explore:"Cùng khám phá! Chạm vào một đồ vật để nghe tên nhé."
};
const albumKey="tim-quanh-em.album.v1";
let stickers={};
try{stickers=JSON.parse(localStorage.getItem(albumKey)) || {};}catch{}
function remember(item){
  if(stickers[item.name])return;
  const crop=document.createElement("canvas"), w=item.overlay.width,h=item.overlay.height;
  const scale=Math.min(1,128/Math.max(w,h));
  crop.width=Math.max(1,Math.round(w*scale));crop.height=Math.max(1,Math.round(h*scale));
  const c=crop.getContext("2d");
  c.drawImage(picture,item.x,item.y,w,h,0,0,crop.width,crop.height);
  c.globalCompositeOperation="destination-in";
  c.drawImage(item.overlay,0,0,crop.width,crop.height);
  const pixels=c.getImageData(0,0,crop.width,crop.height);
  for(let i=3;i<pixels.data.length;i+=4)pixels.data[i]=Math.min(255,pixels.data[i]*255/130);
  c.putImageData(pixels,0,0);
  stickers[item.name]={word:item.word,image:crop.toDataURL("image/png")};
  try{localStorage.setItem(albumKey,JSON.stringify(stickers));}catch{}
}
$("open-album").onclick=()=>{
  const grid=$("stickers");grid.replaceChildren();
  for(const [name,entry] of Object.entries(stickers)){
    if(!Object.hasOwn(icons,name))continue;
    const button=document.createElement("button"),img=document.createElement("img");
    img.src=entry.image;img.alt="";button.append(img,document.createTextNode(entry.word));
    button.onclick=()=>voice("name-"+name,entry.word);grid.append(button);
  }
  $("album-count").textContent=grid.childElementCount?grid.childElementCount+" / 18 hình đã tìm được":"Chơi cùng Cáo để nhận hình đầu tiên nhé!";
  $("album").showModal();voice("album","Chạm vào hình để nghe tên nhé.");
};
$("album-close").onclick=()=>$("album").close();
$("album").onclose=stopVoice;
document.querySelectorAll("[data-mode]").forEach(button=>button.onclick=()=>{
  mode=button.dataset.mode;
  document.querySelectorAll("[data-mode]").forEach(b=>b.setAttribute("aria-pressed",String(b===button)));
  voice("mode-"+mode,modeText[mode]);
});
function pauseClock(){
  if(tickStart!==null)remaining=Math.max(0,remaining-(performance.now()-tickStart));
  tickStart=null;clearInterval(tickId);tickId=null;
}
function resetRound(){
  pauseClock();remaining=60000;stars=0;
  $("clock").hidden=mode!=="race";$("clock").textContent="⏱ 60 s";
}
function runClock(){
  if(mode!=="race" || tickStart!==null || !target || solved || document.hidden || $("adult").open || $("prize").open)return;
  tickStart=performance.now();
  function tick(){
    const ms=Math.max(0,remaining-(performance.now()-tickStart));
    $("clock").textContent="⏱ "+Math.ceil(ms/1000)+" s";
    if(!ms){pauseClock();clearTimers();solved=true;finishRound();}
  }
  tickId=setInterval(tick,100);tick();
}
document.addEventListener("visibilitychange",()=>{if(document.hidden)pauseClock();else runClock();});
function finishRound(){
  const prize=$("prize"),race=mode==="race";
  prize.querySelector("h2").textContent=race?"Chúc mừng bé!":"Giỏi quá, bé ơi!";
  prize.querySelector(".gold").textContent=race?"⭐ "+stars:"★ ★ ★";
  prize.querySelector("p").textContent=race?"Con đã săn được "+stars+" ngôi sao!":"Con đã tìm được ba ngôi sao.";
  prize.showModal();
  if (!race) { voice(...chooseLine("finish")); return; }
  stopVoice();
  if (soundOn && window.speechSynthesis) {
    const message = new SpeechSynthesisUtterance("Chúc mừng bé! Con đã săn được " + stars + " ngôi sao!");
    message.lang = "vi-VN";
    window.speechSynthesis.speak(message);
  }
  if (stars >= 10) startCelebration(stars >= 20 ? 10 : 5);
}

showStars();
