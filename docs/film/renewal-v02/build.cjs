'use strict';
const fs = require('node:fs'),
  path = require('node:path'),
  sharp = require('sharp'),
  assert = require('node:assert/strict');
const root = path.resolve(__dirname, '../../../renders/renewal-v02'),
  dest = path.join(root, 'renewal-v02.html');
const read = (name) => fs.readFileSync(path.join(__dirname, name), 'utf8');
const label = (i) => 'f' + String(i).padStart(3, '0') + '.jpg';
const clip = (v, a, b) => Math.min(b, Math.max(a, v));
const keys = [0, 74, 168, 296, 326, 390, 480],
  names = [
    '房间全景',
    '北门入场',
    '双桌与白柱',
    '测序展台与环屏',
    '第一排设备',
    '绘生主平台',
    '西南角总览',
  ];
const total = 481;
function edges(pixels, i, rgb) {
  const before = i < 232,
    l = before ? Math.round(360 + Math.max(i - 168, 0) * 5) : 3,
    t = before ? 108 : 60,
    r = 957,
    d = 510;
  const data = [];
  for (let y = t; y < d; y += 2)
    for (let x = l; x < r; x += 2) {
      const k = y * 960 + x;
      const delta =
        Math.abs(pixels[k - 2] - pixels[k + 2]) + Math.abs(pixels[k - 1920] - pixels[k + 1920]);
      if (!before && Math.abs(x - 491) < Math.max(72, 178 - 4.5 * (i - 251))) continue;
      const red = rgb[k * 3],
        blue = rgb[k * 3 + 2];
      if (blue > 230 && blue - red > 24 && red > 142 && delta > 6) data.push({ x, y, delta });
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
  assert.equal(buffers.length, total);
  const load = (part) => JSON.parse(fs.readFileSync(path.join(root, part + '.json'), 'utf8'));
  const meta = { ...load('approach'), ...load('upgrade') };
  assert.equal(Object.keys(meta).length, total);
  for (let i = 0; i < total; i++) {
    const pose = meta[i].pose;
    assert.equal(pose.length, 6);
    assert.ok(pose.every(Number.isFinite));
  }

  const optics = { keys, names, edges: {}, depth: [], camera: buffers.map((buf, i) => meta[i].pose) };
  let prev;
  const sources = [];
  for (const [i, buf] of buffers.entries()) {
    const im = sharp(buf, { failOn: 'warning' }),
      m = await im.metadata();
    assert.equal(m.format, 'jpeg', label(i));

    assert.deepEqual([m.width, m.height, m.channels, m.space], [960, 540, 3, 'srgb'], label(i));
    assert.ok(!m.orientation || m.orientation === 1, label(i));
    const pixels = await im.resize(960, 540).greyscale().raw().toBuffer();
    if ((i >= 172 && i <= 211) || (i >= 251 && i <= 288)) {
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
    .replace(
      '__STOPS__',
      names
        .map(
          (s, i) =>
            '<button title="' +
            s +
            '" aria-label="' +
            s +
            '"' +
            (i ? '' : ' aria-current="step"') +
            '></button>',
        )
        .join('\n'),
    )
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
        read('model.js') +
        '\n' +
        read('control.js'),
    );
  new Function(html.split('<script>')[1].split('</script>')[0]);
  assert.equal((html.match(/data:image\/jpeg;base64,/g) || []).length, total);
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
  const buffers = Array.from({ length: total }, (_, i) =>
    publicFrame(fs.readFileSync(path.join(root, 'frames', label(i)))),
  );
  build(buffers, dest).then(({ bytes }) => console.log('Built renewal-v02.html', bytes, 'bytes'));
}
module.exports = { publicFrame, label, root, keys, names, total };
