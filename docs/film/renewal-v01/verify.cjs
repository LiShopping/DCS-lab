'use strict';
const fs = require('node:fs'),
  path = require('node:path'),
  url = require('node:url'),
  assert = require('node:assert/strict');
const { chromium } = require('playwright'),
  sharp = require('sharp');
const { publicFrame, label } = require('./build.cjs');
const root = path.resolve(__dirname, '../../../renders/renewal-v01');
const channel = process.argv.includes('--edge') ? 'msedge' : 'chrome';
const rebuilt = process.argv.includes('--rebuilt');
const output = path.join(rebuilt ? root : __dirname, 'renewal-v01.html');
const W = 1280,
  H = 720;
const names = ['入口俯瞰', '桌区与白柱', '测序展台与环屏', '绘生主平台', '回望中柱'],
  stops = [0, 0.2, 0.48, 0.73, 1],
  keys = [0, 18, 42, 64, 88];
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
  const packed = fs.readFileSync(output, 'utf8').match(/(?<=data:image\/jpeg;base64,)[A-Za-z0-9+/=]+/g);
  assert.equal(packed.length, 89);
  const images = packed.map((encoded) => Buffer.from(encoded, 'base64'));
  for (const [i, buf] of images.entries()) {
    const m = await sharp(buf).metadata();
    assert.deepEqual([m.format, m.width, m.height, m.channels], ['jpeg', 960, 540, 3]);
    assert(!m.exif && !m.xmp && !m.comments);
    assert.ok(buf.equals(publicFrame(buf)));
    if (rebuilt) {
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
    const page = browser.pages()[0] || (await browser.newPage());
    const log = {
      browser: channel + ' ' + browser.browser().version(),
      rebuilt,
      offline: await page.evaluate(() => !navigator.onLine),
      sha256: require('node:crypto').createHash('sha256').update(fs.readFileSync(output)).digest('hex'),
      viewport: [W, H],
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
    page.setDefaultTimeout(5500);
    const start = Date.now();
    await page.goto(url.pathToFileURL(output).href, { waitUntil: 'domcontentloaded' });
    assert(page.url().startsWith('file:'));
    log.protocol = 'file:';
    await page.waitForSelector('main[data-ready=yes]');
    log.firstReadyMs = Date.now() - start;
    const state = () => page.evaluate(() => ({ ...document.querySelector('main').dataset }));
    const at = async (p, timeout = 5500) => {
      try {
        await page.waitForFunction(
          (v) => Math.abs(Number(document.querySelector('main').dataset.progress) - v) < 0.000002,
          p,
          { timeout },
        );
      } catch (e) {
        console.error('waiting', p, await state());
        throw e;
      }
    };
    const key = async (k, p) => {
      await page.keyboard.press(k);
      await at(p);
    };
    const shot = () => page.screenshot({ type: 'png' });
    const stills = [],
      wipe = [],
      read = async (i) => {
        await at(stops[i]);
        await page.waitForFunction(
          (p) => Number(document.querySelector('main').dataset.progress) === p,
          stops[i],
        );
        const data = await page.evaluate(() => {
          const $ = (s) => document.querySelector(s);
          return {
            frame: Number($('main').dataset.frame),
            progress: Number($('main').dataset.progress),
            label: $('#caption').innerText.replace(/\n/g, ' '),
            dot: $('nav [aria-current]')?.title,
          };
        });
        assert.equal(data.dot, names[i]);
        assert.equal(data.frame, keys[i]);
        log.stops.push(data);
        stills[i] = await shot();
      };
    await read(0);
    await page.waitForSelector('main[data-loaded="89"]');
    log.decoded = Number((await state()).loaded);
    await page.mouse.move(700, 355);
    await page.mouse.wheel(0, 120);
    await at(0.05);
    await page.mouse.wheel(0, -120);
    await at(0);
    await page.mouse.wheel(0, 3800);
    await at(0.072);
    await page.mouse.wheel(0, -3800);
    await at(0);
    log.wheel = true;
    const fractional = 0.73 + (9.463 * 0.27) / 24;
    await page.mouse.move(1140, 350);
    await page.mouse.down();
    await page.mouse.move(1140 - fractional * W * 1.28, 350);
    await page.mouse.up();
    await at(fractional);
    await page.waitForFunction(() => document.querySelector('main').dataset.shown === '73');
    const holdImage = await page.evaluate(
      () => document.querySelector('#film').toDataURL().split(',')[1],
    );
    const held = Buffer.from(holdImage, 'base64');
    const ref = await sharp(images[73]).raw().toBuffer();
    const observed = await sharp(held).removeAlpha().raw().toBuffer();
    log.pausedFrame73MeanByteError =
      ref.reduce((sum, v, i) => sum + Math.abs(v - observed[i]), 0) / ref.length;
    assert(log.pausedFrame73MeanByteError < 2);
    await key('Home', 0);
    await key('Space', 0.2);
    await read(1);
    await page.locator('nav button').nth(2).click();
    await page.mouse.move(800, 300);
    await read(2);
    await key('ArrowRight', 0.73);
    await read(3);
    await key('End', 1);
    await read(4);
    await key('ArrowLeft', 0.73);
    await key('Shift+Space', 0.48);
    await key('Home', 0);
    log.keys = true;
    await page.keyboard.press('f');
    await page.waitForFunction(() => !!document.fullscreenElement);
    await page.click('#full');
    await page.waitForFunction(() => !document.fullscreenElement);
    log.fullscreen = true;
    await page.click('#play');
    await page.waitForFunction(() => Number(document.querySelector('main').dataset.progress) > 0.055);
    await page.mouse.wheel(0, -120);
    await page.waitForTimeout(490);
    const frozen = Number((await state()).progress);
    assert.equal(await page.getAttribute('#play', 'aria-pressed'), 'false');
    await page.waitForTimeout(165);
    assert.equal(Number((await state()).progress), frozen);
    log.interruptAt = frozen;
    await key('Home', 0);
    const pAt = (f) => 0.2 + ((f - 18) * 0.28) / 24;
    const samples = [20, 22, 24, 26, 27, 28, 29, 29.5, 30, 31, 32, 33, 34, 36, 38];
    const drag = async (f) => {
      const p = pAt(f);
      await page.mouse.move(1120 - W * 1.28 * p, 360);
      await at(p);
    };
    await page.mouse.move(1120, 360);
    await page.mouse.down();
    for (const f of samples) {
      await drag(f);
      wipe.push(await shot());
    }
    await drag(29);
    const back = await shot();
    const r1 = await sharp(back).raw().toBuffer(),
      r2 = await sharp(wipe[samples.indexOf(29)]).raw().toBuffer();
    log.reverseMeanByteError = r1.reduce((sum, v, i) => sum + Math.abs(v - r2[i]), 0) / r1.length;
    assert(log.reverseMeanByteError < 0.05, 'Reverse crossing differs visibly');
    log.projection = (await state()).projection;
    await page.mouse.up();
    log.dragReverse = true;
    log.transitionFrames = samples;

    if (process.argv.includes('--preview')) {
      fs.mkdirSync(root, { recursive: true });
      const preview = path.join(root, 'preview.jpg');
      assert(!fs.existsSync(preview), 'preview.jpg exists');
      await grid([stills[0], stills[1], wipe[samples.indexOf(29)], ...stills.slice(2)], 2, 800, preview);
    }
    await key('Home', 0);
    await page.keyboard.press('p');
    await page.waitForTimeout(600);
    await page.keyboard.press('p');
    assert.equal(await page.getAttribute('#play', 'aria-pressed'), 'false');
    await key('Home', 0);
    await page.evaluate(() => {
      window.observe = [];
      const sample = () => {
        window.observe.push([performance.now(), Number(document.querySelector('main').dataset.frame)]);
        if (window.observe.at(-1)[1] < 88) requestAnimationFrame(sample);
      };
      sample();
    });
    await page.keyboard.press('p');
    await at(1, 18000);
    await page.waitForFunction(
      () => document.querySelector('#play').getAttribute('aria-pressed') === 'false',
    );
    await page.waitForFunction(() => window.observe.at(-1)[1] === 88);
    log.run = await page.evaluate(() => {
      const a = window.observe,
        f = a.map((x) => x[1]),
        intervals = f.slice(1).map((v, i) => v - f[i]);
      return {
        ms: Math.round(a.at(-1)[0] - a[0][0]),
        updates: new Set(f).size,
        worstStep: Math.max(...intervals),
        backward: intervals.some((x) => x < 0),
        positions: [0, 18, 42, 64, 88].map((n) => f.includes(n)),
      };
    });
    console.log(log.run);
    assert(!log.run.backward);
    assert(log.run.positions.every(Boolean));
    for (const [width, height] of [
      [1920, 1080],
      [1366, 768],
      [1024, 768],
      [2560, 1080],
      [640, 360],
      [390, 844],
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
    console.log(log);
  } finally {
    await instance.close();
  }
}
run().catch((e) => {
  console.error(e);
  process.exitCode = 1;
});
