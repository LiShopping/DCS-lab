'use strict';

const fs = require('node:fs');
const path = require('node:path');
const assert = require('node:assert/strict');
const {pathToFileURL} = require('node:url');
const {parseArgs} = require('node:util');
const {chromium} = require('playwright');
const {prepare} = require('./prepare.cjs');

const FPS = 48;
const HOLD_SECONDS = [
  3.5, 4.25, 3, 5.5, 3.5,
  3.5, 4.25, 3.5, 5.25, 4.25,
  4, 2.875, 4, 4, 7,
];

function timeline(pages) {
  assert.equal(pages.length, HOLD_SECONDS.length);
  let frames = 0;
  const stops = pages.map(({scene, title, ms}, i) => {
    const frame = frames;
    const hold = HOLD_SECONDS[i] * FPS;
    const begin = frame + hold;
    const travel = Math.round(ms * FPS / 1000);
    frames = begin + travel;
    return {scene, title, frame, hold, begin, travel, ms, end: frames - 1};
  });
  const ecoOrigin = stops[13].begin;
  assert.deepEqual([frames, ecoOrigin, stops[14].frame, stops[14].begin], [4743, 4092, 4258, 4594]);
  return {fps: FPS, frames, stops, ecoOrigin};
}

async function capture(context, page, out, sample) {
  const plan = timeline(await page.evaluate(() => window.getHead()));
  const cdp = await context.newCDPSession(page);
  // 统一视口和实际截图表面，避免不同浏览器窗口边框裁掉画面底部。
  await cdp.send('Emulation.setDeviceMetricsOverride', {
    width: 1920, height: 1080, deviceScaleFactor: 1, mobile: false,
  });
  const frames = path.join(out, 'frames');
  fs.mkdirSync(frames);
  const file = f => path.join(frames, 'f' + String(f).padStart(5, '0') + '.png');
  const probes = new Set([4092, 4093, 4593, 4594, 4595, 4605, 4742]);
  for (const {frame, begin, travel} of plan.stops) {
    probes.add(frame);
    probes.add(begin + Math.floor(travel / 2));
  }

  for (const {scene, frame, begin, end} of plan.stops) {
    let last = scene - 1;
    for (let f = frame; f <= end; f++) {
      if (sample && !probes.has(f)) continue;
      // 前 14 幕停留静止，过渡首帧的进度为零。第 15 幕即使停留也要逐帧绘制。
      if (scene < 15 && f > frame && f <= begin) {
        try {
          fs.linkSync(file(frame), file(f));
        } catch {
          fs.copyFileSync(file(frame), file(f), fs.constants.COPYFILE_EXCL);
        }
        continue;
      }
      const elapsed = f < begin ? null : (f - begin) * 1000 / FPS;
      const orbitSeconds = Math.max(0, f - plan.ecoOrigin) / FPS;
      const state = await page.evaluate(q => window.renderHead(q), {scene, elapsed, orbitSeconds});
      assert(state.now >= last && state.now <= scene);
      last = state.now;
      assert(Math.abs(state.angle - orbitSeconds * 0.092) < 1e-10);
      if (f === frame) assert.deepEqual(state.visible, ['s' + (scene - 1)]);
      if (scene === 15 && f >= begin + 11) assert(state.lab && state.displayed === 0);
      if (f === plan.frames - 1) assert.equal(state.alpha, 0);
      const image = await cdp.send('Page.captureScreenshot', {
        format: 'png', optimizeForSpeed: true, fromSurface: true,
      });
      const png = Buffer.from(image.data, 'base64');
      assert.deepEqual([png.readUInt32BE(16), png.readUInt32BE(20)], [1920, 1080]);
      fs.writeFileSync(file(f), png, {flag: 'wx'});
    }
  }
  return plan;
}

async function render(url, options) {
  const browser = await chromium.launch({
    executablePath: options.browser, channel: 'chrome', headless: true,
    args: ['--disable-background-networking', '--disable-component-update', '--no-first-run',
      '--disable-sync', '--disable-extensions', '--disable-domain-reliability',
      '--no-default-browser-check', '--force-color-profile=srgb', '--host-resolver-rules=MAP * ~NOTFOUND'],
  });
  try {
    const context = await browser.newContext({
      viewport: {width: 1920, height: 1080}, deviceScaleFactor: 1,
      offline: true, serviceWorkers: 'block', reducedMotion: 'no-preference', acceptDownloads: false,
    });
    let failed = false;
    await context.route('**/*', route => {
      const src = route.request().url();
      if (src === url || src.startsWith('data:') || src.startsWith('blob:')) return route.continue();
      failed = true;
      return route.abort();
    });
    const page = await context.newPage();
    page.on('pageerror', () => { failed = true; });
    await page.goto(url, {waitUntil: 'domcontentloaded', timeout: 65000});
    await page.waitForFunction(() => {
      const state = document.getElementById('stage').dataset;
      return state.error || (state.ready === 'yes' && state.movie === 'yes');
    }, null, {timeout: 60000});
    await page.evaluate(() => document.fonts.ready);
    const plan = await capture(context, page, options.out, options.sample);
    assert(!failed, '模板脚本错误或访问了外部资源');
    fs.writeFileSync(path.join(options.out, 'timeline.json'), JSON.stringify(plan, null, 2) + '\n', {flag: 'wx'});
  } finally {
    await browser.close();
  }
}

async function main() {
  const {values} = parseArgs({options: {
    deck: {type: 'string'}, reel: {type: 'string'}, browser: {type: 'string'},
    out: {type: 'string'}, sample: {type: 'boolean'},
  }});
  for (const key of ['deck', 'reel', 'browser', 'out']) assert(values[key], '缺少 --' + key);
  fs.mkdirSync(values.out);
  const dir = fs.mkdtempSync(path.join(values.out, 'offline-'));
  try {
    const copy = path.join(dir, 'export.html');
    prepare(values.deck, values.reel, copy);
    await render(pathToFileURL(copy).href, values);
  } finally {
    fs.rmSync(dir, {recursive: true, force: true});
  }
}

main().catch(error => {
  console.error(error.message.slice(0, 300));
  process.exitCode = 1;
});
