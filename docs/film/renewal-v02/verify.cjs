'use strict';
const fs = require('node:fs'),
  path = require('node:path'),
  url = require('node:url'),
  assert = require('node:assert/strict');
const { chromium } = require('playwright'),
  sharp = require('sharp'),
  { publicFrame, root, label, keys, names, total } = require('./build.cjs');
const edge = process.argv.includes('--edge');
const preview = process.argv.includes('--preview');
const channel = edge ? 'msedge' : 'chrome';
const dest = path.resolve(process.argv[2] || 'renewal-v02.html');
const dir = path.join(root, 'preview'),
  W = 1280,
  H = 720;
async function grid(images, columns, width, filename) {
  const h = (width * 9) / 16,
    gap = 4;
  const parts = await Promise.all(
    images.map(async (src, i) => ({
      input: await sharp(src).resize(width, h).png().toBuffer(),
      left: (i % columns) * (width + gap),
      top: Math.floor(i / columns) * (h + gap),
    })),
  );
  return sharp({
    create: {
      width: columns * (width + gap) - gap,
      height: Math.ceil(images.length / columns) * (h + gap) - gap,
      channels: 3,
      background: '#101926',
    },
  })
    .composite(parts)
    .jpeg({ quality: 94, chromaSubsampling: '4:4:4' })
    .toFile(filename);
}
async function run() {
  const html = fs.readFileSync(dest, 'utf8'),
    packed = html.match(/(?<=data:image\/jpeg;base64,)[A-Za-z0-9+/=]+/g);

  assert.equal(packed.length, total);
  if (preview) fs.mkdirSync(dir, { recursive: true });
  for (const [i, s] of packed.entries()) {
    const buf = Buffer.from(s, 'base64');
    const m = await sharp(buf).metadata();
    assert.deepEqual([m.format, m.width, m.height, m.channels], ['jpeg', 960, 540, 3]);
    assert.ok(buf.equals(publicFrame(buf)), label(i));
    if (process.argv.includes('--compare')) {
      const source = fs.readFileSync(path.join(root, 'frames', label(i)));
      const actual = await sharp(buf).raw().toBuffer();
      const original = await sharp(source).raw().toBuffer();
      assert.ok(actual.equals(original), label(i));
    }
  }
  const instance = await chromium.launch({
    channel,
    headless: true,
    args: ['--disable-background-networking', '--no-first-run', '--disable-sync'],
  });
  const browser = await instance.newContext({
    offline: true,
    viewport: { width: W, height: H },
    deviceScaleFactor: 1,
  });
  try {
    const page = await browser.newPage();
    const log = {
      browser: (edge ? 'Edge ' : 'Chrome ') + instance.version(),
      offline: await page.evaluate(() => !navigator.onLine),
      sha256: require('node:crypto').createHash('sha256').update(fs.readFileSync(dest)).digest('hex'),
      embedded: total,
      stops: [],
      errors: [],
      external: [],
    };
    page.on('pageerror', (e) => {
      console.error(e.message);
      log.errors.push(e.message);
    });
    page.on('console', (msg) => {
      if (msg.type() === 'error') {
        console.error(msg.text().slice(0, 180));
        log.errors.push(msg.text().slice(0, 180));
      }
    });
    page.on('request', (req) => {
      if (!/^(data|file):/.test(req.url())) log.external.push(req.url().slice(0, 120));
    });
    page.setDefaultTimeout(8500);
    const start = Date.now();
    await page.goto(url.pathToFileURL(dest).href, { waitUntil: 'domcontentloaded', timeout: 30000 });
    await page.waitForSelector('main[data-ready=yes]');
    log.firstReadyMs = Date.now() - start;
    const state = () => page.evaluate(() => ({ ...document.querySelector('main').dataset }));
    const at = async (f, timeout = 8000) => {
      try {
        await page.waitForFunction(
          (v) => Math.abs(Number(document.querySelector('main').dataset.frame) - v) < 0.00055,
          f,
          { timeout },
        );
      } catch (e) {
        console.error('waiting', f, await state());
        throw e;
      }
    };
    const key = async (k, f) => {
      await page.keyboard.press(k);
      await at(f);
    };
    const shot = () => page.screenshot({ type: 'png' });
    const stills = [],
      wipe = [];
    async function read(i) {
      await at(keys[i]);
      const data = await page.evaluate(() => ({
        frame: Number(document.querySelector('main').dataset.frame),
        dot: document.querySelector('nav [aria-current]')?.title,
      }));
      assert.equal(data.dot, names[i]);
      assert.equal(data.frame, keys[i]);
      log.stops.push(data);
      stills[i] = await shot();
    }
    await read(0);
    await page.mouse.move(700, 355);
    await page.mouse.wheel(0, 120);
    await at((480 * 120) / 11400);
    await page.mouse.wheel(0, -120);
    await at(0);
    log.wheel = true;
    await page.keyboard.press('f');
    await page.waitForFunction(() => !!document.fullscreenElement);
    await page.click('#full');
    await page.waitForFunction(() => !document.fullscreenElement);
    log.fullscreen = true;
    for (const rate of ['1.25×', '1.5×', '0.75×', '1×']) {
      await page.click('#rate');
      assert.equal(await page.locator('#rate').textContent(), rate);
    }
    log.rates = true;
    await page.mouse.move(800, 300);
    await page.keyboard.press('p');
    await page.waitForFunction(() => Number(document.querySelector('main').dataset.frame) > 6);
    await page.mouse.wheel(0, -120);
    await page.waitForTimeout(820);
    const frozen = Number((await state()).frame);
    assert.equal(await page.getAttribute('#play', 'aria-pressed'), 'false');
    await page.waitForTimeout(160);
    assert.equal(Number((await state()).frame), frozen);
    log.interruptAt = frozen;
    await key('Home', 0);
    await page.evaluate(() => {
      window.observe = [];
      const sample = () => {
        const a = document.querySelector('main').dataset;
        window.observe.push([performance.now(), Number(a.frame), +a.cache]);
        if (window.observe.at(-1)[1] < 480) requestAnimationFrame(sample);
      };
      sample();
    });
    await page.keyboard.press('p');
    for (let j = 1; j < keys.length; j++) {
      await at(keys[j], 21000);
      await read(j);
      if (j === 3) {
        const getLED = () => page.evaluate(() => document.getElementById('live').toDataURL());
        let a = await getLED();
        await page.waitForTimeout(240);
        assert.notEqual(a, await getLED());
        log.liveOnHold = true;
      }
    }
    await page.waitForFunction(
      () => document.querySelector('#play').getAttribute('aria-pressed') === 'false',
    );
    await page.waitForFunction(() => window.observe.at(-1)[1] === 480);
    log.run = await page.evaluate((keys) => {
      const a = window.observe,
        f = a.map((x) => x[1]),
        intervals = f.slice(1).map((v, i) => v - f[i]);
      const hold = keys.map((key) => {
        const b = a.filter((x) => x[1] === key);
        return b.length ? Math.round(b.at(-1)[0] - b[0][0]) : -1;
      });
      return {
        ms: Math.round(a.at(-1)[0] - a[0][0]),
        updates: new Set(f).size,
        maxCached: Math.max(...a.map((x) => x[2])),
        worstStep: Math.max(...intervals),
        backward: intervals.some((x) => x < 0),
        holds: hold,
        columnMs: Math.round(a.find((x) => x[1] === 296)[0] - a.findLast((x) => x[1] === 168)[0]),
        loaded: Number(document.querySelector('main').dataset.loaded),
      };
    }, keys);
    assert(!log.run.backward);
    assert(log.run.holds.every((t) => t >= 0));
    assert(log.run.holds[5] > 2100);
    assert(log.run.columnMs > 9450);
    assert(log.run.maxCached < 52);
    assert.equal(log.run.loaded, 481);
    await key('ArrowLeft', 390);
    await key('Shift+Space', 326);
    await key('End', 480);
    await key('Home', 0);
    await key('Space', 74);
    await page.locator('nav button').nth(4).click();
    await at(326);
    const getLED = () => page.evaluate(() => document.getElementById('live').toDataURL());
    let a = await getLED();
    await page.waitForTimeout(500);
    assert.notEqual(a, await getLED());
    log.liveWhilePaused = true;
    await key('Home', 0);
    log.keys = true;
    const samples = [180, 190, 199, 206, 214, 223, 231.5, 240, 248, 254, 262, 270, 280, 287, 296];
    const drag = async (f) => {
      await page.mouse.move(1190 - (W * 1.28 * f) / 480, 360);
      await page.waitForFunction(
        (v) => Math.abs(Number(document.querySelector('main').dataset.frame) - v) < 0.34,
        f,
      );
      await page.waitForTimeout(440);
    };
    await page.mouse.move(1190, 360);
    await page.mouse.down();
    const plate = () => page.evaluate(() => document.querySelector('#film').toDataURL());
    let mid, midFrame;
    for (const f of samples) {
      await drag(f);
      wipe.push(await shot());
      if (f === 231.5) {
        mid = await plate();
        midFrame = (await state()).shown;
      }
    }
    await drag(231.5);
    const atBack = (await state()).shown;
    const decode = (s) =>
      sharp(Buffer.from(s.split(',')[1], 'base64'))
        .raw()
        .toBuffer();
    const left = await decode(mid),
      right = await decode(await plate());
    log.reverseFrames = [midFrame, atBack];
    log.reverseMeanByteError = left.reduce((sum, v, k) => sum + Math.abs(v - right[k]), 0) / left.length;

    assert.equal(midFrame, atBack);
    assert(log.reverseMeanByteError < 0.05);
    log.projection = (await state()).projection;
    await page.mouse.up();
    log.dragReverse = true;
    log.transitionFrames = samples;

    if (preview) {
      for (const name of ['preview.jpg', 'transition.jpg'])
        assert.ok(!fs.existsSync(path.join(dir, name)), name + ' exists');
      await grid(
        [stills[0], stills[1], stills[2], wipe[6], ...stills.slice(3)],
        2,
        640,
        path.join(dir, 'preview.jpg'),
      );
      await grid(wipe, 3, 480, path.join(dir, 'transition.jpg'));
    }
    for (const [width, height] of [
      [1920, 1080],
      [1366, 768],
      [1024, 768],
      [2560, 1080],
      [840, 540],
      [640, 360],
      [390, 844],
      [320, 480],
    ]) {
      await page.setViewportSize({ width, height });
      const overflow = await page.evaluate(() => {
        const rect = (s) => document.querySelector(s).getBoundingClientRect();
        const a = rect('main'),
          b = rect('#caption'),
          c = rect('nav'),
          d = rect('aside');
        return (
          Math.abs(a.width / a.height - 16 / 9) > 0.002 ||
          a.x < -0.1 ||
          a.y < -0.1 ||
          b.right > c.left ||
          c.right > d.left ||
          d.bottom > a.bottom
        );
      });
      assert(!overflow, width + ' controls overflow');
    }
    log.aspectAndControls = true;
    assert.deepEqual(log.errors, []);
    assert.deepEqual(log.external, []);
    assert.equal(log.offline, true);
    console.log(JSON.stringify(log, null, 2));
  } finally {
    await instance.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
