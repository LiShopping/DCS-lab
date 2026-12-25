const el = (id) => document.getElementById(id),
  lab = el('lab'),
  pin = el('pin'),
  dots = [...document.querySelectorAll('nav button')];
const clamp = (x, a = 0, b = 1) => Math.min(b, Math.max(a, x)),
  mix = (a, b, u) => a + (b - a) * u;
const smooth = (a, b, x) => {
  const t = clamp((x - a) / (b - a));
  return t * t * (3 - 2 * t);
};
const stops = [0, 0.2, 0.48, 0.73, 1],
  frames = [0, 18, 42, 64, 88];
const index = (p) =>
  Math.min(
    3,
    stops.findLastIndex((v) => v <= p),
  );
const local = (p, i) => clamp((p - stops[i]) / (stops[i + 1] - stops[i]));
const frameAt = (p) => {
  const i = index(p);
  return mix(frames[i], frames[i + 1], local(p, i));
};
const photos = [el('poster')],
  ready = new Set(),
  reduced = matchMedia('(prefers-reduced-motion: reduce)');
let p = 0,
  target = 0,
  ride = null,
  auto = false,
  drag = null,
  raf = 0,
  prev = 0,
  lastRender = -1;
let prevWheel = -Infinity,
  burst = 0,
  sign = 0;
function render() {
  const f = frameAt(p),
    i = index(p),
    u = i + local(p, i);
  const atRest = !ride && p === target && !drag;
  const shown = atRest && (f < 28.9 || f > 30.1) ? Math.round(f) : f;
  if (lastRender === f && Number(lab.dataset.shown) === shown) return;
  if (!ready.has(Math.floor(f)) || !ready.has(Math.ceil(f))) return;
  paint(shown);
  lastRender = f;
  lab.dataset.shown = String(shown);
  pin.style.left = (u + 0.5) * 20 + '%';
  for (let j = 0; j < 5; j++) {
    if (Math.abs(j - u) < 0.2) dots[j].setAttribute('aria-current', 'step');
    else dots[j].removeAttribute('aria-current');
  }
  const upgraded = f >= 29.5;
  el('name').textContent = upgraded ? 'EZY LAB' : 'DCS Lab';
  el('edition').textContent = upgraded ? '升级规划示意' : '1.0 方案';
  el('caption').style.opacity = 1 - 0.77 * smooth(27.6, 29.5, f) * smooth(31.4, 29.5, f);
  lab.dataset.progress = p.toFixed(7);
  lab.dataset.frame = f.toFixed(3);
}
function request() {
  if (!raf) raf = requestAnimationFrame(tick);
}
function next(dir, here) {
  const v = dir > 0 ? stops.find((a) => a > here + 0.001) : stops.findLast((a) => a < here - 0.001);
  return v ?? (dir > 0 ? 1 : 0);
}
function setAuto(value) {
  auto = value;
  el('play').setAttribute('aria-pressed', String(value));
  const title = value ? '暂停' : p >= 1 ? '重播' : '连播';
  el('action').textContent = title;
  el('play').setAttribute('aria-label', title);
}
function cancel() {
  ride = null;
  target = p;
  prev = 0;
  if (auto || el('action').textContent === '重播') setAuto(false);
}
function fly(to, wait = 0) {
  target = to;
  const n = Math.abs(frameAt(to) - frameAt(p));
  if (n < 0.001 || (!auto && reduced.matches)) {
    ride = null;
    p = target;
    render();
    return;
  }
  const crossing = Math.min(to, p) < 0.48 && Math.max(to, p) > 0.2;
  const duration = auto
    ? n * (crossing ? 96 : to === 1 ? 94 : 78) + 155
    : Math.min(2410, 260 + Math.min(n, 24) * (crossing ? 58 : 48) + Math.max(0, n - 24) * 14);
  ride = { from: p, elapsed: -wait, duration };
  prev = 0;
  request();
}
function play() {
  if (auto) {
    cancel();
    render();
    return;
  }
  cancel();
  if (p >= 1) {
    p = target = 0;
    render();
  }
  setAuto(true);
  fly(next(1, p), p === 0 ? 220 : 0);
}
function tick(now) {
  raf = 0;
  const dt = prev ? Math.min(now - prev, 72) : 16;
  prev = now;
  if (ride) {
    ride.elapsed += dt;
    const q = clamp(ride.elapsed / ride.duration);
    // A short acceleration ramp leaves most of each camera pass at a steady speed.
    const r = 0.16,
      ease = (t) =>
        t < r
          ? (t * t) / (2 * r) / (1 - r)
          : t > 1 - r
            ? 1 - (1 - t) ** 2 / (2 * r) / (1 - r)
            : (t - r / 2) / (1 - r);
    p = q === 1 ? target : mix(ride.from, target, ease(q));
    if (q === 1) {
      ride = null;
      if (auto && p < 1) fly(next(1, p), 380);
      else if (auto) setAuto(false);
    }
  } else {
    p = mix(p, target, 1 - Math.exp(-dt / 46));
    if (Math.abs(p - target) < 0.00006) p = target;
  }
  render();
  if (ride || p !== target) request();
  else prev = 0;
}
function jump(to) {
  cancel();
  fly(to);
}
function scrub(to) {
  if (ride || auto) cancel();
  target = clamp(to);
  if (target < 1 && el('action').textContent === '重播') setAuto(false);
  request();
}
addEventListener(
  'wheel',
  (e) => {
    if (e.ctrlKey || e.metaKey) return;
    e.preventDefault();
    const v = Math.abs(e.deltaY) >= Math.abs(e.deltaX) ? e.deltaY : e.deltaX;
    if (!v) return;
    if (document.activeElement?.matches('button')) document.activeElement.blur();
    if (ride || auto) {
      cancel();
      prevWheel = -Infinity;
    }
    const now = performance.now(),
      dir = Math.sign(v);
    if (now - prevWheel > 175 || sign !== dir) burst = 0;
    else burst = Math.max(0, burst - (now - prevWheel) * 0.00022);
    prevWheel = now;
    sign = dir;
    const delta = Math.min(
      0.072,
      (Math.abs(v) * (e.deltaMode === 1 ? 40 : e.deltaMode === 2 ? 500 : 1)) / 2400,
      0.224 - burst,
    );
    burst += delta;
    scrub(target + dir * delta);
  },
  { passive: false },
);
lab.addEventListener('pointerdown', (e) => {
  if (!e.isPrimary || e.button !== 0 || e.target.closest('button')) return;
  cancel();
  drag = { id: e.pointerId, x: e.clientX, y: e.clientY, p };
  lab.setPointerCapture(e.pointerId);
  lab.classList.add('grabbing');
});
lab.addEventListener('pointermove', (e) => {
  if (!drag || drag.id !== e.pointerId) return;
  const dx = drag.x - e.clientX,
    dy = drag.y - e.clientY;
  scrub(drag.p + (Math.abs(dx) > Math.abs(dy) ? dx : dy) / (lab.clientWidth * 1.28));
});
for (const evt of ['pointerup', 'pointercancel', 'lostpointercapture'])
  lab.addEventListener(evt, (e) => {
    if (drag?.id === e.pointerId) {
      drag = null;
      lab.classList.remove('grabbing');
      request();
    }
  });
async function full() {
  try {
    if (document.fullscreenElement) await document.exitFullscreen();
    else await document.documentElement.requestFullscreen();
  } catch {
    el('full').title = '可使用 F11 全屏';
  }
}
document.addEventListener('fullscreenchange', () =>
  el('full').setAttribute('aria-label', document.fullscreenElement ? '退出全屏' : '进入全屏'),
);
document.addEventListener('visibilitychange', () => {
  if (document.hidden) cancel();
});
addEventListener('keydown', (e) => {
  if (e.isComposing || e.ctrlKey || e.metaKey || e.altKey) return;
  const key = e.key.toLowerCase();
  let dir = ['arrowdown', 'arrowright', 'pagedown'].includes(key)
    ? 1
    : ['arrowup', 'arrowleft', 'pageup'].includes(key)
      ? -1
      : e.code === 'Space'
        ? e.shiftKey
          ? -1
          : 1
        : 0;
  if (!dir && !['home', 'end', 'p', 'f'].includes(key)) return;
  e.preventDefault();
  if (e.repeat) return;
  if (document.activeElement?.matches('button')) document.activeElement.blur();
  if (dir) jump(next(dir, ride && !auto ? target : p));
  else if (key === 'home' || key === 'end') jump(key === 'home' ? 0 : 1);
  else if (key === 'p') play();
  else full();
});
dots.forEach((button, i) => (button.onclick = () => jump(stops[i])));
el('play').onclick = play;
el('full').onclick = full;
async function decode(i) {
  if (i > 0) {
    const img = (photos[i] = new Image());
    img.decoding = 'async';
    img.src = sources[i];
    sources[i] = null;
  }
  await photos[i].decode();
  ready.add(i);
  if (i === 0) {
    render();
    lab.dataset.ready = 'yes';
  }
  if (i === Math.ceil(frameAt(p)) || i === Math.floor(frameAt(p))) render();
}
async function start() {
  await decode(0);
  const queue = Array.from({ length: 88 }, (_, i) => i + 1);
  await Promise.all(
    Array.from({ length: 4 }, async () => {
      while (queue.length) {
        const f = frameAt(p);
        queue.sort((a, b) => Math.abs(a - f) - Math.abs(b - f));
        await decode(queue.shift());
      }
    }),
  );
  lab.dataset.loaded = String(ready.size);
  render();
}
start().catch((err) => {
  lab.dataset.error = err.message;
  console.error(err);
});
