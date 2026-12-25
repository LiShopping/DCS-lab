const { projection } = require('./camera.js');
function focus(a, b, x, y) {
  let depth = 3.5,
    score = Infinity;
  for (let d = 0.44; d < 60; d *= 1.12) {
    const m = projection(x, y, d);
    let error = 0,
      count = 0;
    for (let j = 36; j < 512; j += 7)
      for (let i = 48; i < 915; i += 7) {
        const k = 960 * j + i;
        if (Math.abs(a[k - 2] - a[k + 2]) + Math.abs(a[k - 1920] - a[k + 1920]) < 11) continue;
        const u = i / 960,
          v = j / 540,
          z = m[2] * u + m[5] * v + m[8];
        const px = Math.round(((m[0] * u + m[3] * v + m[6]) / z) * 960),
          py = Math.round(((m[1] * u + m[4] * v + m[7]) / z) * 540);
        if (px < 0 || px >= 960 || py < 0 || py >= 540) continue;
        error += Math.min(60, Math.abs(a[k] - b[py * 960 + px]));
        count++;
      }
    const mean = error / Math.max(1, count) + 0.38 * Math.abs(Math.log(d / Math.max(3.5, x[2] + 0.1)));
    if (count > 40 && mean < score) {
      depth = d;
      score = mean;
    }
  }
  return Number(depth.toFixed(3));
}
module.exports = focus;
