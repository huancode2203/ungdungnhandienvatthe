const celebrationCanvas = $("celebration");
const fanfare = new Audio("/static/audio/celebration.wav");
fanfare.loop = true;
fanfare.volume = 0.40;
let celebrationFrame, celebrationEnd;

function stopCelebration() {
  clearTimeout(celebrationEnd);
  cancelAnimationFrame(celebrationFrame);
  fanfare.pause();
  fanfare.currentTime = 0;
  celebrationCanvas.hidden = true;
}
$("prize").addEventListener("close", stopCelebration);

function startCelebration(seconds) {
  stopCelebration();
  if (soundOn) fanfare.play().catch(() => {});
  celebrationEnd = setTimeout(stopCelebration, seconds * 1000);
  if (matchMedia("(prefers-reduced-motion: reduce)").matches) return;

  const canvas = celebrationCanvas;
  const pen = canvas.getContext("2d");
  const width = canvas.width = window.innerWidth;
  const height = canvas.height = window.innerHeight;
  const colors = ["#ffcf38", "#e95466", "#24ba91", "#599bff", "#ab78ef"];
  const pieces = [];
  let last = performance.now(), nextBurst = last;
  canvas.hidden = false;
  function frame(now) {
    if (!$("prize").open) { stopCelebration(); return; }
    const dt = Math.min(0.05, (now - last) / 1000);
    last = now;
    if (now >= nextBurst) {
      nextBurst = now + 540;
      const x = width * (0.13 + Math.random() * 0.74);
      const y = height * (0.14 + Math.random() * 0.38);
      const color = colors[Math.floor(Math.random() * colors.length)];
      for (let i = 0; i < 34; i++) {
        const angle = 2 * Math.PI * i / 34, speed = 55 + Math.random() * 140;
        pieces.push({x, y, vx: Math.cos(angle)*speed, vy: Math.sin(angle)*speed, life: 1.25, color});
      }
      if (seconds === 10) {
        for (const sx of [0,1]) for (const sy of [0,1]) for (let i = 0; i < 9; i++) {
          pieces.push({x:sx*width, y:sy*height, vx:(0.5-sx)*width*(0.65+Math.random()*0.55),
            vy:(0.5-sy)*height*(0.65+Math.random()*0.55)-55, life:1.65, paper:true, color:colors[i%colors.length]});
        }
      }
    }
    pen.clearRect(0,0,width,height);
    for (let i=pieces.length-1; i>=0; i--) {
      const p = pieces[i];
      p.life -= dt;
      if (p.life<=0) { pieces.splice(i,1); continue; }
      p.x += p.vx*dt; p.y += p.vy*dt; p.vy += 85*dt;
      pen.save(); pen.fillStyle=p.color; pen.globalAlpha=Math.min(1,p.life*2);
      pen.translate(p.x,p.y);
      if(p.paper){pen.rotate(p.life*7);pen.fillRect(-5,-2,10,4);}
      else{pen.beginPath();pen.arc(0,0,3,0,2*Math.PI);pen.fill();}
      pen.restore();
    }
    celebrationFrame = requestAnimationFrame(frame);
  }
  celebrationFrame = requestAnimationFrame(frame);
}
