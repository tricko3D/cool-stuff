/** Smoothing over time. Every frame is drawn shifted by a different fraction of a pixel, then blended into the picture so far,
 *  which is first moved to where each surface is now. Thin lines and hard shadow edges get many samples per pixel and stop shimmering. */
import * as THREE from 'three'; import { FullScreenQuad } from 'three/addons/postprocessing/Pass.js';
const VERT = 'varying vec2 v;void main(){v=uv;gl_Position=vec4(position.xy,0.,1.);}';
const MIX = `varying vec2 v;uniform sampler2D c,h,d,t;uniform vec2 px,j;uniform mat4 R,Rh;uniform float fresh,busy;
vec3 yc(vec3 a){return vec3(dot(a,vec3(.25,.5,.25)),a.r-a.b,dot(a,vec3(-.5,1.,-.5)));}
vec3 rgb(vec3 y){float g=y.x+.5*y.z,s=y.x-.5*y.z;return vec3(s+.5*y.y,g,s-.5*y.y);}
// Sharp read of the earlier picture (Catmull-Rom in five reads), so it doesn't blur while it is carried along.
vec3 past(vec2 u){vec2 p=u/px,q=floor(p-.5)+.5,f=p-q,w0=f*(-.5+f*(1.-.5*f)),w1=1.+f*f*(-2.5+1.5*f),w2=f*(.5+f*(2.-1.5*f)),w3=f*f*(-.5+.5*f),w=w1+w2,a=(q-1.)*px,b=(q+2.)*px,m=(q+w2/w)*px;
 vec4 s=vec4(texture2D(h,vec2(m.x,a.y)).rgb,1.)*w.x*w0.y+vec4(texture2D(h,vec2(a.x,m.y)).rgb,1.)*w0.x*w.y+vec4(texture2D(h,m).rgb,1.)*w.x*w.y+vec4(texture2D(h,vec2(b.x,m.y)).rgb,1.)*w3.x*w.y+vec4(texture2D(h,vec2(m.x,b.y)).rgb,1.)*w.x*w3.y;return max(s.rgb/s.a,0.);}
void main(){vec3 sum=vec3(0.),m1=vec3(0.),m2=vec3(0.);float n=0.,near=2.;vec2 at=vec2(0.);
 for(int y=-1;y<=1;y++)for(int x=-1;x<=1;x++){vec2 o=vec2(x,y),e=o-j;vec3 s=yc(texture2D(c,v+o*px).rgb);float w=exp(-2.3*dot(e,e)),z=texture2D(d,v+o*px).r;sum+=s*w;n+=w;m1+=s;m2+=s*s;if(z<near){near=z;at=o;}}
 sum/=n;m1/=9.;vec3 sd=sqrt(max(m2/9.-m1*m1,0.));
 float her=step(4.5,texture2D(t,v+at*px).a);vec2 u0=v+at*px;vec4 p=(her>.5?Rh:R)*vec4(vec3(u0,near)*2.-1.,1.);vec2 move=p.xy/p.w*.5+.5-(u0-j*px),u=v+move;
 if(fresh>.5||p.w<=0.||u.x<0.||u.y<0.||u.x>1.||u.y>1.){gl_FragColor=vec4(rgb(sum),her);return;}
 float was=texture2D(h,u).a,same=1.-smoothstep(.2,.6,abs(was-her)),speed=length(move/px);
 vec3 o=yc(past(u)),box=sd*mix(.8,mix(2.6,1.3,smoothstep(.2,6.,speed)),same)*mix(1.,.6,her*busy)+.004,k=abs(o-m1)/box;o=m1+(o-m1)/max(1.,max(k.x,max(k.y,k.z)));
 gl_FragColor=vec4(rgb(mix(o,sum,mix(.75,mix(.07,.5,her*busy),same))),her);}`;
const SHOW = `varying vec2 v;uniform sampler2D h;uniform vec2 px;void main(){vec3 c=texture2D(h,v).rgb,a=texture2D(h,v+vec2(px.x,0.)).rgb,b=texture2D(h,v-vec2(px.x,0.)).rgb,e=texture2D(h,v+vec2(0.,px.y)).rgb,f=texture2D(h,v-vec2(0.,px.y)).rgb;
 gl_FragColor=vec4(clamp(c+(c*4.-a-b-e-f)*.10,min(c,min(min(a,b),min(e,f))),max(c,max(max(a,b),max(e,f)))),1.);}`;
const halton = (i, b) => { let f = 1, r = 0; while (i > 0) { f /= b; r += f * (i % b); i = Math.floor(i / b); } return r - .5; };
export class Steady {
  constructor(px) { const rt = () => new THREE.WebGLRenderTarget(4, 4, { type: THREE.HalfFloatType, depthBuffer: false }); this.a = rt(); this.b = rt(); this.n = 0; this.fresh = true; this.VP = new THREE.Matrix4(); this.root = new THREE.Matrix4(); this.keep = new THREE.Matrix4(); this.P = new THREE.Matrix4(); this.Pi = new THREE.Matrix4(); this.eye = new THREE.Vector3();
    this.u = { c: { value: null }, h: { value: null }, d: { value: null }, t: { value: null }, px, j: { value: new THREE.Vector2() }, R: { value: new THREE.Matrix4() }, Rh: { value: new THREE.Matrix4() }, fresh: { value: 1 }, busy: { value: 0 } }; // busy: how much her limbs move apart from her body, which the blend can't follow
    const q = (uniforms, fragmentShader) => new FullScreenQuad(new THREE.ShaderMaterial({ uniforms, depthTest: false, depthWrite: false, toneMapped: false, vertexShader: VERT, fragmentShader })); this.mix = q(this.u, MIX); this.show = q({ h: { value: null }, px }, SHOW); }
  size(w, h) { this.w = w; this.h = h; this.a.setSize(w, h); this.b.setSize(w, h); this.fresh = true; }
  /** Shift the camera by part of a pixel. Call end() once the scene is drawn. */
  begin(cam) { const i = this.n++ % 8 + 1, x = halton(i, 2), y = halton(i, 3); this.u.j.value.set(x, y); this.P.copy(cam.projectionMatrix); this.Pi.copy(cam.projectionMatrixInverse); const e = cam.projectionMatrix.elements; e[8] -= 2 * x / this.w; e[9] -= 2 * y / this.h; cam.projectionMatrixInverse.copy(cam.projectionMatrix).invert(); }
  end(cam, hero) { const inv = new THREE.Matrix4().multiplyMatrices(cam.matrixWorld, cam.projectionMatrixInverse); this.u.R.value.multiplyMatrices(this.VP, inv); this.u.Rh.value.copy(this.VP); if (hero) { this.keep.copy(hero.matrixWorld).invert(); this.u.Rh.value.multiply(this.root).multiply(this.keep); this.root.copy(hero.matrixWorld); } this.u.Rh.value.multiply(inv);
    cam.projectionMatrix.copy(this.P); cam.projectionMatrixInverse.copy(this.Pi); this.VP.multiplyMatrices(this.P, cam.matrixWorldInverse); const p = new THREE.Vector3().setFromMatrixPosition(cam.matrixWorld); if (p.distanceTo(this.eye) > 1.5) this.fresh = true; this.eye.copy(p); }
  /** @param busy 0 standing still, 1 in full motion */
  run(r, flat, depth, scene) { const u = this.u; u.c.value = flat; u.d.value = depth; u.t.value = scene; u.h.value = this.a.texture; u.fresh.value = +this.fresh; this.fresh = false; r.setRenderTarget(this.b); this.mix.render(r); this.show.material.uniforms.h.value = this.b.texture; r.setRenderTarget(null); this.show.render(r); [this.a, this.b] = [this.b, this.a]; }
}
