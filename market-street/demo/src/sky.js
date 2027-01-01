// A painted anime sky: deep blue fading to a pale horizon, with puffy clouds in three flat tones. Painted once at start, one picture per side of the sky box.
import * as THREE from 'three'; import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
export function paintSky(renderer, faces, sun, size) {
  const u = { D: { value: new THREE.Vector3() }, R: { value: new THREE.Vector3() }, U: { value: new THREE.Vector3() }, S: { value: sun } };
  const q = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: u, depthTest: false, depthWrite: false, toneMapped: false, vertexShader: 'varying vec2 v;void main(){v=uv*2.-1.;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: `varying vec2 v;uniform vec3 D,R,U,S;
float h1(float n){return fract(sin(n*127.1+3.7)*43758.5453);}
vec3 h3(vec3 p){p=vec3(dot(p,vec3(127.1,311.7,74.7)),dot(p,vec3(269.5,183.3,246.1)),dot(p,vec3(113.5,271.9,124.6)));return fract(sin(p)*43758.5453);}
float puff(vec3 p){vec3 i=floor(p),f=p-i;float m=1.;for(int x=-1;x<2;x++)for(int y=-1;y<2;y++)for(int z=-1;z<2;z++){vec3 g=vec3(x,y,z),q=g+h3(i+g)-f;m=min(m,dot(q,q));}return 1.-sqrt(m);}
float billow(vec3 d){return puff(d*9.)*.55+puff(d*20.+7.)*.30+puff(d*43.+3.)*.15;}
// Thickness of cloud in one direction. Each cloud is a dome on a flat base, broken up by puffs.
float cloud(vec3 d,float b){float az=atan(d.x,d.z),el=asin(clamp(d.y,-1.,1.)),m=-1.;
 for(int i=0;i<22;i++){float k=float(i),far=step(13.,k),a=(k+.7*h1(k))*(6.28318/mix(13.,9.,far))+far*.4,w=mix(.17+.20*h1(k+20.),.20+.16*h1(k+20.),far),t=mix(.10+.30*h1(k+40.)*h1(k+41.),.07+.06*h1(k+40.),far),e=mix(.03+.10*h1(k+60.),.48+.30*h1(k+60.),far);
  float x=abs(mod(az-a+3.14159,6.28318)-3.14159)/w*mix(1.,cos(el),far),y=(el-e)/t;y=y<0.?-y*5.:y;m=max(m,1.-x*x-y*y);}
 return m*.75+(b-.55)*1.5-.06;}
void main(){vec3 d=normalize(D+R*v.x+U*v.y);float el=asin(d.y);
 vec3 c=mix(vec3(.80,.90,.97),vec3(.42,.72,.95),smoothstep(-.02,.28,el));c=mix(c,vec3(.14,.42,.84),smoothstep(.20,.85,el));c=mix(c,vec3(.09,.31,.74),smoothstep(.8,1.5,el));
 c=mix(c,vec3(.97,.90,.93),smoothstep(.13,-.03,el)*.75); // blush at the horizon
 c=mix(c,vec3(.83,.88,.96),smoothstep(0.,-.12,el));
 // two soft brush strokes of high thin cloud
 float st=puff(vec3(d.x*3.+d.z*2.,d.y*16.,d.z*3.))*.6+puff(vec3(d.x*7.,d.y*34.,d.z*6.))*.4;c=mix(c,vec3(.90,.95,1.),smoothstep(.62,.67,st)*smoothstep(.5,.7,el)*.35);
 if(el>-.12){float a=cloud(d,billow(d));float aa=fwidth(a)*1.2+.004;
  vec3 l=normalize(S-d*dot(S,d)*.9);vec3 lit=normalize(d+(l*.5+vec3(0.,1.,0.))*.035),lit2=normalize(d+(l*.5+vec3(0.,1.,0.))*.085);
  float s1=a-cloud(lit,billow(lit)),s2=a-cloud(lit2,billow(lit2));
  vec3 k=vec3(.62,.72,.93);k=mix(k,vec3(.83,.88,.985),smoothstep(-.06,-.045,s2));k=mix(k,vec3(1.,.995,.985),smoothstep(.02,.035,s1+s2*.5+.05));
  k=mix(k,c,smoothstep(.10,-.02,el)*.55);c=mix(c,k,smoothstep(0.,aa,a)*smoothstep(-.02,.03,el));}
 gl_FragColor=vec4(c,1.);}` }));
  const out = faces.map(([d, r, up]) => { const t = new THREE.WebGLRenderTarget(size, size, { depthBuffer: false, generateMipmaps: false }); u.D.value.fromArray(d); u.R.value.fromArray(r); u.U.value.fromArray(up); renderer.setRenderTarget(t); q.render(renderer); return t.texture; });
  renderer.setRenderTarget(null); q.material.dispose(); return out;
}
