// Zero-dependency Node.js static server for macOS/Linux (or Windows with Node).
// Usage: node serve.mjs [port]   (serves ./dist and ./public on http://127.0.0.1:5180/)
import http from 'node:http';
import fs from 'node:fs';
import path from 'node:path';
import os from 'node:os';
import { fileURLToPath } from 'node:url';

const ROOT = path.dirname(fileURLToPath(import.meta.url));
const DIRS = [path.join(ROOT, 'dist'), path.join(ROOT, 'public')];
const PORT = +(process.argv[2] || 5180);
const MIME = {
  '.html': 'text/html; charset=utf-8', '.js': 'application/javascript; charset=utf-8',
  '.mjs': 'application/javascript; charset=utf-8', '.css': 'text/css; charset=utf-8',
  '.json': 'application/json; charset=utf-8', '.png': 'image/png', '.jpg': 'image/jpeg',
  '.jpeg': 'image/jpeg', '.webp': 'image/webp', '.svg': 'image/svg+xml', '.ico': 'image/x-icon',
  '.ogg': 'audio/ogg', '.mp3': 'audio/mpeg', '.wav': 'audio/wav', '.webm': 'video/webm',
  '.mp4': 'video/mp4', '.fnt': 'text/xml; charset=utf-8', '.xml': 'text/xml; charset=utf-8',
  '.wasm': 'application/wasm', '.moc3': 'application/octet-stream',
};

function resolveFile(url) {
  let rel;
  try { rel = decodeURIComponent((url || '/').split('?')[0]); } catch { return null; }
  if (rel === '/' || rel === '') rel = '/index.html';
  rel = rel.replace(/^\/+/, '');
  for (const base of DIRS) {
    const full = path.resolve(base, rel);
    if (!full.startsWith(base + path.sep) && full !== base) continue;
    try { if (fs.statSync(full).isFile()) return full; } catch {}
  }
  return null;
}

// The player's saves as a file, Documents/Rezelos/kayitlar.json (src/saves.js); what may reach it and how it is written: serve.ps1.
const DOCUMENTS = path.join(os.homedir(), 'Documents');
const SAVES = path.join(fs.existsSync(DOCUMENTS) ? DOCUMENTS : os.homedir(), 'Rezelos'), SAVE = path.join(SAVES, 'kayitlar.json');
const MAX_SAVE = 16 * 1024 * 1024, KEPT_DAYS = 14;

function store(content) {
  fs.mkdirSync(SAVES, { recursive: true });
  fs.writeFileSync(SAVE + '.tmp', content);
  if (fs.existsSync(SAVE)) {
    const day = t => { const d = new Date(t); return `${d.getFullYear()}-${String(d.getMonth() + 1).padStart(2, '0')}-${String(d.getDate()).padStart(2, '0')}`; };
    const last = day(fs.statSync(SAVE).mtimeMs), old = path.join(SAVES, 'yedek');
    if (last < day(Date.now())) {
      fs.mkdirSync(old, { recursive: true });
      fs.copyFileSync(SAVE, path.join(old, `kayitlar-${last}.json`));
      const kept = fs.readdirSync(old).filter(n => /^kayitlar-\d{4}-\d\d-\d\d\.json$/.test(n)).sort();
      for (const n of kept.slice(0, -KEPT_DAYS)) fs.rmSync(path.join(old, n));
    }
  }
  fs.renameSync(SAVE + '.tmp', SAVE);
}

function saves(req, res) {
  const { host, origin } = req.headers, end = (code, value) => {
    res.writeHead(code, { 'Content-Type': 'application/json; charset=utf-8', 'Cache-Control': 'no-cache', ...(value ? { 'X-Rezelos': '1' } : {}) });
    res.end(value ? JSON.stringify(value) : undefined);
  };
  const own = host === `127.0.0.1:${PORT}` || host === `localhost:${PORT}`;
  if (!own || !req.headers['x-rezelos'] || (origin && origin !== `http://${host}`)) return end(403);
  if (req.method === 'GET') {
    let data = null;
    try {                                  // a folder that cannot be written: the page keeps the saves to itself
      fs.mkdirSync(SAVES, { recursive: true });
      fs.writeFileSync(path.join(SAVES, '.deneme'), '1');
      fs.rmSync(path.join(SAVES, '.deneme'));
    } catch { return end(404); }
    try { data = JSON.parse(fs.readFileSync(SAVE, 'utf8')); } catch {}
    return end(200, { folder: SAVES, data });
  }
  if (req.method !== 'POST') return end(405);
  const parts = [];
  let size = 0;
  req.on('data', b => { size += b.length; if (size > MAX_SAVE) { end(413); req.destroy(); } else parts.push(b); });
  req.on('end', () => {
    const content = Buffer.concat(parts);
    try { if (JSON.parse(content).type !== 'rezelos-kayit') return end(400); } catch { return end(400); }
    try { store(content); end(200, { ok: true }); } catch { end(500); }
  });
}

http.createServer((req, res) => {
  if (req.url.split('?')[0] === '/kayit') return saves(req, res);
  if (req.method !== 'GET' && req.method !== 'HEAD') { res.writeHead(405); return res.end(); }
  const file = resolveFile(req.url);
  if (!file) { res.writeHead(404); return res.end(); }
  const size = fs.statSync(file).size;
  const type = MIME[path.extname(file).toLowerCase()] || 'application/octet-stream';
  const m = /bytes=(\d*)-(\d*)/.exec(req.headers.range || '');
  let start = 0, end = size - 1, code = 200;
  const headers = { 'Content-Type': type, 'Accept-Ranges': 'bytes', 'Cache-Control': 'no-cache' };
  if (m) {
    if (m[1]) { start = +m[1]; end = m[2] ? Math.min(+m[2], size - 1) : size - 1; }
    else if (m[2]) { start = Math.max(0, size - +m[2]); }
    if (start >= size || start > end) {
      res.writeHead(416, { 'Content-Range': `bytes */${size}` });
      return res.end();
    }
    code = 206;
    headers['Content-Range'] = `bytes ${start}-${end}/${size}`;
  }
  headers['Content-Length'] = size === 0 ? 0 : end - start + 1;
  res.writeHead(code, headers);
  if (req.method === 'HEAD' || headers['Content-Length'] === 0) return res.end();
  const s = fs.createReadStream(file, { start, end });
  res.on('close', () => s.destroy());
  s.pipe(res);
}).listen(PORT, '127.0.0.1', () => {
  console.log(`Re:Zero Lost in Memories running at http://127.0.0.1:${PORT}/`);
});
