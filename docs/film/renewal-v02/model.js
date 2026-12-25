// The feature on the west face is generated live. Its axis is fixed to the
// LED surface in world coordinates. Nothing is embedded into the source .blend.
const live = document.getElementById('live').getContext('2d');
const micro = document.createElement('canvas'),
  g = micro.getContext('2d');
micro.width = micro.height = 384;
const shield = document.createElement('canvas'),
  alpha = shield.getContext('2d', { willReadFrequently: true });
const stars = Array.from({ length: 88 }, (_, i) => {
  const t = ((i + 0.5) * 2) / 88 - 1,
    r = Math.sqrt(1 - t * t),
    a = i * 2.3999632;
  return [r * cos(a), t, r * sin(a)];
});
const edges = [];
stars.forEach((v, i) =>
  stars.slice(i + 1).forEach((w, j) => {
    if ((v[0] - w[0]) ** 2 + (v[1] - w[1]) ** 2 + (v[2] - w[2]) ** 2 < 0.238) edges.push([i, i + j + 1]);
  }),
);
function cellGraph(time) {
  g.resetTransform();
  g.clearRect(0, 0, 384, 384);
  g.translate(192, 192);
  g.scale(142, 142);
  const beat = 1 + 0.029 * sin(2.14 * time) + 0.011 * cos(4.28 * time);
  g.scale(beat, beat);
  const orb = g.createRadialGradient(0, 0, 0, 0, 0, 1.3);
  for (const [t, c] of [
    [0, '#052860'],
    [0.37, '#001336'],
    [0.63, '#031a49'],
    [0.717, '#06418f'],
    [0.75, '#0589ef'],
    [0.766, '#94efff'],
    [0.78, '#097cfea0'],
    [0.89, '#056bfa44'],
    [1, '#025cff00'],
  ])
    orb.addColorStop(t, c);
  g.fillStyle = orb;
  g.fillRect(-1.32, -1.32, 2.64, 2.64);
  function point(x, y, r, col, opacity) {
    g.globalAlpha = opacity;
    g.beginPath();
    g.fillStyle = col;
    g.arc(x, y, r, 0, tau);
    g.fill();
  }
  const angle = 0.33 * time,
    nod = 0.45 + 0.17 * sin(time * 0.44);
  const projected = stars.map(([x, y, z], i) => {
    const d = x * sin(angle) + z * cos(angle),
      k = 0.958 + 0.027 * cos(i * 1.3 + 0.96 * time);
    return [
      k * (x * cos(angle) - z * sin(angle)),
      k * (y * cos(nod) - d * sin(nod)),
      y * sin(nod) + d * cos(nod),
    ];
  });
  g.globalCompositeOperation = 'lighter';
  for (const [i, j] of edges) {
    const [x, y, z] = projected[i],
      [u, v, w] = projected[j];
    g.globalAlpha = 0.18 + (0.14 * (z + w + 2)) / 2;
    g.strokeStyle = z + w > 0 ? '#22cfff' : '#2366ff';
    g.lineWidth = 0.008;
    g.beginPath();
    g.moveTo(x, y);
    g.lineTo(u, v);
    g.stroke();
  }
  for (const [i, [x, y, z]] of projected.entries()) {
    const q = 0.5 + 0.5 * sin(i * 3.44 + time * 1.6),
      size = (0.011 + 0.021 * q) * (0.85 + 0.3 * z);
    point(x, y, size * 2.9, '#009aff', 0.09 + 0.1 * q);
    point(x, y, size, i % 13 === 8 ? '#ffbb5a' : '#68edff', 0.61 + 0.29 * z);
  }
  // A pair of winding strands, seen through the moving membrane.
  const dna = (k, parity) => {
    const u = k * 1.64 - 0.82,
      p = k * 3.25 * PI + time * 1.08 + parity * PI;
    return [u, 0.25 - 0.16 * u + 0.155 * sin(p) + 0.044 * cos(u * 4 + time * 0.6), cos(p)];
  };
  for (let j = 0; j < 29; j++) {
    const [x, y] = dna(j / 28, 0),
      [, v] = dna(j / 28, 1);
    g.beginPath();
    g.moveTo(x, y);
    g.lineTo(x, v);
    g.strokeStyle = '#abe7ff';
    g.lineWidth = 0.011;
    g.globalAlpha = 0.6;
    g.stroke();
  }
  for (let strand = 0; strand < 2; strand++)
    for (let i = 0; i <= 90; i++) {
      const [x, y, z] = dna(i / 90, strand);
      point(x, y, 0.017, z > 0 ? '#fffff5' : '#67eeff', 0.52 + 0.23 * z);
      if (i % 8 === 0) point(x, y, 0.045, '#50caff', 0.12);
    }
  // Folded nucleus above the helix.
  for (let i = 0; i < 6; i++) {
    const a = time * 0.32 + i * 0.7;
    g.beginPath();
    for (let j = 0; j <= 120; j++) {
      const t = (tau * j) / 120,
        r =
          (0.41 - 0.048 * i) *
          (0.93 + 0.077 * sin(5 * t + a) + 0.091 * cos(8 * t - a) + 0.033 * cos(14 * t));
      const x = cos(t) * r + 0.03 * sin(a),
        y = sin(t) * r * 0.78 - 0.298;
      g.lineTo(x, y);
    }
    g.closePath();
    g.strokeStyle = i % 2 ? '#6c97ff' : '#37cfff';
    g.globalAlpha = 0.69;
    g.lineWidth = 0.024;
    g.stroke();
  }
  for (let j = 0; j < 122; j++) {
    const a = 2.39996 * j + time * 0.27,
      r = 0.973 + 0.044 * sin(j * 0.51 + 0.78 * time);
    const x = r * cos(a),
      y = r * sin(a);
    point(x, y, 0.008 + 0.013 * (0.5 + 0.5 * cos(j * 21.2 + time)), '#bfffff', 0.62);
    if (j % 19 === 0) g.drawImage(halos[4], x - 0.135, y - 0.135, 0.27, 0.27);
  }
  const a = 0.74 * time;
  g.globalAlpha = 0.98;
  g.drawImage(halos[6], cos(a) - 0.18, sin(a) - 0.18, 0.36, 0.36);
  g.globalCompositeOperation = 'source-over';
  g.globalAlpha = 1;
}
let maskAt = -1,
  maskX = 0,
  maskY = 0;
function animateModel(f, time) {
  live.resetTransform();
  live.clearRect(0, 0, W, H);
  if (f < 207) return;
  const i = Math.floor(f),
    j = Math.min(i + 1, optics.camera.length - 1);
  const cam = optics.camera[i].map((v, k) => mix(v, optics.camera[j][k], f - i));
  const [right, down, forward] = basis(cam);
  function beam(y, z) {
    const ray = [5.38 - cam[0], y - cam[1], z - cam[2]];
    const dot = (v) => ray[0] * v[0] + ray[1] * v[1] + ray[2] * v[2],
      px = (W * cam[5]) / 36 / Math.max(0.01, dot(forward));
    return [480 + px * dot(right), 270 + px * dot(down)];
  }
  const [x, y] = beam(6.75, 1.6),
    [u, v] = beam(7.35, 1.6),
    [a, b] = beam(6.75, 1.0);
  const q = smooth(239, 253, f);
  const cx = mix(485 + Math.max(0, 231.5 - f) * 14.42, x, q),
    cy = mix(268 + Math.min(0, f - 231.5) * 2.53, y, q);
  const size = 28 + 15 * smooth(207, 231, f);
  const ax = mix(size, u - x, q),
    ay = (v - y) * q,
    bx = (a - x) * q,
    by = mix(size, b - y, q);
  const span = Math.ceil(Math.max(8, Math.abs(ax) + Math.abs(bx), Math.abs(ay) + Math.abs(by)) * 1.55);
  if (cx + span < 0 || cx - span >= 960 || cy + span < 0 || cy - span >= 540) return;
  cellGraph(time);
  live.save();
  live.globalAlpha = smooth(207, 225, f);
  live.setTransform(ax / 142, ay / 142, bx / 142, by / 142, cx, cy);
  live.drawImage(micro, -192, -192);
  live.restore();
  // Recover the lit surface from the actual plate. This clips the sphere to
  // the instrument silhouettes even while perspective and foreground change.
  if (f < 334) return;
  if (maskAt !== f) {
    maskAt = f;
    maskX = Math.max(0, Math.floor(cx - span));
    maskY = Math.max(0, Math.floor(cy - span));
    shield.width = Math.max(1, Math.min(960 - maskX, Math.ceil(cx + span - maskX)));
    shield.height = Math.max(1, Math.min(540 - maskY, Math.ceil(cy + span - maskY)));
    alpha.drawImage(ctx.canvas, -maskX, -maskY);
    const matte = alpha.getImageData(0, 0, shield.width, shield.height),
      d = matte.data;
    // Also ray-test the Huisheng cabinet. Its blue trim can be the same hue as an LED.
    const lo = [5.99, 9, 0],
      hi = [7.64, 12.13, 2.87],
      unit = 36 / (W * cam[5]);
    function hiddenByCabinet(x, y) {
      const du = (x + 0.5 - W / 2) * unit,
        dv = (y + 0.5 - H / 2) * unit;
      let near = 0,
        far = 1000;
      for (let k = 0; k < 3; k++) {
        const dir = forward[k] + right[k] * du + down[k] * dv;
        const t = (lo[k] - cam[k]) / dir,
          h = (hi[k] - cam[k]) / dir;
        near = Math.max(near, Math.min(t, h));
        far = Math.min(far, Math.max(t, h));
        if (far < near) return false;
      }
      return true;
    }
    for (let k = 0; k < d.length; k += 4) {
      const blue = d[k + 2] - d[k],
        dark = d[k + 2] - d[k + 1];
      d[k + 3] = 255 * smooth(15, 46, blue) * smooth(1, 20, dark);
      if (
        f > 380 &&
        d[k + 3] &&
        hiddenByCabinet(maskX + ((k / 4) % shield.width), maskY + Math.floor(k / 4 / shield.width))
      )
        d[k + 3] = 0;
    }
    alpha.putImageData(matte, 0, 0);
  }
  live.save();
  live.globalCompositeOperation = 'destination-in';
  live.drawImage(shield, maskX, maskY);
  live.restore();
}
