'use strict';

// 只在内存中适配本地离线模板，按网页逻辑时钟采样第 26 → 27 幕。
const assert = require('node:assert/strict');
const fs = require('node:fs');
const path = require('node:path');
const { parseArgs } = require('node:util');
const { chromium } = require('playwright');

const SIZE = { width: 1920, height: 1080 };
const RATE = 24;
const MOVE = 4.3;

function checkImage(bytes) {
  assert.equal(bytes.readUInt32BE(0), 0x89504e47, '需要 PNG 图片');
  assert.equal(bytes.readUInt32BE(16), SIZE.width);
  assert.equal(bytes.readUInt32BE(20), SIZE.height);
}

function adapt(template, stage) {
  checkImage(stage);
  let source = template;
  function change(before, after, count = 1) {
    const parts = source.split(before);
    assert.equal(parts.length - 1, count, '模板版本不匹配，检查 ' + before.slice(0, 50));
    source = parts.join(after);
  }

  // 仅替换第 26 幕全景。沿用模板内原有的图片声明和解码路径。
  const slot = /(\bsrc26\.src='[^',]+,)[^']+';/g;
  let replaced = 0;
  source = source.replace(slot, (_, prefix) => {
    replaced++;
    return prefix + stage.toString('base64') + "';";
  });
  assert.equal(replaced, 1, '模板需要一个第 26 幕全景槽位');

  // CSS 全景与 Canvas 描边共用机身轴心。保留原推镜终点和缓动。
  const x = 1252, y = 528;
  const endX = 1244 - 258, endY = 677 - 66;
  change('transform-origin:1244px 677px', `transform-origin:${x}px ${y}px`);
  change('g.translate(-1244,-677)', `g.translate(-${x},-${y})`, 2);
  change('dx=-258*lift,dy=-66*lift', `dx=${endX - x}*lift,dy=${endY - y}*lift`);
  change('focus=1244+dx,high=677+dy', `focus=${x}+dx,high=${y}+dy`);

  // 1920 × 1080 下的机身外轮廓、顶盖折线与前窗边缘。
  change('M1125 564 L1229 517 L1363 637 L1347 790 L1248 847 L1128 720 Z',
         'M1163 459 Q1163 453 1169 449 L1229 410 L1341 478 L1337 605 L1271 646 L1163 575 Z');
  change('M1125 564 L1259 690 L1363 637 M1259 690 L1248 847',
         'M1163 454 L1274 520 L1341 478 M1274 520 L1271 646');
  change('950*s(.025,.225,q)', '666*s(.025,.225,q)');
  change('mix(225*zoom,dst.w,reach)', 'mix(mix(168,225,s(.25,.52,q))*zoom,dst.w,reach)');

  // 结语已在原图上。逐列插值还原字行间的灰色背景，左右各羽化 12 px。
  change('if(rgb[k]>=204&&rgb[k+1]>=204)continue;', 'const ink=s(0,12,Math.min(i,w-i-1));');
  change('rgb[k+c]=mix(rgb[u+c],rgb[v+c],p)', 'rgb[k+c]=mix(rgb[k+c],mix(rgb[u+c],rgb[v+c],p),ink)');
  return source;
}

async function capture(source, out) {
  fs.mkdirSync(out);
  const browser = await chromium.launch({
    channel: 'chrome', headless: true,
    args: ['--disable-background-networking', '--disable-component-update', '--disable-sync', '--disable-extensions']
  });
  try {
    const context = await browser.newContext({
      viewport: SIZE, deviceScaleFactor: 1, offline: true, serviceWorkers: 'block', acceptDownloads: false
    });
    const errors = [];
    await context.route('**/*', route => {
      errors.push('模板试图加载外部资源');
      return route.abort();
    });
    const page = await context.newPage();
    page.on('pageerror', e => errors.push(e.message));
    // 先固定截图表面的像素尺寸，再让模板计算舞台布局。
    const cdp = await context.newCDPSession(page);
    await cdp.send('Emulation.setDeviceMetricsOverride', { ...SIZE, deviceScaleFactor: 1, mobile: false });
    await page.setContent(source);
    await page.waitForFunction(() => window.meta && window.captureTick);
    assert.equal(await page.evaluate(() => window.meta.legSeconds[0]), MOVE);

    // 0 为静止底图，1 起采样推镜，最后一张为第 27 幕到位帧。
    const count = Math.round(MOVE * RATE);
    for (let index = 0; index <= count + 1; index++) {
      const step = Number(index > count);
      const q = (step || index === 0) ? 0 : (index - 1) / (MOVE * RATE);
      const state = await page.evaluate(([step, q]) => {
        const status = window.captureTick([step, q, 0, 0, 0]);
        const controls = 'nav,#folio,#full,#roomTag,#labJump,#status,#hint,#cursor,#filmFail,button';
        return {
          position: Number(status[1]),
          visible: [...document.querySelectorAll(controls)].some(e => getComputedStyle(e).display !== 'none'),
          rights: Number(getComputedStyle(document.querySelector('#rights')).opacity)
        };
      }, [step, q]);
      assert.ok(Math.abs(state.position - (25 + step + q)) < 1e-5);
      assert.equal(state.visible, false);
      if (step + q <= 0.17) assert.equal(state.rights, 0);
      if (step + q >= 0.46) assert.equal(state.rights, 1);
      const result = await cdp.send('Page.captureScreenshot', { format: 'png', optimizeForSpeed: true });
      assert.deepEqual(errors, []);
      const png = Buffer.from(result.data, 'base64');
      checkImage(png);
      fs.writeFileSync(path.join(out, String(index).padStart(4, '0') + '.png'), png, { flag: 'wx' });
    }
  } finally {
    await browser.close();
  }
}

async function main() {
  const string = { type: 'string' };
  const { values } = parseArgs({ options: { template: string, stage: string, out: string } });
  const { template, stage, out } = values;
  assert.ok(template && stage && out, '请指定 --template、--stage 和 --out');
  await capture(adapt(fs.readFileSync(template, 'utf8'), fs.readFileSync(stage)), out);
}

main().catch(error => { console.error(error.message); process.exitCode = 1; });
