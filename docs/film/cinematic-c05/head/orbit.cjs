// 第 15 幕。由 prepare.cjs 放入模板绘制闭包，沿用模板的模型位置、缓动与画布坐标。
// p 是模板内部的连续位置，停留点为 16。ecoAngle 则来自 48 fps 的全段时钟。
function ecoGeometry(p) {
  const [mx, my, r] = modelPose(p);
  const approach = s(15.08, 15.777, p);
  const leave = s(16.186, 16.93, p);
  const spread = approach * (1 - leave);
  return {
    mx, my, r, spread, v: p - 16,
    x: mix(mx, ECO_X, spread), y: mix(my, ECO_Y, spread),
    rx: mix(196, ECO_RX, approach) + 194 * leave,
    ry: mix(97, ECO_RY, approach) - 66 * leave,
    tilt: (1 - approach) * 0.32 - 0.39 * leave,
    depth: 1 - spread,
    phase: ecoAngle - PI / 2 - 0.9 * (1 - approach) - 0.86 * leave,
  };
}

// 入场和退场有纵深，讲解停留时收回透视，七个位置维持等尺度。
function ecoXY(g, t, lane = 0) {
  const z = sin(t);
  const x = (g.rx + lane) * cos(t);
  const y = (g.ry + lane * 0.8) * z;
  const k = 1 + g.depth * 0.24 * z;
  return [g.x + k * x, g.y + k * (y + x * g.tilt) + g.depth * 48 * sin(2 * t), k];
}

function sitePose(g, i) {
  const t = g.phase + sites[i] * ecoPitch;
  const [x, y, k] = ecoXY(g, t);
  const enter = s(-0.754 + 0.052 * i, -0.324 + 0.039 * i, g.v);
  const exit = s(0.06 + 0.021 * i, 0.61 + 0.037 * i, g.v);
  const a = enter * (1 - exit);
  return {x, y, t, a, rad: 52 * k * (0.51 + 0.49 * a)};
}

// 中心标签锚定模型。外围标签只平移，保持水平。
function ecoType(el, j, d) {
  const g = ecoGeometry(16 + d);
  if (j === 1) {
    el.style.left = g.mx + 'px';
    el.style.top = g.my + 'px';
    el.style.opacity = s(-0.096, -0.028, d) * (1 - s(0.007, 0.057, d));
    return;
  }
  const i = j - 2;
  const {x, y} = sitePose(g, i);
  el.style.left = x + 'px';
  el.style.top = (y + 86) + 'px';
  el.style.opacity = s(-0.217 + 0.013 * i, -0.104 + 0.012 * i, d)
    * (1 - s(0.025 + 0.003 * i, 0.149 + 0.004 * i, d));
}
