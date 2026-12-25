// Optics are a pure function of camera position, so scrubbing backwards reverses the effect.
const ctx = document.getElementById('film').getContext('2d'),
  W = 960,
  H = 540;
const tau = 2 * Math.PI,
  { sin, cos, PI, exp } = Math;
let seed = 13491;
const random = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
const ink = ['#2959d7', '#5843da', '#1286dd', '#11a8e5', '#9fefff', '#eeffff', '#ffffff'];
const dust = Array.from({ length: 1700 }, () => [
  random(),
  random() + random() + random() - 1.5,
  random(),
  random(),
  random(),
]);
function makeGlow(color) {
  const c = document.createElement('canvas');
  c.width = c.height = 96;
  const g = c.getContext('2d'),
    r = g.createRadialGradient(48, 48, 0, 48, 48, 48);
  for (const [t, v] of [
    [0, 'ff'],
    [0.12, 'df'],
    [0.32, '7c'],
    [0.62, '2a'],
    [1, '00'],
  ])
    r.addColorStop(t, color + v);
  g.fillStyle = r;
  g.fillRect(0, 0, 96, 96);
  return c;
}
const halos = ink.map(makeGlow);
function glow(x, y, w, h, color, a) {
  ctx.globalAlpha = clamp(a);
  ctx.drawImage(halos[color], x - w, y - h, w * 2, h * 2);
}
function particle(x, y, size, color, alpha, shine = 0) {
  if (alpha < 0.02 || x < -5 || x > 965 || y < 0 || y > 540) return;
  if (shine) glow(x, y, shine, shine, color, 0.58 * alpha);
  ctx.fillStyle = ink[color];
  ctx.globalAlpha = clamp(alpha);
  if (size > 1.55) {
    ctx.beginPath();
    ctx.arc(x, y, size * 0.52, 0, tau);
    ctx.fill();
  } else ctx.fillRect(x - size * 0.5, y - size * 0.5, size, size);
}
function cell(x, y, r, opacity, f) {
  ctx.save();
  ctx.translate(x, y);
  ctx.scale(r, r);
  glow(0, 0, 2.4, 2.4, 0, 0.55 * opacity);
  glow(0.3, -0.2, 1.9, 1.9, 1, 0.54 * opacity);
  const skin = ctx.createRadialGradient(-0.25, -0.22, 0.04, 0, 0, 1);
  for (const [v, c] of [
    [0, '#4bdfff'],
    [0.35, '#2765c3'],
    [0.76, '#3d52dd'],
    [0.93, '#4ba9ff'],
    [1, '#e8ffff'],
  ])
    skin.addColorStop(v, c);
  ctx.fillStyle = skin;
  ctx.globalAlpha = opacity * 0.62;
  ctx.beginPath();
  ctx.arc(0, 0, 1, 0, tau);
  ctx.fill();
  for (let j = 0; j < 6; j++) {
    ctx.strokeStyle = ink[j % 2 ? 0 : 5];
    ctx.lineWidth = 0.017;
    ctx.globalAlpha = (j === 0 ? 0.8 : 0.32) * opacity;
    ctx.beginPath();
    for (let k = 0; k <= 128; k++) {
      const t = (tau * k) / 128,
        s = 1 + 0.042 * sin(t * 5 + j + f) + 0.026 * cos(t * 9 - j + f * 0.6);
      ctx.lineTo(s * cos(t), s * sin(t));
    }
    ctx.closePath();
    ctx.stroke();
  }
  ctx.restore();
  for (let i = 0; i < 750; i++) {
    const [a, b, c, d, e] = dust[i],
      z = 2 * a - 1,
      t = c * tau + f * 0.19,
      l = Math.sqrt(1 - z * z);
    const k = i < 190 ? 0.4 : 0.98,
      dx = l * cos(t),
      dy = z * 0.8 + l * sin(t) * 0.6;
    const rim = Math.abs(l * sin(t) * 0.8 - z * 0.6);
    particle(
      x + r * (dx * k + b * 0.08),
      y + r * (dy * k + 0.05 * sin(5 * t + f)),
      0.5 + 1.16 * d,
      e < 0.22 ? 1 : e < 0.44 ? 3 : 6,
      opacity * (0.92 - 0.68 * rim),
      d > 0.98 ? 6 : 0,
    );
  }
  glow(x - r * 0.06, y - r * 0.08, r * 0.69, r * 0.69, 4, opacity * 0.72);
  glow(x - r * 0.18, y - r * 0.08, r * 0.26, r * 0.26, 6, opacity);
  glow(x - r * 0.74, y - r * 0.64, r * 0.38, r * 0.38, 6, opacity);
}
function sweep(f) {
  const v = smooth(22.6, 27.7, f) * smooth(33.55, 30.4, f);
  if (v <= 0) return;
  const phase = f - 29.5,
    cx = 485 - 75 * phase,
    cy = 268 + 19 * phase - 13 * sin(0.68 * phase);
  const width = 1 + 0.14 * cos(0.8 * phase);
  const path = (x, s) => {
    const d = x - cx;
    return (
      cy - 0.123 * d + width * (58 * sin(0.0079 * d) + s * (49 * sin(0.0103 * d) + 23 * sin(0.006 * d)))
    );
  };
  const vCell = smooth(25, 28.5, f) * smooth(33, 30, f);
  ctx.save();
  glow(cx, cy, 580, 340, 0, 0.23 * v);
  for (let g = 0; g < 27; g++) {
    const x = cx + (g - 11) * 38;
    glow(x, path(x, 0), 107, 95, g < 11 ? 2 : 1, v * (0.045 + 0.165 * exp(-(((x - cx) / 310) ** 2))));
  }
  for (let i = 0; i < 38; i++) {
    const s = (i / 37 - 0.5) * 2;
    const ramp = ctx.createLinearGradient(cx - 525, 0, cx + 660, 0);
    ramp.addColorStop(0, '#2255cf00');
    ramp.addColorStop(0.23, '#277be7');
    ramp.addColorStop(0.44, '#e2feff');
    ramp.addColorStop(0.59, i % 3 ? '#73d6ff' : '#eefbff');
    ramp.addColorStop(0.76, '#7266f6');
    ramp.addColorStop(1, '#6745e900');
    ctx.strokeStyle = ramp;
    ctx.globalAlpha = (i % 8 ? 0.11 : 0.42) * v;
    ctx.lineWidth = i % 8 ? 0.65 : 1.18;
    ctx.beginPath();
    for (let x = -4; x < 968; x += 6)
      ctx.lineTo(x, path(x, s) + s * 4 + 4 * sin(0.016 * x + phase + i * 0.55));
    ctx.stroke();
  }
  for (let i = 0; i < dust.length; i++) {
    const [a, b, c, d, e] = dust[i],
      t = (a - phase * (0.014 + 0.018 * e) + 2) % 1;
    const x = cx + (t - 0.435) * 1230,
      s = c * 2 - 1;
    const span = i < 380 ? 106 : i < 810 ? 32 : 10;
    const y = path(x, s) + b * (span + Math.abs(x - cx) * 0.022) + 6 * sin(0.02 * x + f + d * 5);
    const fade = smooth(0, 0.19, t) * smooth(1, 0.73, t) * (0.33 + 0.67 * d);
    const accent = e < 0.52 ? (e < 0.23 ? 0 : 1) : e < 0.7 ? 3 : 6;
    particle(x, y, (0.58 + 2.6 * d ** 5) * (i < 380 ? 1.08 : 0.78), accent, fade * v, d > 0.94 ? 10 : 0);
  }
  glow(cx, cy, 218, 26, 4, 0.45 * v);
  glow(cx, cy, 103, 5, 6, 0.65 * v);
  if (vCell > 0) cell(cx, cy, 19 + 17 * vCell, vCell * 0.96, f);
  ctx.restore();
}
function dissolve(f) {
  const i = Math.floor(f),
    t = f - i,
    next = optics.edges[i + 1],
    cur = optics.edges[i];
  if (!next && !cur) return;
  const before = f < 29;
  const amount = before
    ? 0.78 * smooth(18.5, 21.6, f) * smooth(25, 23, f)
    : 0.48 * smooth(34, 35.8, f) * smooth(39, 36.8, f);
  if (!amount) return;
  const flow = before ? smooth(19, 26, f) : smooth(40, 32, f);
  ctx.save();
  const a = cur || next,
    b = next || cur;
  for (let j = 0; j < a.length; j += 2) {
    const [start, off, depth, d, e] = dust[j / 2];
    const k = clamp((flow - start * 0.63) / 0.58),
      x0 = mix(a[j], b[j], t),
      y0 = mix(a[j + 1], b[j + 1], t);
    const x =
      x0 +
      (before ? -1 : 1) * k * (before ? 35 + 160 * depth : 14 + 38 * depth) +
      k * 12 * sin(off * 16 + f * 0.42);
    const y = y0 + k * (off * 80 - 82 * e) + k * 16 * sin(0.028 * x + f * 0.31);
    if (!before && x > 361 && x < 625) continue;
    if (d > 0.67 && k > 0) particle(x0, y0, 2 + d * 5, 5, 0.65 * amount * k);
    particle(
      x,
      y,
      0.8 + 2 * d ** 3,
      e < 0.33 ? 0 : e < 0.62 ? 1 : e < 0.83 ? 3 : 6,
      amount * (0.33 + 0.67 * d),
      d > 0.93 ? 9 : 0,
    );
  }
  ctx.restore();
}
function paint(f) {
  f = Math.round(f * 10000) / 10000;
  const i = Math.floor(f),
    t = f - i;
  ctx.clearRect(0, 0, W, H);
  const crossing = smooth(24.7, 28.4, f) * smooth(33, 30.4, f);
  if (t > 0.001 && t < 0.999 && (i < 24 || i >= 34)) {
    if (project === undefined) {
      project = projector();
      lab.dataset.projection = project ? 'camera' : 'basic';
    }
    if (project && project(i, t)) {
      dissolve(f);
      return;
    }
  }
  ctx.save();
  if (crossing > 0.01) ctx.filter = 'blur(' + (crossing * 4).toFixed(2) + 'px)';
  const pad = crossing * 16;
  const draw = (j) => ctx.drawImage(photos[j], -pad, -pad, W + pad * 2, H + pad * 2);
  const blend = smooth(0.439 - 0.43 * crossing, 0.561 + 0.43 * crossing, t);
  if (blend < 1) draw(i);
  if (blend > 0) {
    ctx.globalAlpha = blend;
    draw(i + 1);
  }
  ctx.restore();
  dissolve(f);
  sweep(f);
}
