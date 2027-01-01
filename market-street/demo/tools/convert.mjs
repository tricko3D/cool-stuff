// Film street GLB -> light street for the browser. node convert.mjs out.bin [errorScale]
import fs from 'node:fs'; import {load,simplify} from './reduce.mjs'; import {MeshoptEncoder as E,MeshoptSimplifier as S} from 'meshoptimizer';
await E.ready; const out=process.argv[2], K=+(process.argv[3]||1);
const ERR={mineral:.011,painted:.007,metal:.007,wood:.008,leaf:.012,petal:.014,produce:.007,fabric:.008,far:1.6,cyan:.006,amber:.006,flame:.008,clear:.006,window:.01,screen:.01};
const TUFT=new Set([192,193,194,195,196,197,198,199]);
const ms=load('/tmp/street_draft.glb'); const groups=new Map(); const unique=[]; const tufts=[]; let collider=[];const all=[];
const xf=(M,p,o,n,w)=>{for(let i=0;i<p.length;i+=3){const x=p[i],y=p[i+1],z=p[i+2];let a=M[0]*x+M[4]*y+M[8]*z,b=M[1]*x+M[5]*y+M[9]*z,c=M[2]*x+M[6]*y+M[10]*z;if(w){a+=M[12];b+=M[13];c+=M[14]}else{const l=Math.hypot(a,b,c)||1;a/=l;b/=l;c/=l}o[i]=a;o[i+1]=b;o[i+2]=c}return o};
const det=M=>M[0]*(M[5]*M[10]-M[6]*M[9])-M[4]*(M[1]*M[10]-M[2]*M[9])+M[8]*(M[1]*M[6]-M[2]*M[5]);
function place(g,M){const o={pos:xf(M,g.pos,new Float32Array(g.pos.length),0,1),nor:xf(M,g.nor,new Float32Array(g.nor.length),0,0),uv:g.uv,col:g.col,idx:g.idx};if(det(M)<0){o.idx=g.idx.slice();for(let i=0;i<o.idx.length;i+=3){const t=o.idx[i];o.idx[i]=o.idx[i+1];o.idx[i+1]=t}}return o}
function split(g,size){const c=new Map();for(let i=0;i<g.idx.length;i+=3){const a=g.idx[i]*3;const k=Math.floor((g.pos[a]+6)/size)+','+Math.floor(g.pos[a+2]/size);let q=c.get(k);if(!q)c.set(k,q=[]);q.push(g.idx[i],g.idx[i+1],g.idx[i+2])}
 return[...c].map(([k,x])=>{const re=new Map(),keep=[];const idx=new Uint32Array(x.length);x.forEach((v,i)=>{let r=re.get(v);if(r===undefined){r=keep.length;re.set(v,r);keep.push(v)}idx[i]=r});const pk=(a,n)=>{const o=new Float32Array(keep.length*n);keep.forEach((s,i)=>{for(let q=0;q<n;q++)o[i*n+q]=a[s*n+q]});return o};return[k,{pos:pk(g.pos,3),nor:pk(g.nor,3),uv:pk(g.uv,2),col:pk(g.col,3),idx}]})}
const stat={};const SOLID=new Set(['mineral','painted','metal','wood','window','clear']);
for(const m of ms){if(!m.inst.length)continue;if(TUFT.has(m.id)){if(m.cls==='petal')tufts.push({id:m.id,inst:m.inst});continue}
 let g=m.get();if(!g.col)g.col=new Float32Array(g.pos.length).fill(1);
 const ground=m.id===0||m.id===6;const cls=ground?'ground':m.cls;
 if(ERR[m.cls]){const sc=Math.cbrt(Math.abs(det(m.inst[0])));const e=ERR[m.cls]*K/sc;
  g=ground?simplify({...g,col:null,nor:g.nor.map((v,i)=>i%3===1?1:0)},.001,.008*K,0,0):simplify(g,.002,e,.02,.004,m.cls==='leaf'||m.cls==='petal'||m.cls==='far'?['Prune']:[]);if(!g.col)g.col=new Float32Array(g.pos.length).fill(1)}
 const t=g.idx.length/3;const s=stat[cls]??=[0,0];s[0]+=t;s[1]+=t*m.inst.length;
 if(!g.idx.length)continue;
 if(K===1&&!/far|cloud|print|sign/.test(m.cls)){const C={cyan:[-.2,-1.55,-1.9],amber:[-2.1,-1.05,-.3],flame:[-5,-2.5,-.8],screen:[-.02,-.22,-.3],window:[.05,.07,.09]}[m.cls];const q=C?{...g,col:g.col.map((_,i)=>C[i%3])}:g;if(m.cls!=='clear')for(const M of m.inst)all.push(place(ground?{...q,col:g.col.map(()=>.42)}:q,M))}
 if(SOLID.has(m.cls))for(const M of m.inst)if(m.cls!=='far')collider.push(place(g,M));
 if(m.inst.length===1||t*m.inst.length<4000&&!cls.startsWith('cloud')){for(const M of m.inst)for(const[k,c]of split(place(g,M),cls==='far'?1e5:15)){const key=cls+'|'+k;if(!groups.has(key))groups.set(key,[]);groups.get(key).push(c)}}
 else unique.push({cls,g,inst:m.inst,id:m.id})}
function merge(l){let n=0,k=0;for(const g of l){n+=g.pos.length/3;k+=g.idx.length}const o={pos:new Float32Array(n*3),nor:new Float32Array(n*3),uv:new Float32Array(n*2),col:new Float32Array(n*3),idx:new Uint32Array(k)};let a=0,b=0;for(const g of l){o.pos.set(g.pos,a*3);o.nor.set(g.nor,a*3);o.uv.set(g.uv,a*2);o.col.set(g.col,a*3);for(let i=0;i<g.idx.length;i++)o.idx[b+i]=g.idx[i]+a;a+=g.pos.length/3;b+=g.idx.length}return o}
// Binary: u32 json length, json, blobs. Vertex = pos u16x3+pad, normal i8x4, colour u8x4 (square root), uv u16x2 -> 20 bytes.
const blobs=[];let at=0;const put=u=>{const o=at;blobs.push(u);at+=u.length;const pad=(4-at%4)%4;if(pad){blobs.push(new Uint8Array(pad));at+=pad}return[o,u.length]};
const head={meshes:[],tufts:[]};
const pack=(cls,g,inst,id)=>{let n=g.pos.length/3;const[re,uq]=E.reorderMesh(g.idx,true,true);const lo=[1e9,1e9,1e9],hi=[-1e9,-1e9,-1e9],ul=[1e9,1e9],uh=[-1e9,-1e9];for(let i=0;i<n;i++){for(let q=0;q<3;q++){lo[q]=Math.min(lo[q],g.pos[i*3+q]);hi[q]=Math.max(hi[q],g.pos[i*3+q])}for(let q=0;q<2;q++){ul[q]=Math.min(ul[q],g.uv[i*2+q]);uh[q]=Math.max(uh[q],g.uv[i*2+q])}}
 const size=Math.max(hi[0]-lo[0],hi[1]-lo[1],hi[2]-lo[2])||1;const us=Math.max(uh[0]-ul[0],uh[1]-ul[1])||1;const v=new DataView(new ArrayBuffer(uq*20));
 for(let i=0;i<n;i++){const r=re[i];if(r>=uq)continue;const o=r*20;for(let q=0;q<3;q++){v.setUint16(o+q*2,Math.round((g.pos[i*3+q]-lo[q])/size*65535),true);v.setInt8(o+8+q,Math.round(g.nor[i*3+q]*127));v.setUint8(o+12+q,Math.round(Math.sqrt(Math.min(1,Math.max(0,g.col[i*3+q])))*255))}for(let q=0;q<2;q++)v.setUint16(o+16+q*2,Math.round((g.uv[i*2+q]-ul[q])/us*65535),true)}
 const e={cls,id,n:uq,k:g.idx.length,lo,size,ul,us,v:put(E.encodeVertexBuffer(new Uint8Array(v.buffer),uq,20)),i:put(E.encodeIndexBuffer(new Uint8Array(g.idx.buffer,g.idx.byteOffset,g.idx.byteLength),g.idx.length,4))};
 if(inst){e.inst=inst.length;e.m=put(new Uint8Array(new Float32Array(inst.flat()).buffer))}head.meshes.push(e)};
for(const[k,l]of groups)pack(k.split('|')[0],merge(l));for(const u of unique)pack(u.cls,u.g,u.inst,u.id);
for(const t of tufts)head.tufts.push({id:t.id,inst:t.inst.length,m:put(new Uint8Array(new Float32Array(t.inst.flat()).buffer))});
const js=Buffer.from(JSON.stringify(head));const L=Buffer.alloc(4+js.length+(4-js.length%4)%4,32);L.writeUInt32LE(L.length-4,0);js.copy(L,4);fs.writeFileSync(out,Buffer.concat([L,...blobs]));
console.log(stat,'draws',head.meshes.length,'bytes',fs.statSync(out).size,'tris drawn',Object.values(stat).reduce((a,b)=>a+b[1],0));
if(K===1){for(const t of tufts){const q={pos:new Float32Array([-.12,0,-.12,.12,0,-.12,.12,0,.12,-.12,0,.12]),nor:new Float32Array([0,1,0,0,1,0,0,1,0,0,1,0]),uv:new Float32Array(8),col:new Float32Array([.8,.45,.55,.8,.45,.55,.8,.45,.55,.8,.45,.55]),idx:new Uint32Array([0,1,2,0,2,3])};for(const M of t.inst)all.push(place(q,M))}
 {const c=merge(all.map(c=>({...c,uv:new Float32Array(c.pos.length/3*2)})));const w=(f,a)=>fs.writeFileSync(f,Buffer.from(a.buffer));w('/tmp/all_pos.f32',c.pos);w('/tmp/all_idx.u32',c.idx);w('/tmp/all_col.f32',c.col);console.log('bake tris',c.idx.length/3)}
const c=merge(collider.map(c=>({...c,uv:new Float32Array(c.pos.length/3*2)})));fs.writeFileSync('/tmp/col_pos.f32',Buffer.from(c.pos.buffer));fs.writeFileSync('/tmp/col_idx.u32',Buffer.from(c.idx.buffer));console.log('collider tris',c.idx.length/3)}
