// 1. Fondo animado de red de nodos
const canvas = document.getElementById('net-canvas');
const ctx = canvas.getContext('2d');
let w, h, mouse = { x: -999, y: -999 };
const points = Array.from({ length: 46 }, () => ({
  x: Math.random() * window.innerWidth,
  y: Math.random() * window.innerHeight,
  vx: (Math.random() - 0.5) * 0.45,
  vy: (Math.random() - 0.5) * 0.45
}));

function resize() {
  w = canvas.width = window.innerWidth;
  h = canvas.height = window.innerHeight;
}
window.addEventListener('resize', resize);
window.addEventListener('mousemove', (e) => { mouse.x = e.clientX; mouse.y = e.clientY; });
resize();

function drawNet() {
  ctx.clearRect(0, 0, w, h);
  for (let i = 0; i < points.length; i++) {
    const p = points[i];
    p.x += p.vx; p.y += p.vy;
    if (p.x < 0 || p.x > w) p.vx *= -1;
    if (p.y < 0 || p.y > h) p.vy *= -1;

    ctx.fillStyle = 'rgba(56, 189, 248, 0.7)';
    ctx.beginPath();
    ctx.arc(p.x, p.y, 1.8, 0, Math.PI * 2);
    ctx.fill();

    for (let j = i + 1; j < points.length; j++) {
      const q = points[j];
      const d = Math.hypot(p.x - q.x, p.y - q.y);
      if (d < 135) {
        ctx.strokeStyle = `rgba(56, 189, 248, ${(1 - d / 135) * 0.22})`;
        ctx.lineWidth = 1;
        ctx.beginPath();
        ctx.moveTo(p.x, p.y);
        ctx.lineTo(q.x, q.y);
        ctx.stroke();
      }
    }
    const dm = Math.hypot(p.x - mouse.x, p.y - mouse.y);
    if (dm < 150) {
      ctx.strokeStyle = `rgba(245, 158, 11, ${(1 - dm / 150) * 0.45})`;
      ctx.beginPath();
      ctx.moveTo(p.x, p.y);
      ctx.lineTo(mouse.x, mouse.y);
      ctx.stroke();
    }
  }
  requestAnimationFrame(drawNet);
}
drawNet();

// 2. Historial real de balanceo en sessionStorage
const currentNode = document.body.dataset.node || '1';
const historyKey = 'srpotato_lb_history';
let hist = [];
try { hist = JSON.parse(sessionStorage.getItem(historyKey) || '[]'); } catch {}
hist.push(currentNode);
if (hist.length > 14) hist = hist.slice(-14);
try { sessionStorage.setItem(historyKey, JSON.stringify(hist)); } catch {}

const chipsEl = document.getElementById('lb-chips');
if (chipsEl) {
  chipsEl.innerHTML = hist.map((n, idx) =>
    `<span class="chip ${n === '2' ? 'n2' : ''}">#${idx + 1} NODO ${n}</span>`
  ).join('');
}

document.getElementById('clear-hist')?.addEventListener('click', () => {
  sessionStorage.removeItem(historyKey);
  if (chipsEl) chipsEl.innerHTML = `<span class="chip ${currentNode === '2' ? 'n2' : ''}">#1 NODO ${currentNode}</span>`;
});

// 3. Simulador de flujo de red
document.getElementById('sim-btn')?.addEventListener('click', () => {
  const steps = document.querySelectorAll('.pipe-steps .step');
  steps.forEach((s) => s.classList.remove('active'));
  steps.forEach((s, i) => {
    setTimeout(() => {
      steps.forEach((x) => x.classList.remove('active'));
      s.classList.add('active');
    }, i * 420);
  });
});

// 4. Terminal interactiva
const termOut = document.getElementById('term-out');
const termIn = document.getElementById('term-in');
const responses = {
  help: 'Comandos disponibles: stack, balancer, ssl, node, clear',
  stack: 'Frontend: Nginx (:443 TLS) -> Balancer: Apache (:8080) -> Backends: Nodo 1 (:8081) + Nodo 2 (172.31.46.234:80)',
  balancer: 'mod_proxy_balancer activo · algoritmo: lbmethod=byrequests (50% / 50%)',
  ssl: 'Certificado Let\'s Encrypt válido para srpotato.ddns.net · HTTPS activo',
  node: `Respondiendo actualmente desde NODO ${currentNode} (${currentNode === '1' ? 'Debian 13 · 172.31.31.119' : 'Amazon Linux 2023 · 172.31.46.234'})`
};

function printLine(text, cls = '') {
  const div = document.createElement('div');
  div.className = `line ${cls}`;
  div.textContent = text;
  termOut.appendChild(div);
  termOut.scrollTop = termOut.scrollHeight;
}

termIn?.addEventListener('keydown', (e) => {
  if (e.key !== 'Enter') return;
  const cmd = termIn.value.trim().toLowerCase();
  termIn.value = '';
  if (!cmd) return;
  printLine(`$ ${cmd}`, 'cmd-echo');
  if (cmd === 'clear') { termOut.innerHTML = ''; return; }
  printLine(responses[cmd] || `Comando no reconocido: ${cmd}. Escribe "help".`, responses[cmd] ? 'ok' : '');
});
