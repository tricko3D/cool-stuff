// Compress the browser version: drop redundant keys, WebP textures, meshopt buffers. game_pack.mjs <in.glb> <out.glb>
import { NodeIO } from '@gltf-transform/core'; import { ALL_EXTENSIONS } from '@gltf-transform/extensions';
import { resample, textureCompress, meshopt, dedup, prune } from '@gltf-transform/functions'; import { MeshoptEncoder, MeshoptDecoder } from 'meshoptimizer'; import sharp from 'sharp';
await MeshoptEncoder.ready; await MeshoptDecoder.ready
const io = new NodeIO().registerExtensions(ALL_EXTENSIONS).registerDependencies({ 'meshopt.encoder': MeshoptEncoder, 'meshopt.decoder': MeshoptDecoder })
const d = await io.read(process.argv[2])
await d.transform(resample({ tolerance: 1e-4 }), dedup(), textureCompress({ encoder: sharp, targetFormat: 'webp', quality: 88 }), prune({ keepLeaves: true, keepAttributes: true }), meshopt({ encoder: MeshoptEncoder, level: 'medium', quantizePosition: 16, quantizeTexcoord: 14 }))
await io.write(process.argv[3], d)
