import { createServer } from 'node:http';
import { createReadStream, statSync } from 'node:fs';
import { resolve, sep } from 'node:path';

const root = resolve(process.env.ORBIT_SITE_DIR ?? 'dist');
const prefix = '/exhibit/orbit/';
const types = { '.html': 'text/html; charset=utf-8', '.js': 'text/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8', '.wasm': 'application/wasm', '.json': 'application/json' };

createServer((request, response) => {
  if (request.method !== 'GET') { response.writeHead(405).end(); return; }
  const pathname = new URL(request.url, 'http://localhost').pathname;
  if (pathname === '/healthz') { response.writeHead(200, { 'Content-Type': 'text/plain' }).end('ready'); return; }
  if (pathname === '/') { response.writeHead(302, { Location: prefix }).end(); return; }
  if (!pathname.startsWith(prefix)) { response.writeHead(404).end(); return; }
  let relative;
  try { relative = decodeURIComponent(pathname.slice(prefix.length)); } catch { response.writeHead(400).end(); return; }
  if (relative.split('/').some((part) => part === '..' || part === '.') || relative.includes('\\') || relative.includes('\0')) { response.writeHead(400).end(); return; }
  const path = resolve(root, relative || 'index.html');
  if (path !== root && !path.startsWith(root + sep)) { response.writeHead(400).end(); return; }
  try {
    const stat = statSync(path);
    if (!stat.isFile()) { response.writeHead(404).end(); return; }
    const extension = path.slice(path.lastIndexOf('.'));
    response.writeHead(200, { 'Content-Type': types[extension] ?? 'application/octet-stream', 'Content-Length': stat.size, 'Cache-Control': 'no-store' });
    createReadStream(path).pipe(response);
  } catch { response.writeHead(404).end(); }
}).listen(Number(process.env.PORT ?? 4173), '127.0.0.1');
