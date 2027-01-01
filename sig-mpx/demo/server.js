import { createReadStream } from "node:fs";
import { stat } from "node:fs/promises";
import { createServer } from "node:http";
import { extname, join, normalize, sep } from "node:path";
import { fileURLToPath } from "node:url";

const here = fileURLToPath(new URL(".", import.meta.url));
const port = Number(process.env.PORT ?? 8140);
const mounts = [
  ["/assets/", join(here, "..", "model") + sep],
  ["/three/", join(here, "node_modules", "three") + sep],
  ["/", here],
];
const types = {
  ".html": "text/html; charset=utf-8", ".js": "text/javascript", ".css": "text/css", ".json": "application/json",
  ".glb": "model/gltf-binary", ".ktx2": "image/ktx2", ".wasm": "application/wasm",
};

createServer(async (request, response) => {
  const path = decodeURIComponent(new URL(request.url, "http://localhost").pathname);
  const [prefix, folder] = mounts.find(([candidate]) => path.startsWith(candidate));
  const file = normalize(join(folder, path === "/" ? "index.html" : path.slice(prefix.length)));
  const details = file.startsWith(folder) ? await stat(file).catch(() => null) : null;
  if (!details?.isFile()) {
    response.writeHead(404).end();
    return;
  }
  response.writeHead(200, { "Content-Type": types[extname(file)] ?? "application/octet-stream", "Content-Length": details.size, "Cache-Control": "no-cache" });
  createReadStream(file).pipe(response);
}).listen(port, "127.0.0.1", () => console.log(`MPX demo: http://127.0.0.1:${port}/`));
