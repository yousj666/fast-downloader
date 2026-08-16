// Fast Downloader Helper — native messaging host
// 接收扩展发来的 {url}，调用 yt-dlp 直接下载到 fast-downloader/downloads，无需打开桌面程序
'use strict';
const { spawn } = require('child_process');
const fs = require('fs');
const path = require('path');

// 本文件位于 <fast-downloader>/extension/native_host.js
const BASE = path.join(__dirname, '..');
const YTDLP = path.join(BASE, 'tools', 'yt-dlp.exe');
const OUT_DIR = path.join(BASE, 'downloads');
const PROXY = 'socks5://127.0.0.1:10808';

function readMessage() {
  return new Promise((resolve, reject) => {
    let buf = Buffer.alloc(0);
    const onData = (chunk) => {
      buf = Buffer.concat([buf, chunk]);
      if (buf.length >= 4) {
        const len = buf.readUInt32LE(0);
        if (buf.length >= 4 + len) {
          process.stdin.off('data', onData);
          try { resolve(JSON.parse(buf.slice(4, 4 + len).toString('utf8'))); }
          catch (e) { reject(e); }
        }
      }
    };
    process.stdin.on('data', onData);
    process.stdin.on('error', reject);
    process.stdin.on('end', () => reject(new Error('stdin closed')));
  });
}

function sendMessage(obj) {
  const json = Buffer.from(JSON.stringify(obj), 'utf8');
  const header = Buffer.alloc(4);
  header.writeUInt32LE(json.length, 0);
  process.stdout.write(Buffer.concat([header, json]));
}

function download(url, proxy) {
  return new Promise((resolve) => {
    fs.mkdirSync(OUT_DIR, { recursive: true });
    const args = [
      '-f', 'bestvideo+bestaudio/best',
      '--merge-output-format', 'mp4',
      '--no-playlist',
      '--newline',
      '-o', path.join(OUT_DIR, '%(title).120B.%(ext)s'),
    ];
    if (proxy) args.push('--proxy', proxy);
    args.push(url);
    const child = spawn(YTDLP, args, { stdio: ['ignore', 'ignore', 'pipe'] });
    let err = '';
    child.stderr.on('data', (d) => { err += d.toString(); });
    child.on('close', (code) => resolve({ code, err: err.slice(-500) }));
    child.on('error', (e) => resolve({ code: -1, err: String(e.message || e) }));
  });
}

(async () => {
  try {
    const msg = await readMessage();
    const url = msg && msg.url;
    if (!url) { sendMessage({ ok: false, error: 'no url' }); process.exit(0); return; }
    if (!fs.existsSync(YTDLP)) {
      sendMessage({ ok: false, error: 'yt-dlp.exe not found: ' + YTDLP });
      process.exit(0); return;
    }
    // 先带代理试（国外站点），代理相关失败则直连重试
    let r = await download(url, PROXY);
    if (r.code !== 0 && /proxy|unable to connect|timeout/i.test(r.err)) {
      r = await download(url, null);
    }
    sendMessage({ ok: r.code === 0, error: r.code === 0 ? '' : r.err });
    process.exit(0);
  } catch (e) {
    sendMessage({ ok: false, error: String((e && e.message) || e) });
    process.exit(0);
  }
})();
