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

// Local coordinates for a square, a rhombus and a slanted parallelogram.
const paperShapes = [
  [[-1,-1], [1,-1], [1,1], [-1,1]],
  [[0,-1.3], [0.9,0], [0,1.3], [-0.9,0]],
  [[-0.8,-0.7], [1.4,-0.7], [0.8,0.7], [-1.4,0.7]]
];

function scatterCornerPaper(pieces, width, height, colors) {
  const reach = Math.min(width * 0.18, height * 0.18, 140);
  for (const horizontal of [1, -1]) {
    for (const vertical of [1, -1]) {
      for (let i = 0; i < 12; i++) {
        const angle = 0.22 + Math.random() * 1.13;
        const speed = reach * (0.9 + Math.random() * 0.7);
        pieces.push({
          x: horizontal > 0 ? 6 : width - 6, y: vertical > 0 ? 6 : height - 6,
          vx: horizontal * Math.cos(angle) * speed, vy: vertical * Math.sin(angle) * speed,
          life: 1 + Math.random() * 0.35, paper: paperShapes[i % paperShapes.length],
          size: 4 + Math.random() * 4, rotation: Math.random() * Math.PI,
          spin: (Math.random() - 0.5) * 5, gravity: reach * 0.22,
          color: colors[i % colors.length]
        });
      }
    }
  }
}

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
      if (seconds === 10) scatterCornerPaper(pieces, width, height, colors);
    }
    pen.clearRect(0,0,width,height);
    for (let i=pieces.length-1; i>=0; i--) {
      const p = pieces[i];
      p.life -= dt;
      if (p.life<=0) { pieces.splice(i,1); continue; }
      if (p.paper) {
        const drag = Math.exp(-2.6 * dt);
        p.vx *= drag;
        p.vy = p.vy * drag + p.gravity * dt;
        p.rotation += p.spin * dt;
      } else {
        p.vy += 85 * dt;
      }
      p.x += p.vx * dt;
      p.y += p.vy * dt;
      pen.save(); pen.fillStyle=p.color; pen.globalAlpha=Math.min(1,p.life*2);
      pen.translate(p.x,p.y);
      if (p.paper) {
        pen.rotate(p.rotation);
        pen.scale(p.size, p.size);
        pen.beginPath();
        pen.moveTo(...p.paper[0]);
        for (const point of p.paper.slice(1)) pen.lineTo(...point);
        pen.closePath();
        pen.fill();
      }
      else{pen.beginPath();pen.arc(0,0,3,0,2*Math.PI);pen.fill();}
      pen.restore();
    }
    celebrationFrame = requestAnimationFrame(frame);
  }
  celebrationFrame = requestAnimationFrame(frame);
}
