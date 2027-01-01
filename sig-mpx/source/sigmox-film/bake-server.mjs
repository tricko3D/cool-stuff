import { createServer } from "node:http";
import { readFile, writeFile } from "node:fs/promises";
import { dirname, extname, join, normalize } from "node:path";
import { fileURLToPath } from "node:url";

const ROOT = dirname(fileURLToPath(import.meta.url));
const PORT = 8141;
const TYPES = { ".html": "text/html", ".js": "text/javascript", ".json": "application/json", ".wasm": "application/wasm", ".wav": "audio/wav" };
const SOUNDTRACK = join(ROOT, "film/sigmox-raw.wav");

createServer(async (request, response) => {
  if (request.method === "PUT" && request.url === "/soundtrack" && request.headers.origin === `http://localhost:${PORT}`) {
    const chunks = [];
    for await (const chunk of request) chunks.push(chunk);
    await writeFile(SOUNDTRACK, Buffer.concat(chunks));
    response.writeHead(204).end();
    return;
  }
  const path = normalize(decodeURIComponent(new URL(request.url, "http://localhost").pathname));
  const file = join(ROOT, path === "/" ? "index.html" : path);
  try {
    const body = await readFile(file);
    response.writeHead(200, { "content-type": TYPES[extname(file)] ?? "application/octet-stream", "cache-control": "no-store" }).end(body);
  } catch {
    response.writeHead(404).end();
  }
}).listen(PORT, "127.0.0.1");
