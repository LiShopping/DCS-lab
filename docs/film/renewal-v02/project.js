// Keep two textures resident. If WebGL2 is unavailable, keep the original JPEG sequence.
function projector() {
  const surface = document.createElement('canvas');
  surface.width = W;
  surface.height = H;
  const gl = surface.getContext('webgl2', {
    alpha: false,
    antialias: false,
    depth: false,
    preserveDrawingBuffer: false,
  });
  if (!gl) return null;
  const program = gl.createProgram();
  function compile(type, src) {
    const shader = gl.createShader(type);
    gl.shaderSource(shader, '#version 300 es\n' + src);
    gl.compileShader(shader);
    if (!gl.getShaderParameter(shader, gl.COMPILE_STATUS)) return false;
    gl.attachShader(program, shader);
    return true;
  }
  if (
    !compile(
      gl.VERTEX_SHADER,
      `
 out vec2 uv;
 void main(){
   vec2 p=vec2((gl_VertexID<<1)&2,gl_VertexID&2);
   gl_Position=vec4(p*2.-1.,0.,1.);
   uv=vec2(p.x,1.-p.y);
 }`,
    )
  )
    return null;
  if (
    !compile(
      gl.FRAGMENT_SHADER,
      `
 precision highp float;
 in vec2 uv;
 uniform mat3 m1,m2;
 uniform sampler2D a,b;
 uniform float t;
 out vec4 pixel;
 float inside(vec2 q){
   vec2 e=min(q,1.-q)*vec2(960.,540.);
   return smoothstep(0.,12.,min(e.x,e.y));
 }
 void main(){
   vec3 x=m1*vec3(uv,1.),y=m2*vec3(uv,1.);
   vec2 u=x.xy/x.z,v=y.xy/y.z;
   vec3 first=texture(a,u).rgb,last=texture(b,v).rgb;
   float error=length(first-last);
   float span=mix(.235,.018,smoothstep(.017,.115,error));
   float k=smoothstep(.463-span,.463+span,t);
   float s=inside(u),r=inside(v);
   k=mix(1.-s+s*k,r*k,step(r,s));
   pixel=vec4(mix(first,last,k),1.);
 }`,
    )
  )
    return null;
  gl.linkProgram(program);
  if (!gl.getProgramParameter(program, gl.LINK_STATUS)) return null;
  gl.useProgram(program);
  const loc = (n) => gl.getUniformLocation(program, n);
  const ma = loc('m1'),
    mb = loc('m2'),
    time = loc('t'),
    slots = [-1, -1],
    sa = loc('a'),
    sb = loc('b');
  for (let s = 0; s < 2; s++) {
    gl.activeTexture(gl.TEXTURE0 + s);
    gl.bindTexture(gl.TEXTURE_2D, gl.createTexture());
    for (const name of [gl.TEXTURE_WRAP_S, gl.TEXTURE_WRAP_T])
      gl.texParameteri(gl.TEXTURE_2D, name, gl.CLAMP_TO_EDGE);
    for (const name of [gl.TEXTURE_MIN_FILTER, gl.TEXTURE_MAG_FILTER])
      gl.texParameteri(gl.TEXTURE_2D, name, gl.LINEAR);
  }
  return (i, t) => {
    if (gl.isContextLost()) return false;
    const a = optics.camera[i],
      b = optics.camera[i + 1],
      v = a.map((x, k) => mix(x, b[k], t));
    for (const j of [i, i + 1]) {
      const s = j % 2;
      if (slots[s] !== j) {
        gl.activeTexture(gl.TEXTURE0 + s);
        gl.texImage2D(gl.TEXTURE_2D, 0, gl.RGBA, gl.RGBA, gl.UNSIGNED_BYTE, photos[j]);
        slots[s] = j;
      }
    }
    gl.uniform1i(sa, i % 2);
    gl.uniform1i(sb, (i + 1) % 2);
    gl.uniform1f(time, t);
    gl.uniformMatrix3fv(ma, false, projection(v, a, optics.depth[i]));
    gl.uniformMatrix3fv(mb, false, projection(v, b, optics.depth[i]));
    gl.drawArrays(gl.TRIANGLES, 0, 3);
    ctx.drawImage(surface, 0, 0);
    return true;
  };
}
let project;
