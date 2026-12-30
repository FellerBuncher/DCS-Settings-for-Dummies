// Draws the example pictures for the settings. They are our own drawings of what a
// setting does, not DCS screenshots. Run: python tools/render_examples.py
'use strict';
const W = 960, H = 540;
const FS = `precision highp float;
uniform vec2 R, J, L; uniform float AFon, Vis, Tex, Cl, Wat, Tree, Grass, Sh, Ao, Refl, Yaw;
const vec3 SUN = vec3(.78,.55,.298);
float h1(vec2 p){p=fract(p*vec2(123.34,456.21));p+=dot(p,p+45.32);return fract(p.x*p.y);}
float n2(vec2 p){vec2 i=floor(p),f=fract(p);f=f*f*(3.-2.*f);return mix(mix(h1(i),h1(i+vec2(1,0)),f.x),mix(h1(i+vec2(0,1)),h1(i+vec2(1,1)),f.x),f.y);}
float n3(vec3 p){float z=floor(p.z);float f=fract(p.z);f=f*f*(3.-2.*f);return mix(n2(p.xy+z*37.1),n2(p.xy+(z+1.)*37.1),f);}
float fbm3(vec3 p){return n3(p)*.5+n3(p*2.1+3.)*.27+n3(p*4.3+7.)*.14+n3(p*8.9+1.)*.09;}
float box(vec3 p,vec3 b){vec3 q=abs(p)-b;return length(max(q,0.))+min(max(q.x,max(q.y,q.z)),0.);}
float cap(vec3 p,vec3 a,vec3 b,float r){vec3 k=p-a,e=b-a;return length(k-e*clamp(dot(k,e)/dot(e,e),0.,1.))-r;}
vec2 mn(vec2 a,vec2 b){return a.x<b.x?a:b;}
float shoreline(float z){return 17.5+2.5*sin(z*.045)+1.2*sin(z*.13);}
vec2 jet(vec3 p){
 p-=vec3(3.6,1.75,13.); float c=cos(.5),s=sin(.5); p.xz=mat2(c,-s,s,c)*p.xz; vec3 q=vec3(abs(p.x),p.yz);
 float bnd=length(p)-8.5; if(bnd>2.) return vec2(bnd,1.);
 float r=.62*smoothstep(-7.4,-3.,p.z)+.05; float d=length(vec2(p.x,p.y*1.1))-min(r,.65); d=max(d,abs(p.z)-7.2)*.7;
 d=min(d,box(q-vec3(.75,-.15,1.6),vec3(.33,.42,2.4))-.08);
 vec3 w=q; w.z-=w.x*.45; d=min(d,max(box(w-vec3(2.5,0.,1.),vec3(2.5,.05,1.5-min(q.x*.2,1.))),-.1+0.*q.x)*.8);
 vec3 t=q-vec3(.95,.2,4.6); t.x-=t.y*.35; t.z-=t.y*.6; d=min(d,box(t-vec3(0,.95,0),vec3(.05,1.,.75))*.75);
 vec3 e=q; e.z-=e.x*.5; d=min(d,box(e-vec3(1.8,-.1,5.3),vec3(1.1,.05,.7))*.8);
 vec2 o=vec2(d,1.);
 o=mn(o,vec2(length((p-vec3(0,.62,-3.4))*vec3(1.,1.,.42))-.55,2.));
 o=mn(o,vec2(min(cap(q,vec3(.9,-.4,1.8),vec3(1.15,-1.4,1.8),.07),min(cap(p,vec3(0,-.4,-3.6),vec3(0,-1.4,-3.6),.06),min(length((q-vec3(1.2,-1.4,1.8))*vec3(1.6,1,1))-.34,length((p-vec3(0,-1.45,-3.6))*vec3(1.6,1,1))-.28))),3.));
 return o;}
vec2 map(vec3 p,float t){
 vec2 o=vec2(1e3,0.);
 o=mn(o,jet(p));
 if(p.x<-15.){
  vec2 c=floor(p.xz/22.); vec3 q=p; q.xz=mod(p.xz,22.)-11.; float r=h1(c+3.);
  if(r>.45&&length((c+.5)*22.-vec2(-4.,-5.))<Vis&&(c.x+1.)*22.<-15.){float hh=2.5+r*r*13.; float d=box(q-vec3(0,hh,0),vec3(4.5+r*2.,hh,5.));
   d=max(d,-box(vec3(q.x-6.,mod(q.y,3.)-1.6,mod(q.z,2.6)-1.3),vec3(3.,.7,.75))); d=min(d,box(q-vec3(1.,2.*hh+.6,0),vec3(1.2,.7,1.4))); o=mn(o,vec2(d*.8,4.+r));}
 }
 {vec2 g=p.xz/6.5,c=floor(g); vec3 q=p; q.xz=(fract(g)-.5)*6.5; float r=h1(c+9.); vec2 w=(c+.5)*6.5;
  float zone=w.x<-16.?1.:(w.x>shoreline(w.y)+42.?1.:0.); vec2 bc=floor(w/22.);
  if(w.x<-15.&&h1(bc+3.)>.45) zone=0.;
  float D=length(w-vec2(-4,-5));
  if(zone*r>.28&&D<Tree&&D<Vis*1.4){q.xz-=(vec2(h1(c),h1(c+5.))-.5)*2.2; float s=2.+r*2.2; float d=length((q-vec3(0,s*1.05,0))*vec3(1.1,.72,1.1))-s*.62; d+=.18*(n3(p*2.6)-.5)*step(D,90.); d=min(d*.75,cap(q,vec3(0),vec3(0,s,0),.16)); o=mn(o,vec2(d,6.+r*.9));}
  else o.x=min(o.x,max(1.2,abs(max(abs(q.x),abs(q.z))-3.25)+.4)+max(0.,p.y-10.));}
 if(p.y<.75&&t<Grass&&abs(p.x)>12.6&&p.x<shoreline(p.z)-1.5&&p.x>-20.){vec2 c=floor(p.xz/.3); vec3 q=p; q.xz=mod(p.xz,.3)-.15; float r=h1(c); q.x-=(r-.5)*.12+q.y*q.y*(r-.4)*.7; float hh=.28+.42*r; float d=max(length(q.xz)-.035*(1.-q.y/hh),q.y-hh); o=mn(o,vec2(d*.55,8.));}
 return o;}
vec3 nor(vec3 p,float t){vec2 e=vec2(.004+.0008*t,0);float d=map(p,t).x;return normalize(vec3(map(p+e.xyy,t).x-d,map(p+e.yxy,t).x-d,map(p+e.yyx,t).x-d));}
vec3 sky(vec3 d){float y=max(d.y,0.);vec3 c=mix(vec3(.78,.86,.92),vec3(.2,.42,.74),pow(y,.45));
 c+=vec3(1.,.8,.5)*(pow(max(dot(d,SUN),0.),300.)+.12*pow(max(dot(d,SUN),0.),6.));
 float a=atan(d.x,d.z); float m=.055+.06*n2(vec2(a*5.,1.))+.022*n2(vec2(a*21.,4.))+.008*n2(vec2(a*70.,2.));
 if(d.y<m) c=mix(vec3(.4,.5,.6),c,.45+.25*n2(vec2(a*60.,d.y*160.)));
 return c;}
vec4 clouds(vec3 ro,vec3 rd){
 if(rd.y<.03) return vec4(0,0,0,1); float n=Cl>.5?70.:9.; float t0=(120.-ro.y)/rd.y,t1=min((200.-ro.y)/rd.y,t0+700.); if(t0>2600.) return vec4(0,0,0,1);
 float ds=(t1-t0)/n, t=t0+ds*(Cl>.5?h1(gl_FragCoord.xy+J*7.):h1(floor(gl_FragCoord.xy/2.))); vec3 c=vec3(0);float T=1.;
 for(int i=0;i<70;i++){ if(float(i)>=n||T<.02) break; vec3 p=ro+rd*t; float hy=(p.y-120.)/80.;
  float s=Cl>.5?fbm3(p*.0135+vec3(2.,0,5.)):n3(p*.0135+vec3(2.,0,5.))*.62+.2; float d=clamp((s-.49)*5.,0.,1.)*smoothstep(0.,.18,hy)*smoothstep(1.,.45,hy);
  if(d>.01){float s2=Cl>.5?fbm3((p+SUN*14.)*.0135+vec3(2.,0,5.)):s; float l=exp(-clamp((s2-.47)*5.,0.,1.)*1.7); float a=1.-exp(-d*ds*.055); c+=T*a*mix(vec3(.5,.56,.66),vec3(1.05,1.,.94),l*(.45+.55*hy)); T*=1.-a;}
  t+=ds;}
 float f=smoothstep(2600.,900.,t0); return vec4(c*f,mix(1.,T,f));}
float pulse(float x,float p,float d,float w){w=max(w,.002);float a=x-w*.5,b=x+w*.5;float A=floor(a/p)*d+min(fract(a/p)*p,d),B=floor(b/p)*d+min(fract(b/p)*p,d);return clamp((B-A)/w,0.,1.);}
float line(float x,float c,float hw,float w){w=max(w,.002);return clamp((min(x+w*.5,c+hw)-max(x-w*.5,c-hw))/w,0.,1.);}
vec3 ground(vec3 p,vec3 rd,float t){
 float px=1.1/R.y,ac=t*px,al=ac/max(-rd.y,.002); vec2 w=AFon>.5?vec2(ac*1.2,al*.8):vec2(max(al,ac)*2.6); float wm=max(w.x,AFon>.5?ac*2.:w.x);
 float det=Tex>.5?1.:0.; float ax=abs(p.x);
 float k=n2(p.xz*.11)*.6+n2(p.xz*.5)*.4;
 vec3 gr=mix(vec3(.2,.27,.1),vec3(.36,.36,.17),k);
 gr*=1.+det*.55*(n2(p.xz*7.)-.5)*smoothstep(.35,.05,wm)+det*.4*(n2(p.xz*2.)-.5)*smoothstep(1.4,.2,wm);
 vec3 ru=vec3(.235,.24,.25)*(.88+.24*k);
 if(det>.5){ru*=1.+.5*(n2(p.xz*17.)-.5)*smoothstep(.16,.03,wm)+.3*(n2(p.xz*5.)-.5)*smoothstep(.6,.1,wm);
  ru*=1.-.5*pulse(p.x+50.,4.,.07,w.x)-.5*pulse(p.z+50.,6.,.09,w.y);
  ru*=1.-.35*smoothstep(.62,.7,n2(vec2(p.x*1.4,p.z*.05)))*smoothstep(8.,2.,ax);}
 float mk=line(p.x,0.,.24,w.x)*pulse(p.z+4.,14.,8.,w.y);
 mk+=line(ax,10.8,.28,w.x);
 mk+=pulse(p.x+.6+90.,2.4,1.2,w.x)*step(ax,9.6)*line(p.z,36.,6.,w.y);
 mk+=line(ax,4.6,1.1,w.x)*line(p.z,72.,9.,w.y);
 ru=mix(ru,vec3(.86,.86,.82)*(Tex>.5?.85+.3*(n2(p.xz*9.)-.5)*smoothstep(.3,.05,wm):.9),clamp(mk,0.,1.));
 if(Tex<.5){vec2 q=floor(p.xz*2.2)/2.2; ru*=.9+.2*n2(q*1.7); gr*=.8+.4*n2(q);}
 return mix(ru,gr,smoothstep(12.1-w.x,12.4+w.x,ax));}
vec2 march(vec3 ro,vec3 rd,float tm,int nn){float t=.02,m=-1.;for(int i=0;i<230;i++){if(i>=nn)break;vec3 p=ro+rd*t;vec2 h=map(p,t);if(h.x<.0009*t+.0008){m=h.y;break;}t+=h.x;if(t>tm)break;}return vec2(t,m);}
float shadow(vec3 p,float t0){if(Sh<.5)return 1.;float r=1.,t=.06+.002*t0;for(int i=0;i<54;i++){vec3 q=p+SUN*t;vec2 h=(Sh<1.5)?jet(q):map(q,99.);if(h.x<.003)return 0.;r=min(r,14.*h.x/t);t+=clamp(h.x,.05,4.);if(t>46.||q.y>30.)break;}return clamp(r,0.,1.);}
float occ(vec3 p,vec3 n){if(Ao<.5)return 1.;float o=0.,s=1.;for(int i=1;i<6;i++){float h=.22*float(i);o+=(h-min(map(p+n*h,99.).x,h))*s;s*=.72;}return clamp(1.-.95*o,.12,1.);}
vec3 lit(vec3 a,vec3 p,vec3 n,float t,float spec,vec3 rd){float s=shadow(p+n*.02,t),o=occ(p,n);float d=max(dot(n,SUN),0.);
 return a*(vec3(1.5,1.36,1.12)*d*s+vec3(.38,.47,.62)*(.55+.45*n.y)*o+vec3(.12,.11,.08)*o)+spec*s*pow(max(dot(reflect(rd,n),SUN),0.),50.);}
vec3 solid(vec3 p,vec3 rd,float t,float m){vec3 n=nor(p,t),a;float sp=0.;
 if(m<1.5){a=vec3(.43,.46,.5);if(Tex>.5){a*=1.-.35*smoothstep(.035,.0,abs(fract(p.z*.9+p.x*.45)-.5)*.6)-.3*smoothstep(.03,0.,abs(fract(p.x*.8)-.5)*.6);a*=.9+.2*n3(p*4.);}else a*=.95;sp=.35;}
 else if(m<2.5){a=vec3(.1,.13,.15);sp=1.2;a+=.35*sky(reflect(rd,n));}
 else if(m<3.5)a=vec3(.09);
 else if(m<5.5){a=mix(vec3(.62,.56,.47),vec3(.55,.6,.63),fract(m*7.));if(Tex>.5&&abs(n.y)<.5){vec2 b=vec2(p.x+p.z,p.y);a*=.86+.2*n2(b*vec2(1.5,6.))+.08*n2(b*14.);a*=1.-.35*smoothstep(1.5,0.,p.y);}}
 else if(m<7.5){a=mix(vec3(.13,.22,.07),vec3(.25,.3,.1),fract(m)*1.1);a*=Tex>.5?.7+.6*n3(p*3.):.95;}
 else{a=mix(vec3(.17,.24,.07),vec3(.45,.47,.2),clamp(p.y*1.6,0.,1.));n=normalize(n+vec3(0,1.6,0));}
 return lit(a,p,n,t,sp,rd);}
vec3 trace(vec3 ro,vec3 rd){
 float tg=rd.y<-.0005?-ro.y/rd.y:1e5; vec2 h=march(ro,rd,min(tg,420.),230); vec3 c;float t;
 if(h.y>=0.&&h.x<tg){t=h.x;c=solid(ro+rd*t,rd,t,h.y);}
 else if(tg<1500.){t=tg;vec3 p=ro+rd*t;float sl=shoreline(p.z);
  if(p.x>sl&&p.x<sl+42.){vec3 n=vec3(0,1,0);
   if(Wat>.5){float f=1./(1.+t*.02);vec2 q=p.xz*vec2(1.2,2.3);n=normalize(vec3((n2(q)-.5+.5*(n2(q*3.1)-.5))*.13*f,1.,(n2(q+31.)-.5+.5*(n2(q*3.1+9.)-.5))*.13*f));}
   vec3 r=reflect(rd,n);r.y=abs(r.y);vec3 s=sky(r)*.9;if(Wat<.5)s=vec3(.4,.52,.6);
   if(Refl>.5&&Wat>.5){vec2 g=march(p+n*.05,r,240.,110);if(g.y>=0.)s=solid(p+r*g.x,r,g.x+t,g.y);}
   float fr=.12+.88*pow(1.-max(dot(-rd,n),0.),4.);c=mix(vec3(.05,.14,.17),s,fr);if(Wat>.5)c+=.9*pow(max(dot(r,SUN),0.),180.);c=mix(vec3(.36,.33,.24),c,smoothstep(0.,.9,p.x-sl));}
  else{vec3 a=ground(p,rd,t);c=lit(a,p,vec3(0,1,0),t,0.,rd);
   float wet=abs(p.x)<12.?smoothstep(.52,.6,n2(p.xz*vec2(.22,.13)+vec2(7.3,1.7)))*smoothstep(120.,40.,t):0.;
   if(wet>.01){vec3 r=reflect(rd,vec3(0,1,0));vec3 s=sky(r)*.75;if(Refl>.5){vec2 g=march(p+vec3(0,.02,0),r,160.,110);if(g.y>=0.)s=solid(p+r*g.x,r,g.x,g.y);}
    c=mix(c,mix(c*.55,s,.2+.6*pow(1.-max(-rd.y,0.),4.)),wet);}}}
 else{vec4 k=clouds(ro,rd);return sky(rd)*k.a+k.rgb;}
 return mix(c,sky(vec3(rd.x,.09,rd.z)),1.-exp(-t*t*.0000085));}
void main(){vec2 u=(2.*(gl_FragCoord.xy+J)-R)/R.y;vec3 ro=vec3(-3.2,2.7,-5.2);
 float y=.12+Yaw,pi=-.015;vec3 f=vec3(sin(y)*cos(pi),sin(pi),cos(y)*cos(pi)),r=normalize(cross(vec3(0,1,0),f)),up=cross(f,r);
 vec3 rd=normalize(u.x*r+u.y*up+1.35*f);
 if(L.x!=0.||L.y!=0.){float fd=17.5;vec3 q=ro+rd*fd/dot(rd,f);ro+=r*L.x+up*L.y;rd=normalize(q-ro);}
 vec3 c=trace(ro,rd);c=c*(2.2*c+.05)/(c*(2.1*c+.6)+.12);gl_FragColor=vec4(pow(clamp(c,0.,1.),vec3(.95)),1.);}`;
const BASE = {AFon: 1, Vis: 400, Tex: 1, Cl: 1, Wat: 1, Tree: 400, Grass: 24, Sh: 2, Ao: 1, Refl: 1, Yaw: 0};
const JOBS = {
  native: {}, dlss_quality: {scale: .667}, dlss_perf: {scale: .5}, dlss_ultra: {scale: .333}, sharpened: {scale: .5, sharp: 1.1},
  aa_off: {n: 1}, msaa2: {n: 2}, af_off: {AFon: 0}, af_on: {}, vis_low: {Vis: 45}, tex_low: {Tex: 0}, clouds_low: {Cl: 0}, water_low: {Wat: 0},
  trees_near: {Tree: 60}, grass_off: {Grass: 0}, shadows_off: {Sh: 0}, shadows_low: {Sh: 1}, ao_off: {Ao: 0}, sslr_off: {Refl: 0},
  dof_on: {n: 40, lens: .11}, mblur_on: {n: 24, yaw: .035},
};
const gl = Object.assign(document.createElement('canvas'), {width: W, height: H}).getContext('webgl', {preserveDrawingBuffer: true});
const prog = gl.createProgram();
for (const [t, s] of [[gl.VERTEX_SHADER, 'attribute vec2 a;void main(){gl_Position=vec4(a,0,1);}'], [gl.FRAGMENT_SHADER, FS]]) {
  const o = gl.createShader(t); gl.shaderSource(o, s); gl.compileShader(o);
  if (!gl.getShaderParameter(o, gl.COMPILE_STATUS)) { document.title = 'FAILED'; document.getElementById('s').textContent = gl.getShaderInfoLog(o); throw Error(gl.getShaderInfoLog(o)); }
  gl.attachShader(prog, o);
}
gl.linkProgram(prog); gl.useProgram(prog);
gl.bindBuffer(gl.ARRAY_BUFFER, gl.createBuffer());
gl.bufferData(gl.ARRAY_BUFFER, new Float32Array([-1, -1, 3, -1, -1, 3]), gl.STATIC_DRAW);
gl.enableVertexAttribArray(0); gl.bindAttribLocation(prog, 0, 'a'); gl.vertexAttribPointer(0, 2, gl.FLOAT, false, 0, 0);
const U = n => gl.getUniformLocation(prog, n);
const halton = (i, b) => { let f = 1, r = 0; while (i) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r; };
const rest = () => new Promise(r => setTimeout(r, 0));

async function draw(job) {
  const s = job.scale || 1, w = Math.round(W * s), h = Math.round(H * s), n = job.n || 8;
  gl.viewport(0, 0, w, h); gl.enable(gl.SCISSOR_TEST);
  gl.uniform2f(U('R'), w, h);
  for (const k in BASE) gl.uniform1f(U(k), k in job ? job[k] : BASE[k]);
  const sum = new Float32Array(w * h * 4), px = new Uint8Array(w * h * 4);
  for (let i = 0; i < n; i++) {
    gl.uniform2f(U('J'), n > 1 ? halton(i + 1, 2) - .5 : 0, n > 1 ? halton(i + 1, 3) - .5 : 0);
    const a = i * 2.39996, r = job.lens ? job.lens * Math.sqrt((i + .5) / n) : 0;
    gl.uniform2f(U('L'), r * Math.cos(a), r * Math.sin(a));
    gl.uniform1f(U('Yaw'), job.yaw ? job.yaw * (i / n - .5) : 0);
    for (let y = 0; y < h; y += 68) { gl.scissor(0, y, w, 68); gl.drawArrays(gl.TRIANGLES, 0, 3); gl.finish(); await rest(); }
    gl.readPixels(0, 0, w, h, gl.RGBA, gl.UNSIGNED_BYTE, px);
    for (let k = 0; k < px.length; k++) sum[k] += px[k];
  }
  const small = Object.assign(document.createElement('canvas'), {width: w, height: h}), c = small.getContext('2d'), im = c.createImageData(w, h);
  for (let y = 0; y < h; y++) for (let k = 0; k < w * 4; k++) im.data[y * w * 4 + k] = sum[(h - 1 - y) * w * 4 + k] / n;
  c.putImageData(im, 0, 0);
  const out = Object.assign(document.createElement('canvas'), {width: W, height: H}), o = out.getContext('2d');
  o.imageSmoothingQuality = 'high'; o.drawImage(small, 0, 0, W, H);
  if (job.sharp) {
    const a = o.getImageData(0, 0, W, H), b = new Uint8ClampedArray(a.data);
    for (let y = 1; y < H - 1; y++) for (let x = 1; x < W - 1; x++) for (let k = 0; k < 3; k++) {
      const i = (y * W + x) * 4 + k;
      a.data[i] = b[i] + job.sharp * (b[i] * 4 - b[i - 4] - b[i + 4] - b[i - W * 4] - b[i + W * 4]) / 2;
    }
    o.putImageData(a, 0, 0);
  }
  return out;
}

function mfd(res) {
  const c = Object.assign(document.createElement('canvas'), {width: res, height: res}), g = c.getContext('2d'), k = res / 512;
  g.scale(k, k); g.fillStyle = '#04120a'; g.fillRect(0, 0, 512, 512); g.strokeStyle = g.fillStyle = '#6dff8f'; g.lineWidth = 1.6; g.font = '15px Consolas,monospace'; g.textAlign = 'center';
  for (const r of [60, 120, 180]) { g.beginPath(); g.arc(256, 268, r, 0, 7); g.stroke(); }
  for (let a = 0; a < 36; a++) { const t = a * Math.PI / 18, q = a % 3 ? 188 : 194; g.beginPath(); g.moveTo(256 + 180 * Math.sin(t), 268 - 180 * Math.cos(t)); g.lineTo(256 + q * Math.sin(t), 268 - q * Math.cos(t)); g.stroke(); if (a % 3 == 0) g.fillText(String(a).padStart(2, '0'), 256 + 208 * Math.sin(t), 273 - 208 * Math.cos(t)); }
  g.beginPath(); g.moveTo(256, 250); g.lineTo(256, 290); g.moveTo(238, 268); g.lineTo(274, 268); g.moveTo(247, 286); g.lineTo(265, 286); g.stroke();
  g.beginPath(); g.moveTo(256, 248); g.lineTo(330, 170); g.lineTo(392, 210); g.stroke(); g.font = '12px Consolas,monospace';
  for (const [x, y, t] of [[330, 170, '2'], [392, 210, '3'], [180, 210, 'SA8'], [205, 345, 'SA15'], [320, 350, 'TKR 21X']]) { g.strokeRect(x - 5, y - 5, 10, 10); g.fillText(t, x, y + 19); }
  g.font = '15px Consolas,monospace';
  ['HSI', 'MODE', 'SCL/40', 'MK2', 'DATA'].forEach((t, i) => { g.fillText(t, 76 + i * 90, 24); });
  ['POS/INS', 'TCN', 'MENU', 'AUTO', 'SEQ 1'].forEach((t, i) => g.fillText(t, 76 + i * 90, 502));
  g.textAlign = 'left'; g.fillText('GS 412', 10, 70); g.fillText('T 438', 10, 88); g.textAlign = 'right'; g.fillText('047° / 23.6', 502, 70); g.fillText('WYPT 2', 502, 88); g.fillText('00:03:41', 502, 106);
  const out = Object.assign(document.createElement('canvas'), {width: W, height: H}), o = out.getContext('2d');
  o.fillStyle = '#23272b'; o.fillRect(0, 0, W, H); o.fillStyle = '#121416'; o.beginPath(); o.roundRect(190, 8, 580, 524, 18); o.fill();
  o.fillStyle = '#3a4046'; for (let i = 0; i < 5; i++) { for (const x of [196, 742]) { o.fillRect(x, 80 + i * 84, 22, 26); } }
  o.imageSmoothingQuality = 'high'; o.drawImage(c, 232, 22, 496, 496); return out;
}

(async () => {
  const only = new URLSearchParams(location.search).get('only'), msg = document.getElementById('s');
  const all = [...Object.entries(JOBS), ['mfd_256', null], ['mfd_1024', null]].filter(([n]) => !only || only.split(',').includes(n));
  let i = 0;
  for (const [name, job] of all) {
    msg.textContent = `${name} (${++i} of ${all.length})`;
    const c = job ? await draw(job) : mfd(+name.split('_')[1]);
    const blob = await new Promise(r => c.toBlob(r, 'image/webp', .84));
    await fetch('save?' + name, {method: 'POST', body: blob});
    document.getElementById('o').append(Object.assign(new Image(), {src: URL.createObjectURL(blob), title: name}));
  }
  document.title = msg.textContent = 'DONE';
})();
