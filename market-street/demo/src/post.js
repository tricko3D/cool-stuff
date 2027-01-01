// Finish: glow, thin ink lines, film curve and a soft pastel grade.
import * as THREE from 'three'; import { toon } from './materials.js';
import { UnrealBloomPass } from 'three/addons/postprocessing/UnrealBloomPass.js';
import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
import { Steady } from './steady.js';
const VERT = 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}';
// 1/z is straight across any flat face, so only real edges and creases bend it. All reads land on whole pixels, which keeps the marks unbroken.
const EDGE = `varying vec2 v;uniform sampler2D t,d;uniform vec2 px,nf;uniform float tanv;
float q(vec2 o){return 1.-texture2D(d,v+o*px).r;}
// x: how far the surface folds outward here. y: the same for an inner corner, such as a box standing on the ground, only where both sides are flat, so the far side of an outline doesn't count.
vec2 fold(vec2 x,float m,float l,float r){float l2=q(-2.*x),r2=q(2.*x),c=2.*m-l2-r2,bent=max(abs(l2-2.*l+m),abs(r2-2.*r+m));return vec2(c,-c*(1.-smoothstep(.38,.6,bent/max(-c,1e-9))));}
// A step counts only where it is taller than the surface already runs away per pixel: bumps too low to see on distant ground get no ink.
float rise(float m,float l,float r){return 2.*m-l-r-2.*min(abs(m-l),abs(m-r));}
void main(){float m=q(vec2(0.));gl_FragColor=vec4(0.);if(m<1e-6)return;float id=texture2D(t,v).a,z=nf.x*nf.y/(nf.x+m*(nf.y-nf.x)),hero=step(4.5,id),thin=1.-step(.55,id),far=step(90.,z);
 float l=q(vec2(-1,0)),r=q(vec2(1,0)),a=q(vec2(0,1)),b=q(vec2(0,-1)),e=max(rise(m,l,r),rise(m,a,b))/m;
 vec2 X=fold(vec2(1,0),m,l,r),Y=fold(vec2(0,1),m,b,a);float c=max(max(X.x,Y.x),max(X.y,Y.y))/m/(4.*px.y*tanv); // creases are read a little wider, so a rounded corner still gives one whole line

 float edge=smoothstep(.0022,.0045,e),crease=smoothstep(.42,.66,c)*step(.85,id)*smoothstep(18.,7.,z)*.8;
 edge=mix(edge,smoothstep(.06,.14,e)*.75,thin)*mix(1.,.55,smoothstep(18.,80.,z));
 edge=mix(edge,smoothstep(.03,.06,e)*smoothstep(2200.,300.,z),far);gl_FragColor=vec4(edge,hero,far,crease*(1.-far));}`;
export class Finish {
  constructor(renderer, low) { this.r = renderer; this.low = low; this.rt = new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, samples: low ? 2 : 4 }); this.rt.depthTexture = new THREE.DepthTexture(4, 4, THREE.UnsignedIntType); this.bloom = new UnrealBloomPass(new THREE.Vector2(4, 4), .22, .5, 1.7);
    this.u = { t: { value: this.rt.texture }, d: { value: this.rt.depthTexture }, px: { value: new THREE.Vector2() }, nf: { value: new THREE.Vector2(.08, 3000) }, ex: { value: .8 }, hurt: { value: 0 }, eve: { value: 0 }, ink: { value: .5 }, toon, tanv: { value: .5 }, mk: { value: null }, lw: { value: new THREE.Vector3(.5, 1, 1) } };
    // Step 1 of the ink: mark the pixels on the near side of every edge. Step 2, in the finish, turns those marks into one smooth stroke of even width. Step 3 (steady.js) blends frames, which smooths the last stair steps and stops the shimmer.
    this.marks = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false }); this.flat = new THREE.WebGLRenderTarget(4, 4, { depthBuffer: false }); this.u.mk.value = this.marks.texture;
    this.edge = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: this.u, depthTest: false, depthWrite: false, toneMapped: false, vertexShader: VERT, fragmentShader: EDGE }));
    this.steady = new Steady(this.u.px);
    this.q = new FullScreenQuad(new THREE.ShaderMaterial({ uniforms: this.u, depthTest: false, depthWrite: false, toneMapped: false, vertexShader: 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}', fragmentShader: `varying vec2 v;uniform sampler2D t,d,mk;uniform vec2 px,nf;uniform vec3 lw;uniform float eve,ex,hurt,ink,toon,tanv;
float z(vec2 o){float k=texture2D(d,v+o*px).r;return nf.x*nf.y/(nf.y-k*(nf.y-nf.x));}
vec3 aces(vec3 c){c=mat3(.59719,.076,.0284,.35458,.90834,.13383,.04823,.01566,.83777)*c/.6;vec3 a=c*(c+.0245786)-.000090537,b=c*(.983729*c+.4329510)+.238081;return clamp(mat3(1.60475,-.10208,-.00327,-.53108,1.10813,-.07276,-.07367,-.00605,1.07602)*(a/b),0.,1.);}
void main(){vec3 c=texture2D(t,v).rgb;float m=z(vec2(0.));float l=z(vec2(-1,0)),r=z(vec2(1,0)),a=z(vec2(0,1)),b=z(vec2(0,-1));float e=max(max(l+r-2.*m,a+b-2.*m),0.);float k=smoothstep(.035,.11,e/m)*smoothstep(26.,6.,m)*ink;
if(toon>.5){vec3 q=vec3(0.),H=vec3(0.);vec2 G=vec2(0.);float n=0.,E=0.,T=0.,D=0.;for(int y=-3;y<=3;y++)for(int x=-3;x<=3;x++){vec2 o=vec2(x,y);float w=exp(-dot(o,o)*lw.x);vec4 s=texture2D(mk,v+o*px);float f=s.a*w,t=max(s.r,s.a)*w;q+=vec3(f,t*s.g,t*s.b);E+=s.r*w;T+=t;D+=max(s.r,s.a);G+=f*o;H+=f*vec3(o.x*o.x-lw.y,o.y*o.y-lw.y,o.x*o.y);n+=w;}
 // Outer edges are marked one pixel wide and only need softening (E). The smoothed marks of a crease are wider and form a ridge. Slope over curvature, across it, is the distance to its crest: every line gets the same width, however wide its marks were.
 float hero=q.y/max(T,1e-4),far=q.z/max(T,1e-4),g2=2.*lw.x,dl=.5*(H.x-H.y),rt=sqrt(dl*dl+H.z*H.z),ev=.5*(H.x+H.y)-rt;vec2 ax=abs(dl)+abs(H.z)<1e-7?vec2(1.,0.):dl>0.?vec2(H.z,-dl-rt):vec2(dl-rt,H.z);ax/=max(length(ax),1e-7);
 float away=abs(dot(G,ax))/max(-ev*g2,1e-6),crest=smoothstep(.10,.26,-ev*g2/max(q.x,1e-5))*(1.-smoothstep(.85,1.25,length(G)*sqrt(g2)/max(q.x,1e-5)));
 // Where distant lines crowd together, as in a railing far away, they ease off instead of clogging.
 k=max(smoothstep(.34,.9,E/sqrt(n)),(1.-smoothstep(lw.z-.7,lw.z+.7,away))*crest*smoothstep(.07,.17,q.x/n))*mix(.90,.97,hero)*mix(1.,.7,far)*(1.-.75*(1.-hero)*smoothstep(.24,.42,D/49.)*smoothstep(4.,9.,m));vec3 b=min(c,vec3(1.));
 c=mix(c,mix(b*vec3(.13,.06,.11)+vec3(.006,.001,.005),b*.04+vec3(.050,.006,.018),hero)*(1.-far)+far*c*vec3(.34,.40,.62),k);}
else c=mix(c,c*vec3(.18,.10,.16),k);
c*=mix(vec3(1.),vec3(1.12,.70,.60),eve);c=aces(c*ex);c=mix(vec3(dot(c,vec3(.2126,.7152,.0722))),c,1.14+.10*toon);c=c*(1.-.02)+vec3(.016,.010,.020);vec2 q=v-.5;c*=1.-.34*dot(q,q);c=mix(c,vec3(1.,.36,.56),hurt*smoothstep(.12,.62,dot(q,q)*1.6));c=clamp(c,0.,1.);gl_FragColor=vec4(mix(c*12.92,1.055*pow(c,vec3(1./2.4))-.055,step(.0031308,c)),1.);}` })); }
  size(w, h, d = 1) { this.rt.setSize(w, h); this.marks.setSize(w, h); this.flat.setSize(w, h); this.steady.size(w, h);
    const r = Math.min(1.7, Math.max(1.5, d * .68)), a = 1 / (2 * r * r); let n = 0, m = 0; for (let x = -3; x <= 3; x++) { const w = Math.exp(-x * x * a); n += w; m += w * x * x; } this.u.lw.value.set(a, m / n, Math.max(1.35, d * .84)); // z: half the stroke width in pixels, so a crease is about 1.2 screen points wide on every device
    this.bloom.setSize(w / 2, h / 2); this.u.px.value.set(1 / w, 1 / h); }
  render(scene, cam, dt) { const r = this.r; this.u.nf.value.set(cam.near, cam.far); this.u.tanv.value = Math.tan(cam.fov * Math.PI / 360); const live = !!toon.value, S = this.steady; if (live) S.begin(cam); r.setRenderTarget(this.rt); r.clear(); r.render(scene, cam); if (live) S.end(cam, this.hero); else S.fresh = true; this.tris = r.info.render.triangles; this.calls = r.info.render.calls; this.bloom.render(r, null, this.rt, dt, false); if (toon.value) { r.setRenderTarget(this.marks); this.edge.render(r); r.setRenderTarget(this.flat); this.q.render(r); S.run(r, this.flat.texture, this.rt.depthTexture, this.rt.texture); } else { r.setRenderTarget(null); this.q.render(r); } }
}
