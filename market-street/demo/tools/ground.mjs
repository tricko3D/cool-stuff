// Paints the fine paving into a colour map (sRGB) and a slope map.
import fs from 'node:fs';import sharp from 'sharp';import {load} from './reduce.mjs';
const X0=-15.3,Z0=9.75,ST=.022,W=1246,H=1467;const col=new Float32Array(W*H*3),hg=new Float32Array(W*H),on=new Uint8Array(W*H);
for(const m of load('/tmp/ground.glb').filter(m=>m.cls==='mineral')){const g=m.get();for(let i=0;i<g.uv.length/2;i++){const x=Math.round((g.uv[i*2]-X0)/ST),y=Math.round((g.uv[i*2+1]-Z0)/(32.25/Math.floor(32.25/ST)));if(x<0||y<0||x>=W||y>=H)continue;const k=y*W+x;on[k]=1;hg[k]=g.pos[i*3+1];for(let q=0;q<3;q++)col[k*3+q]=g.col[i*3+q]}}
console.log('filled',on.reduce((a,b)=>a+b)/W/H);
const srgb=v=>255*(v<=.0031308?12.92*v:1.055*Math.min(1,v)**(1/2.4)-.055);const c=Buffer.alloc(W*H*3),n=Buffer.alloc(W*H*3);
for(let y=0;y<H;y++)for(let x=0;x<W;x++){const k=y*W+x;const h=(a,b)=>hg[Math.min(H-1,Math.max(0,b))*W+Math.min(W-1,Math.max(0,a))];let dx=(h(x+1,y)-h(x-1,y))/(2*ST),dy=(h(x,y+1)-h(x,y-1))/(2*ST);const l=Math.hypot(dx,dy,1);n[k*3]=127.5-127.5*dx/l;n[k*3+1]=127.5-127.5*dy/l;n[k*3+2]=127.5+127.5/l;for(let q=0;q<3;q++)c[k*3+q]=srgb(col[k*3+q])}
const R={raw:{width:W,height:H,channels:3}};await sharp(c,R).resize(2048,2048,{fit:'fill',kernel:'lanczos3'}).webp({quality:88}).toFile('public/ground.webp');await sharp(n,R).resize(2048,2048,{fit:'fill'}).webp({quality:90}).toFile('public/ground_n.webp');
console.log(W*ST,32.25);
