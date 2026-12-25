'use strict';
const fs = require('node:fs'),
  path = require('node:path'),
  sharp = require('sharp'),
  assert = require('node:assert/strict');
const root = path.resolve(__dirname, '../../../renders/renewal-v01'),
  dest = path.join(root, 'renewal-v01.html');
const read = (name) => fs.readFileSync(path.join(__dirname, name), 'utf8');
const label = (i) => 'f' + String(i).padStart(3, '0') + '.jpg';
const clip = (v, a, b) => Math.min(b, Math.max(a, v));
const windows = {
  18: [365, 155, 790, 436],
  20: [416, 158, 931, 469],
  22: [502, 174, 957, 482],
  23: [575, 180, 957, 486],
  24: [675, 209, 957, 484],
  25: [807, 257, 957, 472],
  26: [822, 196, 957, 443],
  27: [797, 134, 953, 390],
  32: [2, 215, 139, 499],
  33: [2, 198, 251, 485],
  34: [2, 177, 315, 495],
  35: [2, 167, 356, 497],
  36: [2, 150, 381, 501],
  38: [2, 129, 421, 500],
  40: [2, 140, 425, 492],
  42: [2, 149, 416, 492],
};
function edges(pixels, i, rgb) {
  const keys = Object.keys(windows).map(Number);
  const a = keys.findLast((v) => v <= i),
    b = keys.find((v) => v >= i);
  let [l, t, r, d] = windows[a].map((v, j) =>
    Math.round(v + ((windows[b][j] - v) * (i - a)) / (b - a || 1)),
  );
  if (i >= 35) {
    l = 3;
    t = 195;
    r = 957;
    d = 514;
  }
  const data = [];
  for (let y = t; y < d; y += 2)
    for (let x = l; x < r; x += 2) {
      const k = y * 960 + x;
      const delta =
        Math.abs(pixels[k - 2] - pixels[k + 2]) + Math.abs(pixels[k - 1920] - pixels[k + 1920]);
      if (i >= 35 && x > 359 && x < 638) continue;
      const red = rgb[k * 3],
        blue = rgb[k * 3 + 2];
      if (blue > 232 && blue - red > 21 && red > 148 && (delta > 10 || i === 23))
        data.push({ x, y, delta });
    }
  if (data.length < 20) return;
  // Track a repeatable sample of nearby high-contrast silhouettes inside the equipment area.
  let seed = 940;
  const random = () => (seed = (Math.imul(seed, 1664525) + 1013904223) >>> 0) / 4294967296;
  const coords = [];
  for (let j = 0; j < 265; j++) {
    const px = l + random() * (r - l),
      py = t + random() * (d - t);
    let best = Infinity,
      X,
      Y;
    for (const { x, y, delta } of data) {
      const w = ((x - px) ** 2 + (y - py) ** 2) / (1 + 0.012 * clip(delta, 0, 140));
      if (w < best) {
        best = w;
        X = x;
        Y = y;
      }
    }
    coords.push(X, Y);
  }
  return coords;
}
async function build(buffers, output) {
  assert.equal(buffers.length, 89);
  const meta = JSON.parse(fs.readFileSync(path.join(root, 'frames.json'), 'utf8'));
  const optics = { edges: {}, depth: [], camera: buffers.map((buf, i) => meta[i].pose) };
  let prev;
  const sources = [];
  for (const [i, buf] of buffers.entries()) {
    const im = sharp(buf, { failOn: 'warning' }),
      m = await im.metadata();
    assert.equal(m.format, 'jpeg', label(i));

    assert.deepEqual([m.width, m.height, m.channels, m.space], [960, 540, 3, 'srgb'], label(i));
    assert.ok(!m.orientation || m.orientation === 1, label(i));
    const pixels = await im.resize(960, 540).greyscale().raw().toBuffer();
    if ((i >= 19 && i <= 24) || (i >= 35 && i <= 38)) {
      const rgb = await sharp(buf).toColourspace('srgb').removeAlpha().raw().toBuffer();
      optics.edges[i] = edges(pixels, i, rgb);
    }
    if (i > 0)
      optics.depth.push(require('./focus.cjs')(prev, pixels, optics.camera[i - 1], optics.camera[i]));
    prev = pixels;
    sources.push('data:image/jpeg;base64,' + buf.toString('base64'));
  }
  const poster = sources.shift();
  const html = read('stage.html.in')
    .replace('__POSTER__', poster)
    .replace('__OPTICS__', () => JSON.stringify(optics))
    .replace('/*__JPEG__*/', () => sources.map((url) => JSON.stringify(url)).join(',\n'))
    .replace(
      '/*__CODE__*/',
      () =>
        read('camera.js') +
        '\n' +
        read('project.js') +
        '\n' +
        read('light.js') +
        '\n' +
        read('control.js'),
    );
  new Function(html.split('<script>')[1].split('</script>')[0]);
  assert.equal((html.match(/data:image\/jpeg;base64,/g) || []).length, 89);
  fs.writeFileSync(output, html, { flag: 'wx' });
  return { output, bytes: fs.statSync(output).size };
}
// Blender's baseline JPEGs include camera, time and performance comments.
// Keep only the compressed image and JFIF header without re-encoding pixels.
function publicFrame(buf) {
  assert.equal(buf.readUInt16BE(0), 0xffd8);
  const parts = [buf.subarray(0, 2)];
  for (let off = 2; off < buf.length; ) {
    const marker = buf.readUInt16BE(off);
    if (marker === 0xffda) {
      assert.equal(buf.readUInt16BE(buf.length - 2), 0xffd9);
      return Buffer.concat([...parts, buf.subarray(off)]);
    }
    assert.ok(marker >= 0xffc0 && marker <= 0xfffe);
    const end = off + 2 + buf.readUInt16BE(off + 2);
    assert.ok(end >= off + 4 && end <= buf.length);
    if (marker === 0xffe0) assert.equal(buf.toString('ascii', off + 4, off + 9), 'JFIF\0');
    if (marker !== 0xfffe && !(marker >= 0xffe1 && marker <= 0xffef)) parts.push(buf.subarray(off, end));
    off = end;
  }
  throw new Error('Missing JPEG scan');
}
if (require.main === module) {
  const buffers = Array.from({ length: 89 }, (_, i) =>
    publicFrame(fs.readFileSync(path.join(root, 'frames', label(i)))),
  );
  build(buffers, dest).then(({ bytes }) => console.log('Built renewal-v01.html', bytes, 'bytes'));
}
module.exports = { publicFrame, label };
