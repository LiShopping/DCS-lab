'use strict';

const fs = require('node:fs');
const assert = require('node:assert/strict');

// 嵌入授权模板的原闭包。绘制与缓动仍由模板负责，只接管时钟和操作控件。
function installClock() {
  const style = document.createElement('style');
  style.textContent = [
    '* {cursor:none!important}',
    'nav,#full,#labJump,#folio,#roomTag,#hint,#status {display:none!important}',
    '#stage[data-lab=join] #rights {color:#99abc6;text-shadow:0 1px 4px #020814c9;filter:none}',
  ].join('\n');
  document.head.append(style);

  window.getHead = () => {
    if (!ready || !movieReady) throw Error('模板或内嵌片未就绪');
    if (doc.querySelectorAll('#s9 .label').length !== 4 ||
        !doc.querySelector('#s12 p')?.textContent.trim() ||
        doc.querySelectorAll('#s14 .eco-name').length !== 7) {
      throw Error('请核对第 10、13、15 幕的模板结构');
    }
    const pages = sections.map((section, index) => {
      now = goal = index;
      anim = null;
      go(index + 1);
      if (!anim?.short || anim.from !== index || goal !== index + 1) {
        throw Error('未选中原有的单幕过渡');
      }
      return {scene: index + 1, title: section.getAttribute('aria-label'), ms: anim.duration};
    });
    now = goal = 0;
    anim = null;
    return pages;
  };

  window.renderHead = ({scene, elapsed, orbitSeconds}) => {
    now = goal = scene - 1;
    anim = null;
    last = 0;
    ecoAngle = orbitSeconds * 0.092; // 弧度，跨第 15 幕的入场、停留和退场连续累积。
    if (elapsed === null) {
      frameAt(now);
    } else {
      go(scene);
      if (elapsed < 0 || elapsed >= anim.duration) throw Error('过渡时钟越界');
      anim.start = 0;
      run(elapsed);
    }
    const alpha = 1 - s(0.38, 0.82, s(0.018, 0.986, now - END));
    id('rights').style.opacity = alpha;
    if (stage.dataset.error) throw Error(stage.dataset.error);
    if ([strip, folio, id('roomTag'), id('full'), id('labJump')].some(el => el.getClientRects().length)) {
      throw Error('操作控件未隐藏');
    }
    const visible = sections.filter(el => el.getAttribute('aria-hidden') === 'false').map(el => el.id);
    return {now, angle: ecoAngle, alpha, visible, lab: roomVisible, displayed};
  };
}

function prepare(deck, reel, target) {
  const data = fs.readFileSync(deck);
  const marker = 'id="reelBytes">';
  const offset = data.indexOf(marker);
  assert(offset >= 0 && data.lastIndexOf(marker) === offset, '未找到唯一的内嵌片');
  const start = offset + marker.length;
  const end = data.indexOf('<', start);
  assert(end > start && data.includes("connect-src 'none'") && data.includes('media-src blob:'),
    '需要自包含的离线 C03 模板');

  // 内嵌片是入场接点的画面来源。按四字符边界分块验证，避免整体转成字符串。
  const reference = fs.readFileSync(reel);
  let bytes = 0;
  const chunk = 1 << 20;
  for (let i = start; i < end; i += chunk) {
    const part = Buffer.from(data.toString('ascii', i, Math.min(i + chunk, end)), 'base64');
    assert(part.equals(reference.subarray(bytes, bytes + part.length)), '内嵌片和独立片不一致');
    bytes += part.length;
  }
  assert.equal(bytes, reference.length);

  let script = data.toString('utf8', end);
  function patch(key, replacement) {
    assert(script.includes(key) && script.indexOf(key) === script.lastIndexOf(key), '模板接口不匹配');
    script = script.replace(key, () => replacement);
  }
  const geometry = script.indexOf('function ecoGeometry(p){');
  const draw = script.indexOf('function ecosystem(p){');
  assert(geometry >= 0 && draw > geometry, '公转绘制接口不匹配');
  patch(script.slice(geometry, draw), fs.readFileSync(require.resolve('./orbit.cjs'), 'utf8'));
  patch('function tick(){if(!frame)frame=requestAnimationFrame(run)}', 'function tick(){}');
  patch('function syncEco(value){', 'function syncEco(value){return;');
  patch('bindReport();', '(' + installClock.toString() + ')();\nbindReport();');
  fs.writeFileSync(target, data.subarray(0, end), {flag: 'wx', mode: 0o600});
  fs.appendFileSync(target, script);
}

module.exports = {prepare};
