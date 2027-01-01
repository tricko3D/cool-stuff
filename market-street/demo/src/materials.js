import { data } from './data.js';
import * as THREE from 'three'; import { relief, HEAD as POM } from './relief.js';
const T = new THREE.TextureLoader();
const tex = (u, srgb) => { const t = T.load(u); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 8; if (srgb) t.colorSpace = THREE.SRGBColorSpace; return t; };
export const light = { uA: { value: null }, uB: { value: null }, uLo: { value: new THREE.Vector3() }, uSpan: { value: new THREE.Vector3(1, 1, 1) }, uGain: { value: 1 } };
export const time = { value: 0 };
/** 1 = anime look (flat light bands, tinted shade, crisp highlights), 0 = the earlier soft look. Both live in the same shaders, so switching is instant. */
/** Shadow samples per pixel: fewer on phones. */
export const few = { value: 18 };
export const toon = { value: 1 };
export async function loadLight(base) {
  const [j, b] = await Promise.all([fetch(base + 'light.json').then(r => r.json()), data(base + 'light_grid.json').then(u => u.buffer)]);
  const half = b.byteLength / 2, make = o => { const t = new THREE.Data3DTexture(new Uint8Array(b, o, half), ...j.dim); t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t; };
  light.uA.value = make(0); light.uB.value = make(half); light.uLo.value.fromArray(j.lo).subScalar(j.step / 2); light.uSpan.value.set(...j.dim).multiplyScalar(j.step);
}
// Every lit material shares this: baked sky and bounce light from the grid, a fixed sun shadow for the street and a moving one for characters.
const HEAD = `uniform sampler3D uA,uB;uniform vec3 uSunW;uniform sampler2D uBr;uniform mat4 uS0,uS1;uniform vec3 uLo,uSpan;uniform float uGain;varying vec3 vW;varying vec3 vWN;
vec4 grid(vec3 n,out vec3 dir){vec3 q=clamp((vW+n*.3-uLo)/uSpan,.001,.999);vec4 a=texture(uA,q);dir=(texture(uB,q).xyz-.5)*4.;return vec4(a.rgb*a.rgb*4.,a.a);}`;
const LIGHTS = THREE.ShaderChunk.lights_fragment_begin.replace(/(directLight\.color \*= \( directLight\.visible && receiveShadow \) \? getShadow\( directionalShadowMap\[ i \][\s\S]*?: 1\.0;)/, `$1
#if UNROLLED_LOOP_INDEX == 0 && NUM_DIR_LIGHT_SHADOWS > 1
 if(receiveShadow){DirectionalLightShadow s1=directionalLightShadows[1];directLight.color*=getShadow(directionalShadowMap[1],s1.shadowMapSize,s1.shadowIntensity,s1.shadowBias,s1.shadowRadius,vDirectionalShadowCoord[1]);}
#endif`);
const LIT = '#define softSun(a,b,c,d,e,f) (uToon>.5?1.:getShadow(a,b,c,d,e,f))\n' + LIGHTS.replaceAll('getShadow(', 'softSun(').replace(/(getDirectionalLightInfo\( directionalLight, directLight \);)/, `$1
#if UNROLLED_LOOP_INDEX == 0
 gOther=reflectedLight.directDiffuse;
#endif`).replace(/(vDirectionalShadowCoord\[1\]\);\}\s*#endif)/, `$1
#if UNROLLED_LOOP_INDEX == 0
 gShade=dot(directLight.color,vec3(1.))/max(dot(directionalLight.color,vec3(1.)),1e-4);
#endif`);
if (!/gOther/.test(LIT) || !/gShade/.test(LIT)) console.warn('toon patch missed');
// Brush strokes as a small repeating picture: r = bristle streaks, g = slow watercolour wash, b = paper grain.
function brush() {
  const N = 512, d = new Uint8Array(N * N * 4), rnd = (x, y, s) => { const v = Math.sin(x * 127.1 + y * 311.7 + s * 74.7) * 43758.5453; return v - Math.floor(v); };
  const noise = (x, y, nx, ny, s) => { const a = x * nx / N, b = y * ny / N, i = Math.floor(a), j = Math.floor(b), f = a - i, g = b - j, u = f * f * (3 - 2 * f), v = g * g * (3 - 2 * g), q = (m, n) => rnd((i + m) % nx, (j + n) % ny, s); return (q(0, 0) * (1 - u) + q(1, 0) * u) * (1 - v) + (q(0, 1) * (1 - u) + q(1, 1) * u) * v; };
  for (let y = 0; y < N; y++) for (let x = 0; x < N; x++) { const k = (y * N + x) * 4, sx = x + 14 * noise(x, y, 6, 6, 9), sy = (y + 26 * noise(x, y, 5, 5, 8)) % N; d[k] = 255 * (noise(sx % N, sy, 5, 30, 1) * .5 + noise(sx % N, sy, 9, 74, 2) * .32 + noise(sx % N, sy, 20, 150, 3) * .18); d[k + 1] = 255 * (noise(x, y, 4, 4, 4) * .55 + noise(x, y, 9, 8, 5) * .3 + noise(x, y, 21, 19, 6) * .15); d[k + 2] = 255 * (noise(x, y, 90, 90, 7) * .6 + noise(x, y, 200, 200, 10) * .4); d[k + 3] = 255; }
  const t = new THREE.DataTexture(d, N, N); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.magFilter = THREE.LinearFilter; t.minFilter = THREE.LinearMipmapLinearFilter; t.generateMipmaps = true; t.anisotropy = 4; t.needsUpdate = true; return t;
}
Object.assign(light, { uSunW: { value: new THREE.Vector3(0, 1, 0) }, uS0: { value: new THREE.Matrix4() }, uS1: { value: new THREE.Matrix4() }, uBr: { value: brush() } });
// How much sun reaches a small patch around this point, read along the surface with fixed samples (no dither). Cutting that at one half gives a clean, smooth shadow edge.
// The start point is lifted off the surface, more so where light only grazes it, so a surface never shadows itself in specks.
const PAINT = `#if defined(USE_SHADOWMAP)&&NUM_DIR_LIGHT_SHADOWS>1
#define PAINTED
float tap(vec3 o){vec3 a=vDirectionalShadowCoord[0].xyz+mat3(uS0)*o,b=vDirectionalShadowCoord[1].xyz+mat3(uS1)*o;
 float s=all(lessThan(abs(a-.5),vec3(.5)))?texture(directionalShadowMap[0],vec3(a.xy,a.z+directionalLightShadows[0].shadowBias)):1.;
 return all(lessThan(abs(b-.5),vec3(.5)))?min(s,texture(directionalShadowMap[1],vec3(b.xy,b.z+directionalLightShadows[1].shadowBias))):s;}
float patchSun(vec3 n,float r){vec3 t=normalize(abs(n.y)>.7?cross(n,vec3(0.,0.,1.)):cross(n,vec3(0.,1.,0.))),b=cross(n,t);float gz=1.-clamp(dot(n,uSunW),0.,1.);vec3 up=n*(.012+.05*gz*gz);float s=tap(up)*2.;
 for(int i=0;i<TAPS;i++){float a=float(i)*2.39996+.4,q=r*sqrt((float(i)+.8)/float(TAPS));s+=tap(up+(t*cos(a)+b*sin(a))*q);}return s/float(TAPS+2);}
#endif
float hard(float x,float e,float m){float w=clamp(fwidth(x)*.8,m,.2);return smoothstep(e-w,e+w,x);}
vec3 strokes(float k){vec3 p=vW*k,w=tw();mat2 R=mat2(.86,.5,-.5,.86);return texture2D(uBr,R*p.zy).rgb*w.x+texture2D(uBr,R*p.xz).rgb*w.y+texture2D(uBr,R*p.xy).rgb*w.z;}
`;
// Anime light: one sunlit tone, one tinted shade tone, a hard highlight, and a rim on her.
const CEL = `if(uToon>.5){
 vec3 sunD=directionalLights[0].direction,sunC=directionalLights[0].color,base=normalize((viewMatrix*vec4(vWN,0.)).xyz)*(dot(normalize((viewMatrix*vec4(vWN,0.)).xyz),normal)<0.?-1.:1.);
 #ifdef HERO
 vec3 tn=normalize(mix(base,normal,.12));
 #else

 #ifdef GRAIN
 vec3 tn=base;
 #else
 vec3 tn=base;
 #endif
 #ifdef CLUMP
 tn=normalize((viewMatrix*vec4(normalize(vCl+vWN*.3),0.)).xyz);
 #endif
 #endif
 #ifdef POM
 {vec3 q=(viewMatrix*vec4(pN,0.)).xyz;tn=normalize(mix(tn,q,pFade*pForm));}
 #endif
 float nl=dot(tn,sunD);
 #if defined(THIN)&&!defined(CLOTH)
 nl=max(nl,-nl*.9);
 #endif
 #ifdef CLUMP
 nl=dot(tn,sunD);
 #endif
 #ifdef HERO
 #ifdef PAINTED
 if(receiveShadow)gShade=patchSun(normalize(vWN),.022);
 #endif
 float fell=hard(gShade,.5,.03),band=hard(nl,.09,.004),k=band*fell,pool=0.;vec3 br=vec3(.5),wash=vec3(.5);
 #else
 vec3 br=strokes(.75),wash=strokes(.21);float bri=clamp((br.r-.5)*2.6,-1.,1.);
 #ifdef PAINTED
 if(receiveShadow)gShade=patchSun(normalize(vWN),SPREAD);
 #ifdef CLUMP
 gShade=mix(gShade,1.,.4);
 #endif
 #endif
 float edge=gShade,fell=hard(edge,.5,.03),band=hard(nl,.09,.004),k=band*fell;
 #ifdef POM
 k*=pSun;
 #endif
 float pool=smoothstep(.05,.45,edge)*(1.-fell)*band*.7; // pigment gathers just inside the edge
 #endif
 vec3 alb=diffuseColor.rgb*mix(1.,.75,metalnessFactor);
 #ifdef CLUMP
 {float t=dot(alb,vec3(.3,.6,.1));float hi=hard(nl,.48,.02);alb=mix(alb,mix(vec3(.80,.34,.52),vec3(.80,.46,.57),hi),.8);}
 #endif
 float deep=smoothstep(.0,.07,nl+.42); // a second, darker tone on sides turned far away
 vec3 shade=gIrr*RECIPROCAL_PI*vec3(.98,.80,1.10)*mix(.82,1.,deep);
 #ifdef HERO
 const float SUN=.50; // light paint burns out under the full sun
 #else
 const float SUN=.78;
 #endif
 #ifdef HERO
 shade=mix(shade,(sunC*RECIPROCAL_PI*SUN+shade)*vec3(.60,.36,.58)*clamp(dot(shade,vec3(.33))*1.6,.45,1.),.6);
 #endif
 #ifndef HERO
 {float wv=clamp((wash.g-.5)*2.8,-1.,1.);vec3 tint=mix(vec3(.80,.90,1.16),vec3(1.16,.90,.98),wv*.5+.5); // the shade drifts between blue and rose
 tint*=1.+.16*clamp((wash.r-.5)*2.6,-1.,1.)+.035*bri;shade*=mix(tint,tint*vec3(.66,.58,.80),pool*.8);
 alb*=1.+k*.02*bri;}
 #endif
 #ifdef POM
 {float v=smoothstep(.45,.85,pDeep)*pFade;
 #if !defined(GRAIN)&&!defined(GROUND)
 if(rBark<.5)v=max(v*.12,smoothstep(.12,.5,1.-dot(pN,normalize(vWN)))*.8); // chips in plaster show by their rim, not as a stain
 #endif
alb=mix(alb,alb*vec3(.50,.40,.50),v*.75);shade*=1.-.25*v;}
 #endif
 vec3 c=alb*(shade+sunC*RECIPROCAL_PI*k*SUN)+gOther;
 float rf=clamp(roughnessFactor,.08,1.),nh=max(dot(tn,normalize(sunD+geometryViewDir)),0.),sp=hard(pow(nh,mix(260.,14.,sqrt(rf))),.5,.02);
 c+=sp*k*pow(1.-rf,1.5)*mix(vec3(1.),alb*2.,metalnessFactor)*sunC*.28;
 c+=reflectedLight.indirectSpecular*mix(.35,.8,max(metalnessFactor,1.-smoothstep(.05,.3,rf)));
 #ifdef USE_CLEARCOAT
 c+=clearcoatSpecularIndirect*material.clearcoat*.35;
 #endif
 #ifdef HERO
 float fr=1.-max(dot(normalize(vNormal)*faceDirection,geometryViewDir),0.);c+=smoothstep(.66,.74,fr)*smoothstep(-.35,.25,nl)*mix(.35,1.,fell)*(alb*.7+.04)*sunC*.11;
 #endif
 #ifdef GLASS
 {float q=tn.x*.8+tn.y;c=vec3(.006,.002,.005)+vec3(.20,.10,.16)*(step(.30,q)*step(q,.50)+step(.55,q)*step(q,.60))+vec3(.3,.12,.2)*smoothstep(.80,.84,fr);}
 #endif
 #ifdef FILM
 {float e=smoothstep(.56,.62,fr);diffuseColor.a=.05+.22*e+.4*sp*k;c=vec3(1.,.84,.92)*(shade+sunC*RECIPROCAL_PI*fell*.28);}
 #endif
 outgoingLight=c+totalEmissiveRadiance;
}
#include <opaque_fragment>
#if defined(HERO)&&defined(OPAQUE)
 gl_FragColor.a=8.;
#elif defined(GROUND)
 gl_FragColor.a=.7;
#elif defined(THIN)&&defined(OPAQUE)
 gl_FragColor.a=.4;
#endif`;
if (LIGHTS === THREE.ShaderChunk.lights_fragment_begin) console.warn('shadow patch missed');
const MAPS = THREE.ShaderChunk.lights_fragment_maps.replace('irradiance += getIBLIrradiance( geometryNormal );', '').replace('#if defined( RE_IndirectDiffuse )', `#if defined( RE_IndirectDiffuse )
{vec3 gd;vec3 wn=inverseTransformDirection(normal,viewMatrix);vec4 g=grid(normalize(vWN),gd);irradiance+=uGain*PI*g.rgb*mix(max(.15,1.+dot(gd,wn)),1.,uToon*.55);gIrr=irradiance;gSky=mix(.12,1.,smoothstep(.0,.5,g.a));}`);
if (/getIBLIrradiance/.test(MAPS) || !/grid/.test(MAPS)) console.warn('light grid patch missed');
export function lit(m, o = {}) {
  m.onBeforeCompile = s => {
    Object.assign(s.uniforms, light, { uPom: relief.uPom, uFar: relief.uFar, uRel: relief.uRel, uPlan: relief.uPlan, uSunW: light.uSunW, uToon: toon, uTime: time, uN: { value: o.n || null }, uCol: { value: o.a || null } });
    const def = `#define TAPS ${o.hero ? Math.min(8, few.value) : few.value}\n#define SPREAD ${o.clump ? '.11' : '.06'}\n` + (o.tri ? `#define TRI ${o.tri.toFixed(4)}\n` : '') + (o.a ? '#define ALB\n' : '') + (o.n ? '#define DET\n' : '') + (o.ground ? '#define GROUND\n' : '') + (o.baked ? '#define BAKED\n' : '') + (o.hero ? '#define HERO\n' : '') + (o.film ? '#define FILM\n' : '') + (o.glass ? '#define GLASS\n' : '') + (o.print ? '#define PRINT\n' : '') + (o.pom ? '#define POM\n' : '') + (o.grain ? '#define GRAIN\n' : '') + (o.cloth ? '#define CLOTH\n' : '') + (o.clump ? '#define CLUMP\n' : '') + (o.calm ? `#define CALM ${o.calm.toFixed(3)}\n` : '') + (o.through ? '#define THIN\n' : '');
    s.vertexShader = def + '#ifdef CLUMP\nattribute vec3 aN;varying vec3 vCl;\n#endif\nvarying vec3 vW;varying vec3 vWN;varying vec2 vUu;uniform float uTime;\n' + s.vertexShader
      .replace('#include <color_vertex>', '#include <color_vertex>\n#if defined(USE_COLOR)&&defined(BAKED)\nvColor*=vColor;\n#endif')
      .replace('#include <begin_vertex>', `#include <begin_vertex>\nvUu=uv*${(o.uv || 1).toFixed(3)};` + (o.sway ? `
 {mat4 mm=modelMatrix;\n#ifdef USE_INSTANCING\nmm=mm*instanceMatrix;\n#endif
 vec3 w0=(mm*vec4(transformed,1.)).xyz;float k=${o.sway.toFixed(3)};vec3 dw=vec3(sin(uTime*1.3+w0.x*.9+w0.z*.7)+.5*sin(uTime*3.1+w0.z*2.3+w0.y*3.),.3*sin(uTime*2.3+w0.x*2.),cos(uTime*1.1+w0.z*.8))*k;transformed+=(inverse(mat3(mm))*dw);}` : ''))
      .replace('#include <worldpos_vertex>', `#include <worldpos_vertex>
 {vec4 w=vec4(transformed,1.);vec3 nn=objectNormal;\n#ifdef USE_BATCHING\n w=batchingMatrix*w;\n#endif\n#ifdef USE_INSTANCING\n w=instanceMatrix*w;nn=mat3(instanceMatrix)*nn;\n#endif\n \n#ifdef CLUMP\n vCl=aN;\n#endif\n vW=(modelMatrix*w).xyz;vWN=normalize(mat3(modelMatrix)*nn);}`);
    s.fragmentShader = def + '#ifdef CLUMP\nvarying vec3 vCl;\n#endif\nvarying vec2 vUu;uniform sampler2D uN,uCol;uniform float uTime,uToon;float gSky=1.,gShade=1.;vec3 gIrr=vec3(0.),gOther=vec3(0.);vec3 gDet=vec3(.5,.5,1.);\n' + HEAD + `
vec3 tw(){vec3 w=pow(abs(vWN),vec3(4.));return w/(w.x+w.y+w.z);}
` + '#ifdef POM\n#define vU pU\n#else\n#define vU vUu\n#endif\n' + s.fragmentShader
      .replace('#include <clipping_planes_fragment>', '#include <clipping_planes_fragment>\n#ifdef POM\ntrace(uSunW);\n#endif').replace('void main() {', (o.pom ? POM() : '') + 'void main() {')
      .replace('#include <shadowmap_pars_fragment>', '#include <shadowmap_pars_fragment>\n' + PAINT)
      .replace('#include <map_fragment>', `#if defined(USE_MAP)&&defined(HERO)&&!defined(PRINT)
 {vec4 tc=texture2D(map,vMapUv,uToon*1.8);if(uToon>.5){float g=dot(tc.rgb,vec3(.3,.6,.1));tc.rgb=max(mix(vec3(g),tc.rgb,1.08),0.);tc.rgb=mix(tc.rgb,pow(tc.rgb,vec3(.82)),smoothstep(.08,.3,g));}diffuseColor*=tc;}
#else
#include <map_fragment>
#endif`)
      .replace('#include <color_fragment>', `#include <color_fragment>
#ifdef DET
#ifdef TRI
 {
#ifdef POM
vec3 p=(vW+pO)*TRI,w=tw();
#else
vec3 p=vW*TRI,w=tw();
#endif
;gDet=texture2D(uN,p.zy).xyz*w.x+texture2D(uN,p.xz).xyz*w.y+texture2D(uN,p.xy).xyz*w.z;
#ifdef ALB
 float al=texture2D(uCol,p.zy).r*w.x+texture2D(uCol,p.xz).r*w.y+texture2D(uCol,p.xy).r*w.z;diffuseColor.rgb*=mix(al,.93,uToon);
#endif
 }
#else
 gDet=texture2D(uN,vU).xyz;
#ifdef ALB
 {float al=texture2D(uCol,vU).r;
#ifdef GRAIN
 if(uToon>.5){float m=texture2D(uCol,vU,5.).r,q=(m-al)/m;al=m*(1.04-.34*smoothstep(.07,.11,q)+.10*smoothstep(.06,.10,-q));} // a few clear strokes of grain
#else
 al=mix(al,texture2D(uCol,vU,4.).r,uToon);
#endif
 diffuseColor.rgb*=al;}
#endif
#endif
#endif
 ${o.color || ''}
#ifdef CALM
 if(uToon>.5){float y=max(dot(diffuseColor.rgb,vec3(.3,.6,.1)),.01);diffuseColor.rgb*=CALM*pow(y/CALM,.42)/y;} // stains fade into one wall colour
#endif`)
      .replace('#include <roughnessmap_fragment>', !o.n ? '#include <roughnessmap_fragment>' : `float roughnessFactor=clamp(roughness*(1.+1.4*(gDet.z-${(o.mid ?? .85).toFixed(3)})),.04,1.);`)
      .replace('#include <normal_fragment_maps>', `#include <normal_fragment_maps>
#ifdef DET
 {vec2 d=(gDet.xy-.5)*${(2 * (o.bump || 1)).toFixed(3)};
#ifdef TRI
 vec3 a=abs(vWN);vec3 t=a.y>a.x&&a.y>a.z?vec3(d.x,0.,-d.y):a.x>a.z?vec3(0.,d.y,d.x):vec3(d.x,d.y,0.);normal=normalize(normal+(viewMatrix*vec4(t,0.)).xyz);
#else
 vec3 q0=dFdx(-vViewPosition),q1=dFdy(-vViewPosition);vec2 s0=dFdx(vUu),s1=dFdy(vUu);vec3 c1=cross(q1,normal),c0=cross(normal,q0);vec3 tt=c1*s0.x+c0*s1.x,bb=c1*s0.y+c0*s1.y;float dt=max(dot(tt,tt),dot(bb,bb));if(dt>0.)normal=normalize(normal+(tt*d.x+bb*d.y)*inversesqrt(dt)*faceDirection);
#endif
 }
#endif`)
      .replace('#include <opaque_fragment>', CEL).replace('#include <lights_fragment_begin>', '#ifdef POM\nnormal=normalize(normal+(viewMatrix*vec4(pN-normalize(vWN),0.)).xyz*(1.-uToon));\n#endif\n' + LIT).replace('#include <lights_fragment_maps>', MAPS)
      .replace('#include <lights_fragment_end>', 'radiance*=gSky;\n#include <lights_fragment_end>' + (o.through ? `\n{float back=max(0.,-dot(normal,directionalLights[0].direction));vec3 c=directionalLights[0].color;
#if NUM_DIR_LIGHT_SHADOWS>0
 DirectionalLightShadow s0=directionalLightShadows[0];if(receiveShadow)c*=getShadow(directionalShadowMap[0],s0.shadowMapSize,s0.shadowIntensity,s0.shadowBias,s0.shadowRadius,vDirectionalShadowCoord[0]);
#endif
 reflectedLight.directDiffuse+=c*back*diffuseColor.rgb*${(o.through / Math.PI).toFixed(4)};}` : ''));
    o.extra?.(s);
  };
  m.customProgramCacheKey = () => JSON.stringify({ ...o, a: !!o.a, n: !!o.n, extra: !!o.extra });
  return m;
}
export function materials(base) {
  const S = (p, o) => lit(new THREE.MeshStandardMaterial({ vertexColors: true, ...p }), { baked: 1, ...o });
  const n = k => tex(`${base}tex/${k}_n.webp`), a = k => tex(`${base}tex/${k}_a.webp`, 1);
  const pn = n('painted'), glow = (r, g, b) => new THREE.MeshBasicMaterial({ color: new THREE.Color(r, g, b) });
  const mn = n('mineral'), ma = a('mineral');
  const pic = (k, o) => new THREE.MeshBasicMaterial({ map: (() => { const t = T.load(`${base}tex/${k}.webp`); t.colorSpace = THREE.SRGBColorSpace; t.flipY = false; return t; })(), transparent: true, depthWrite: false, side: THREE.DoubleSide, ...o });
  const gc = tex(base + 'ground.webp', 1), gn = tex(base + 'ground_n.webp'); gc.flipY = gn.flipY = false;
  const M = {
    mineral: S({ roughness: .9 }, { tri: 1.1, a: ma, n: mn, bump: .8, mid: .92, calm: .52, pom: 1 }),
    ground: S({ roughness: .85 }, { ground: 1, pom: 1, tri: 1.1, a: ma, n: mn, bump: .5, mid: .92, color: `{vec2 g=(vU-vec2(-15.3,9.75))/vec2(27.412,32.25);vec3 gc=texture2D(uGC,g).rgb;if(uToon>.5){vec3 m=texture2D(uGC,g,5.).rgb;float y=dot(texture2D(uGC,g,-.5).rgb,vec3(.3,.6,.1)),ym=dot(m,vec3(.3,.6,.1)),q=(ym-y)/ym;
 q*=smoothstep(.86,.985,vWN.y);gc=m*(1.02-.10*smoothstep(.07,.10,q)+.09*smoothstep(.07,.10,-q))*mix(1.,.42,smoothstep(.24,.40,q));}diffuseColor.rgb*=gc;gG=texture2D(uGN,g).xyz;}`,
      extra: s => { s.uniforms.uGC = { value: gc }; s.uniforms.uGN = { value: gn }; s.fragmentShader = 'uniform sampler2D uGC,uGN;vec3 gG;\n' + s.fragmentShader.replace('#include <normal_fragment_maps>', '').replace('#include <lights_physical_fragment>', `{vec2 d=(gG.xy-.5)*2.4;vec3 q0=dFdx(-vViewPosition),q1=dFdy(-vViewPosition);vec2 s0=dFdx(vUu),s1=dFdy(vUu);vec3 c1=cross(q1,normal),c0=cross(normal,q0);vec3 tt=c1*s0.x+c0*s1.x,bb=c1*s0.y+c0*s1.y;normal=normalize(normal+(tt*d.x+bb*d.y)*inversesqrt(max(max(dot(tt,tt),dot(bb,bb)),1e-12)));}\n#include <lights_physical_fragment>`); } }),
    painted: S({ roughness: .5 }, { tri: 2.2, n: pn, mid: .76 }),
    metal: S({ roughness: .42, metalness: .55 }, { tri: 2.6, n: n('metal'), bump: .9, mid: .69 }),
    wood: S({ roughness: .72 }, { uv: 1, grain: 1, pom: 1, a: a('wood'), n: n('wood'), bump: .9, mid: .88 }),
    leaf: S({ roughness: .6, side: THREE.DoubleSide }, { uv: 1, a: a('leaf'), n: n('leaf'), bump: .7, mid: .85, through: .8, sway: .006 }),
    petal: S({ roughness: .7, side: THREE.DoubleSide }, { through: .8 }),
    produce: S({ roughness: .5 }, { tri: 7, n: pn, bump: .9, mid: .76 }),
    fabric: S({ roughness: .9, side: THREE.DoubleSide }, { uv: 4, a: a('fabric'), n: n('fabric'), bump: .35, mid: .95, cloth: 1, through: .5, sway: .008 }),
    window: lit(new THREE.MeshStandardMaterial({ color: new THREE.Color(.05, .075, .09), roughness: .08, envMapIntensity: 1.6 })),
    clear: lit(new THREE.MeshStandardMaterial({ color: new THREE.Color(.82, .94, .9), roughness: .05, transparent: true, opacity: .16, depthWrite: false, envMapIntensity: 2 })),
    cyan: glow(.2, 1.55, 1.9), amber: glow(2.1, 1.05, .3), flame: glow(6, 3, 1), screen: glow(.03, .28, .36),
    far: new THREE.MeshLambertMaterial({ vertexColors: true }),
    cloud0: pic('cloud0'), cloud1: pic('cloud1'), cloud2: pic('cloud2'), sign0: pic('sign0', { color: new THREE.Color(.5, 1.7, 2) }),
  };
  M.far.onBeforeCompile = s => { s.uniforms.uToon = toon; s.vertexShader = s.vertexShader.replace('#include <color_vertex>', '#include <color_vertex>\nvColor*=vColor;'); s.fragmentShader = 'uniform float uToon;\n' + s.fragmentShader.replace('#include <opaque_fragment>', `if(uToon>.5){vec3 L=directionalLights[0].direction;float nl=dot(normalize(vNormal),L),y=max(dot(diffuseColor.rgb,vec3(.3,.6,.1)),.01);vec3 a=diffuseColor.rgb*.5*pow(y/.5,.5)/y;outgoingLight=a*mix(vec3(.50,.60,1.02),vec3(1.55,1.42,1.28),smoothstep(.02,.08,nl));}
#include <opaque_fragment>
gl_FragColor.a=2.5;`); };
  for (const k of ['cloud0', 'cloud1', 'cloud2']) M[k].onBeforeCompile = s => { s.uniforms.uToon = toon; s.fragmentShader = 'uniform float uToon;\n' + s.fragmentShader.replace('#include <map_fragment>', `#include <map_fragment>
if(uToon>.5){vec4 b=texture2D(map,vMapUv,1.5);float y=dot(b.rgb,vec3(.33)),w=fwidth(b.a)+.01;diffuseColor.a=smoothstep(.34-w,.34+w,b.a)*.96;diffuseColor.rgb=mix(vec3(.62,.70,.95),vec3(1.18,1.16,1.15),smoothstep(.50,.54,b.a+(y-.6)*.4));}`); };
  const open = pic('sign1', { color: new THREE.Color(1.9, 1.3, .6) }); for (const i of [1, 2, 3, 4]) M['sign' + i] = open;
  for (const i of [0, 1, 2, 3]) M['print' + i] = lit(new THREE.MeshStandardMaterial({ map: pic('print' + i).map, transparent: true, depthWrite: false, roughness: .6, polygonOffset: true, polygonOffsetFactor: -2 }));
  const bt = T.load(base + 'tex/blossom.webp'); bt.colorSpace = THREE.SRGBColorSpace; bt.flipY = false; bt.anisotropy = 4;
  M.blossom = lit(new THREE.MeshStandardMaterial({ map: bt, alphaTest: .35, side: THREE.DoubleSide, roughness: .8 }), { through: .9, sway: .012, clump: 1, color: 'diffuseColor.rgb*=vec3(1.1,.84,.92);' });
  return M;
}
