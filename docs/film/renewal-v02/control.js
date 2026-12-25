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
const frames = optics.keys,
  last = frames.at(-1),
  stops = frames.map((k) => k / last),
  index = (p) =>
    Math.min(
      stops.length - 2,
      stops.findLastIndex((t) => t <= p),
    );
const local = (p, i) => clamp((p - stops[i]) / (stops[i + 1] - stops[i]));
const frameAt = (p) => Math.round(clamp(p) * last * 1e5) / 1e5;
const photos = [el('poster')],
  ready = new Set(),
  loading = new Set(),
  seen = new Set(),
  reduced = matchMedia('(prefers-reduced-motion: reduce)');
let p = 0,
  target = 0,
  ride = null,
  auto = false,
  drag = null,
  raf = 0,
  prev = 0,
  lastRender = -1,
  lastCell = -1;
let prevWheel = -Infinity,
  burst = 0,
  sign = 0,
  rate = 1;
const travel = [5100, 6040, 10100, 2620, 4530, 6980],
  holds = [620, 320, 780, 640, 1000, 2400, 0];
function render() {
  const f = frameAt(p),
    i = index(p),
    u = i + local(p, i);
  const still = !ride && p === target && !drag;
  const shown = still && (f < 226 || f > 237) ? Math.round(f) : f;
  const lo = Math.floor(shown),
    hi = Math.ceil(shown);
  maintain(lo);
  if (!ready.has(lo) || !ready.has(hi)) return;
  if (lastRender === f && Number(lab.dataset.shown) === shown) return;
  paint(shown);
  animateModel(shown, reduced.matches ? 0 : performance.now() * 0.001);
  lastCell = performance.now();
  lastRender = f;
  lab.dataset.shown = String(shown);
  pin.style.left = ((u + 0.5) * 100) / stops.length + '%';
  for (let j = 0; j < stops.length; j++) {
    if (Math.abs(j - u) < 0.2) dots[j].setAttribute('aria-current', 'step');
    else dots[j].removeAttribute('aria-current');
  }
  const upgraded = f >= 231.5;
  el('name').textContent = upgraded ? 'EZY LAB' : 'DCS Lab';
  el('edition').textContent = upgraded ? '升级规划示意' : '1.0 方案';
  el('view').textContent = ' · ' + optics.names[Math.round(u)];
  el('caption').style.opacity = 1 - 0.8 * smooth(218, 231.5, f) * smooth(244, 231.5, f);
  lab.dataset.progress = p.toFixed(8);
  lab.dataset.frame = f.toFixed(3);
  if (!ride && !auto && p === target) setAuto(false);
}
function breathe(now) {
  if (!document.hidden && !reduced.matches && Number(lab.dataset.shown) >= 207 && now - lastCell > 33) {
    animateModel(Number(lab.dataset.shown), now * 0.001);
    lastCell = now;
  }
  requestAnimationFrame(breathe);
}
requestAnimationFrame(breathe);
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
function fly(to, wait = 0, direct = false) {
  target = to;
  const n = Math.abs(frameAt(to) - frameAt(p));
  if (n < 0.001 || direct || (!auto && reduced.matches)) {
    ride = null;
    p = target;
    render();
    return;
  }
  const k = index(Math.min(p, to)),
    cross = Math.min(to, p) < stops[3] && Math.max(to, p) > stops[2];
  const duration = auto
    ? Math.max(140, (n * travel[k]) / (frames[k + 1] - frames[k]))
    : Math.min(5350, 460 + n * (cross ? 36 : 29));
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
  fly(next(1, p), p === 0 ? holds[0] : 0);
}
function tick(now) {
  raf = 0;
  const dt = prev ? Math.min(now - prev, 72) : 16;
  prev = now;
  if (ride) {
    ride.elapsed += dt * rate;
    const q = clamp(ride.elapsed / ride.duration);
    // A short acceleration ramp leaves most of each camera pass at a steady speed.
    const r = 0.135,
      ease = (t) =>
        t < r
          ? (t * t) / (2 * r) / (1 - r)
          : t > 1 - r
            ? 1 - (1 - t) ** 2 / (2 * r) / (1 - r)
            : (t - r / 2) / (1 - r);
    p = q === 1 ? target : mix(ride.from, target, ease(q));
    if (q === 1) {
      ride = null;
      if (auto && p < 1) fly(next(1, p), holds[stops.indexOf(p)] || 0);
      else if (auto) setAuto(false);
    }
  } else {
    p = mix(p, target, 1 - Math.exp(-dt / (drag ? 48 : 105)));
    if (Math.abs(p - target) < 0.00003) p = target;
  }
  render();
  if (ride || p !== target) request();
  else prev = 0;
}
function jump(to, direct = false) {
  cancel();
  fly(to, 0, direct);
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
    else burst = Math.max(0, burst - (now - prevWheel) * 0.0001);
    prevWheel = now;
    sign = dir;
    const delta = Math.min(
      0.017,
      (Math.abs(v) * (e.deltaMode === 1 ? 40 : e.deltaMode === 2 ? 500 : 1)) / 11400,
      0.064 - burst,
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
  else if (key === 'home' || key === 'end') jump(key === 'home' ? 0 : 1, true);
  else if (key === 'p') play();
  else full();
});
dots.forEach(
  (button, i) => (button.onclick = () => jump(stops[i], Math.abs(frameAt(p) - frames[i]) > 140)),
);
el('play').onclick = play;
el('full').onclick = full;
const speeds = [1, 1.25, 1.5, 0.75];
el('rate').onclick = () => {
  rate = speeds[(speeds.indexOf(rate) + 1) % speeds.length];
  el('rate').textContent = rate + '×';
};
let wanted = [],
  center = -1,
  look = 1;
function maintain(n) {
  if (n === center) return;
  if (center >= 0) look = n > center ? 1 : -1;
  center = n;
  const near = new Set([0, n, Math.min(n + 1, last)]);
  for (let k = 1; k <= 25; k++) {
    near.add(n + look * k);
    if (k <= 12) near.add(n - look * k);
  }
  for (const i of frames) near.add(i);
  wanted = [...near].filter((i) => i >= 0 && i <= last);
  for (const i of ready)
    if (!near.has(i)) {
      ready.delete(i);
      photos[i] = null;
    }
  pump();
}
function pump() {
  for (const i of wanted) {
    if (loading.size >= 4) break;
    if (ready.has(i) || loading.has(i)) continue;
    decode(i).catch((err) => {
      lab.dataset.error = err.message;
      console.error(err);
    });
  }
  lab.dataset.cache = String(ready.size);
  if (!loading.size && wanted.length) lab.dataset.ready = 'yes';
}
async function decode(i) {
  loading.add(i);
  const photo = i ? new Image() : photos[0];
  if (i) {
    photo.decoding = 'async';
    photo.src = sources[i];
  }
  await photo.decode();
  loading.delete(i);
  seen.add(i);
  if (wanted.includes(i)) {
    photos[i] = photo;
    ready.add(i);
  }
  lab.dataset.loaded = String(seen.size);
  if (Math.abs(frameAt(p) - i) <= 1) render();
  pump();
}
render();
