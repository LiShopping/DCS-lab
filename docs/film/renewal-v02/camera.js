// The two real views are projected onto a common plane at the estimated focus distance.
// Camera coordinates in metres. UV origin top left, horizontal sensor 36 mm.
function basis(p) {
  const a = (p[3] * Math.PI) / 180,
    d = (p[4] * Math.PI) / 180,
    sa = Math.sin(a),
    ca = Math.cos(a),
    sd = Math.sin(d),
    cd = Math.cos(d);
  return [
    [ca, -sa, 0],
    [-sa * sd, -ca * sd, -cd],
    [sa * cd, ca * cd, -sd],
  ];
}
function projection(view, source, depth) {
  const [r, b, f] = basis(view),
    [rs, bs, fs] = basis(source);
  const width = (36 * depth) / view[5],
    height = (width * 9) / 16,
    zoom = source[5] / 36;
  const dot = (x, y) => x[0] * y[0] + x[1] * y[1] + x[2] * y[2];
  const col = (v) => {
    const z = dot(v, fs);
    return [z * 0.5 + zoom * dot(v, rs), z * 0.5 + ((zoom * 16) / 9) * dot(v, bs), z];
  };
  const dx = r.map((v) => v * width),
    dy = b.map((v) => v * height);
  const origin = f.map((v, i) => v * depth + view[i] - source[i] - (dx[i] + dy[i]) * 0.5);
  return [...col(dx), ...col(dy), ...col(origin)];
}
if (typeof module === 'object' && module.exports) module.exports = { projection };
