// Silhouette parallax occlusion mapping. Each pixel follows its line of sight down into a height field, so stones, chips, grain and bark
// cover one another and throw small shadows. On rounded shapes the surface bends away under the ray: a ray that leaves again without a hit
// is cut out, which carves the relief into the outline itself.
import * as THREE from 'three';
/** on: 1 or 0, far: metres at which the relief has faded out, steps: layers traced per pixel. */
export const relief = { uPom: { value: 1 }, uFar: { value: 15 }, uRel: { value: null }, uPlan: { value: null }, steps: 16 };
const clip = (v, a = 0, b = 1) => Math.min(b, Math.max(a, v));
/** Plan of the paving as distances: r = into the sidewalk from the kerb, g = to the nearest joint of the road slabs or kerb stones. */
function plan(W) {
  const H = Math.round(W * 32.25 / 27.412), d = new Uint8Array(W * H * 2), LX = -4.5, LZ = -30;
  for (let j = 0; j < H; j++) for (let i = 0; i < W; i++) {
    const x = -15.3 + (i + .5) / W * 27.412, z = 1 - (9.75 + (j + .5) / H * 32.25), ring = Math.hypot(x - LX, z - LZ), a = Math.max(Math.abs(x) - 1.7, LZ - z), b = ring - 6.2, h = clip(.5 + .5 * (b - a) / 2.2);
    const lane = Math.max(b * (1 - h) + a * h - 2.2 * h * (1 - h), 2.8 - ring), isle = ring < 2.8; let q = x, s = -z; if (!(z > LZ && x > -1.7)) { let t = Math.atan2(-(z - LZ), x - LX); if (t < 0) t += 2 * Math.PI; q = ring - 4.5; s = -LZ + t * 4.5; }
    let joint = .1; if (lane <= 0) { const k = s / 3.2, c = Math.floor(k), t = (k - c - .5) * 3.2, aq = Math.abs(q), oct = Math.max(aq - 1.02, Math.abs(t) - 1.5, (aq + Math.abs(t)) * .707 - 1.46); joint = Math.min(Math.abs(oct), Math.abs(-lane - .30), aq > 1.02 ? Math.abs(Math.abs(t) - 1.6) : 1, oct < 0 ? Math.abs(q + .35 * Math.sin(c * 2.3)) : 1); } else if (lane < .3) joint = Math.min(Math.abs(s - Math.floor(s) - .5), Math.abs(lane - .29));
    const k = (j * W + i) * 2; d[k] = 255 * clip(.5 + (isle ? -.5 : lane - .3) * 2); d[k + 1] = 255 * clip(joint / .1);
  }
  const t = new THREE.DataTexture(d, W, H, THREE.RGFormat); t.minFilter = t.magFilter = THREE.LinearFilter; t.unpackAlignment = 1; t.needsUpdate = true; return t;
}
export function loadRelief(base, low) {
  const t = new THREE.TextureLoader().load(base + 'tex/relief.webp'); t.wrapS = t.wrapT = THREE.RepeatWrapping; t.anisotropy = 1; relief.uRel.value = t; relief.uPlan.value = plan(low ? 1024 : 2048); if (low) { relief.steps = 9; relief.uFar.value = 9; }
}
export const HEAD = () => `#define POM_STEPS ${relief.steps}
uniform float uPom,uFar;uniform sampler2D uRel,uPlan;
vec2 pU,rU,rV;vec3 pO=vec3(0.),pN,jA,jB;float pDeep=0.,pSun=1.,pFade=0.,pForm=1.,rD=0.,rL=0.,rPave=0.,rBark=0.;
#ifdef GROUND
float ph(vec2 i){return fract(sin(i.x*127.1+i.y*311.7)*43758.5453);}
float pomH(vec3 o){vec2 u=vUu+vec2(dot(jA,o),dot(jB,o));
 if(rPave>.5){vec2 p=vec2(u.x/.23,(1.-u.y)/.44);float row=floor(p.x);p.y+=.5*(row-2.*floor(row*.5));vec2 i=vec2(row,floor(p.y)),f=(p-i)*vec2(.23,.44),e=min(f,vec2(.23,.44)-f);
  vec2 c=max(vec2(.050)-e,0.);float q=.050-length(c);return -rD*(1.-smoothstep(.004,.034,q))*.82-rD*.18*ph(i);}
 float j=textureLod(uPlan,(u-vec2(-15.3,9.75))/vec2(27.412,32.25),0.).g*.1;return -rD*.8*(1.-smoothstep(.011,.027,j));}
#elif defined(GRAIN)
float pomH(vec3 o){return -rD*(1.-textureLod(uRel,vUu+vec2(dot(jA,o),dot(jB,o)),rL).r);}
#else
float pomH(vec3 o){vec3 p=vW+o,a=abs(vWN);vec2 u=a.y>a.x&&a.y>a.z?p.xz:a.x>a.z?p.zy:p.xy;
 if(rBark>.5)return -rD*(1.-textureLod(uRel,u*1.15,rL).b);return -rD*(1.-textureLod(uRel,u*.34,rL).g);}
#endif
void trace(vec3 sun){
 pU=vUu;vec3 N=normalize(vWN),E=cameraPosition-vW;float dist=length(E);vec3 D=-E/dist;pN=N;
 vec3 px=dFdx(vW),py=dFdy(vW),r1=cross(py,N),r2=cross(N,px);float det=dot(px,r1);vec2 ux=dFdx(vUu),uy=dFdy(vUu);vec3 nx=dFdx(vWN),ny=dFdy(vWN);
 float c=-dot(D,N);pFade=uPom*(1.-smoothstep(uFar*.6,uFar,dist))*smoothstep(.06,.34,c);if(pFade<.01||c<.02||abs(det)<1e-12)return;
 jA=(r1*ux.x+r2*uy.x)/det;jB=(r1*ux.y+r2*uy.y)/det;float foot=max(length(px),length(py)); // size of this pixel on the surface, so fine relief is smoothed before it can flicker
 #ifdef GROUND
  if(N.y<.9)return;rPave=step(.52,textureLod(uPlan,(vUu-vec2(-15.3,9.75))/vec2(27.412,32.25),0.).r);rD=mix(.026,.034,rPave);
 #elif defined(GRAIN)
  pForm=.35;rD=.011;rL=log2(max(foot*max(length(jA),length(jB))*1024.,1.))+.5;
 #else
  pForm=.5;rBark=step(vColor.b*1.3,vColor.r)*step(vColor.g,.13)*step(.02,vColor.r);rD=mix(.014,.026,rBark);rL=log2(max(foot*mix(.34,1.15,rBark)*1024.,1.))+mix(.5,1.5,rBark);
 #endif
 rD*=pFade;vec3 T=D+N*c;float sn=length(T);T/=max(sn,1e-4);float slope=c/max(sn,1e-4);
 float bend=clamp(dot(nx*dot(r1,T)/det+ny*dot(r2,T)/det,T),0.,28.);if(bend<1.2)bend=0.;
 float S=min(rD/slope,.16);if(bend>0.)S=min(max(S,2.2*slope/bend),.22);
 float s0=0.,d0=0.,s=0.;bool hit=false;
 for(int i=1;i<=POM_STEPS;i++){s=S*float(i)/float(POM_STEPS);float h=-s*slope+.5*bend*s*s,d=h-pomH(T*s);
  if(d<=0.){float k=d0/max(d0-d,1e-6);s=mix(s0,s,k);hit=true;break;}
  if(bend>0.&&h>.0004){if(pFade>.4)discard;s=0.;break;}
  s0=s;d0=d;}
 if(!hit&&bend>0.)s=0.;
 pO=T*s;pU=vUu+vec2(dot(jA,pO),dot(jB,pO));float h0=pomH(pO);pDeep=-h0/max(rD,1e-5);
 vec3 a=normalize(abs(N.y)>.7?cross(N,vec3(0.,0.,1.)):cross(N,vec3(0.,1.,0.))),b=cross(N,a);float e=max(.004,foot);
 pN=normalize(N-a*(pomH(pO+a*e)-h0)/e*.8-b*(pomH(pO+b*e)-h0)/e*.8);
 #ifdef GROUND
 float ln=dot(sun,N);if(ln>.05){vec3 L=sun/ln;float m=0.;for(int i=1;i<=5;i++){float q=float(i)/5.;float y=h0+(-h0)*q;m=max(m,pomH(pO+(L-N)*(-h0)*q)-y);}pSun=1.-smoothstep(.003,.0045+foot*.5,m);}
 #endif
}
`;
