// The styles go inside the page, so the loading card shows at once.
const inline={name:'inline-css',enforce:'post',generateBundle(o,b){for(const k in b)if(k.endsWith('.css')){const h=b['index.html'];h.source=h.source.replace(/<link rel="stylesheet"[^>]*>/,()=>`<style>${b[k].source}</style>`);delete b[k]}}};
export default {plugins:[inline,{name:'plain',transformIndexHtml:{order:'post',handler:h=>h.replace(/ crossorigin/g,'')}}],base:'./',build:{outDir:'dist',target:'es2022',chunkSizeWarningLimit:3000},server:{port:5180,host:'127.0.0.1'}}
