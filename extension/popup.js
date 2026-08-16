/* Fast Downloader Helper — scan current page for videos and download */
'use strict';

const I18N = {
  en: {
    lang: '中文',
    scanning: 'Scanning page…',
    none: 'No video found on this page.',
    noneSub: 'Try a page that plays video, then open this popup again.',
    rescan: '⟳ Rescan',
    download: 'Download',
    copy: 'Copy',
    desktop: 'Desktop',
    copied: 'Copied ✓',
    downloading: 'Download started',
    fail: 'Download failed',
    sentDesktop: 'Sent to desktop app ✓',
    needDesktop: 'Bridge not installed — run install_native_host.bat',
    copyId: 'Copy ID',
    idCopied: 'Extension ID copied ✓',
    tip: 'm3u8 streams: copy link → use the desktop downloader',
  },
  zh: {
    lang: 'English',
    scanning: '正在解析页面…',
    none: '🎬 未发现视频',
    noneSub: '打开一个播放视频的页面，再点本插件',
    rescan: '⟳ 重新解析',
    download: '下载',
    copy: '复制',
    desktop: '桌面版',
    copied: '已复制 ✓',
    downloading: '已开始下载',
    fail: '下载失败',
    sentDesktop: '已发送下载 ✓',
    needDesktop: '未装桥接 — 请先运行 install_native_host.bat',
    copyId: '复制 ID',
    idCopied: '扩展 ID 已复制 ✓',
    tip: 'm3u8 流媒体：复制链接 → 用桌面版下载器',
  },
};

let lang = 'zh';
function t(k) { return (I18N[lang] && I18N[lang][k]) || I18N.en[k] || k; }

let toastTimer = null;
function showToast(msg) {
  const el = document.getElementById('toast');
  el.textContent = msg;
  el.hidden = false;
  if (toastTimer) clearTimeout(toastTimer);
  toastTimer = setTimeout(() => { el.hidden = true; }, 1800);
}

function applyI18n() {
  document.getElementById('langBtn').textContent = t('lang');
  document.getElementById('btnRescan').textContent = t('rescan');
  document.getElementById('footTip').textContent = t('tip');
}

async function getActiveTab() {
  const tabs = await chrome.tabs.query({ active: true, currentWindow: true });
  return tabs[0];
}

/* 注入到页面执行的扫描函数：找出所有候选视频源 */
function scanPage() {
  const found = [];
  const seen = new Set();
  const add = (url, type, label) => {
    if (!url || typeof url !== 'string' || !url.trim()) return;
    if (url.startsWith('javascript:')) return;
    if (seen.has(url)) return;
    seen.add(url);
    found.push({ url, type, label: label || '' });
  };
  const clean = (u) => u.replace(/^["']|["']$/g, '');
  // <video> 标签
  document.querySelectorAll('video').forEach(v => {
    if (v.currentSrc) add(clean(v.currentSrc), 'video', (v.getAttribute('data-title') || v.title || '').trim());
    if (v.src && v.src.startsWith('http')) add(clean(v.src), 'video', '');
    if (v.poster) add(clean(v.poster), 'video', 'poster');
  });
  // <source> 标签
  document.querySelectorAll('video source, audio source').forEach(s => {
    if (s.src) add(clean(s.src), s.closest('audio') ? 'audio' : 'video', '');
  });
  // 页面中的媒体链接
  document.querySelectorAll('a[href]').forEach(a => {
    const href = a.href || '';
    const txt = (a.textContent || '').trim().slice(0, 60);
    if (/\.(mp4|webm|ogg|mov|m4v|mkv|flv|avi|3gp)(\?|#|$)/i.test(href)) add(href, 'video', txt);
    else if (/\.m3u8(\?|#|$)/i.test(href)) add(href, 'hls', txt);
    else if (/\.(mp3|m4a|wav|aac|flac)(\?|#|$)/i.test(href)) add(href, 'audio', txt);
  });
  // 页面上文本里的直链
  document.querySelectorAll('pre, code, textarea').forEach(el => {
    const m = (el.textContent || '').match(/https?:\/\/[^\s"'<>]+?\.(?:mp4|webm|m3u8|mkv|mov|ogg)(?:\?[^\s"'<>]*)?/gi);
    if (m) m.forEach(u => add(clean(u), /m3u8/i.test(u) ? 'hls' : 'video', ''));
  });
  return found;
}

async function scan(tab) {
  const status = document.getElementById('status');
  status.textContent = t('scanning');
  try {
    const results = await chrome.scripting.executeScript({
      target: { tabId: tab.id },
      func: scanPage,
    });
    const found = (results && results[0] && results[0].result) || [];
    render(found);
    status.textContent = found.length ? `${found.length} found` : '';
  } catch (e) {
    status.textContent = 'Error: ' + (e.message || e);
    render([]);
  }
}

function render(found) {
  const list = document.getElementById('list');
  const empty = document.getElementById('empty');
  list.innerHTML = '';
  empty.hidden = found.length > 0;
  for (const it of found) {
    const div = document.createElement('div');
    div.className = 'item';
    const isHls = it.type === 'hls';
    const isBlob = it.url.startsWith('blob:');
    const name = it.label || (() => {
      try { return decodeURIComponent(it.url.split('?')[0].split('/').pop() || 'video'); } catch (e) { return 'video'; }
    })();
    div.innerHTML = `
      <span class="badge ${isBlob ? 'blob' : isHls ? 'hls' : it.type}">${isBlob ? 'BLOB' : isHls ? 'HLS' : it.type.toUpperCase()}</span>
      <div class="info">
        <div class="name" title="${name}">${name}</div>
        <div class="meta">${it.url.slice(0, 80)}</div>
      </div>
      <button class="btn" data-act="desktop" title="Fast Downloader">💻</button>
      ${isHls
        ? `<button class="btn" data-act="copy">${t('copy')}</button>`
        : `<button class="btn primary" data-act="dl">${t('download')}</button>`}
    `;
    div.querySelector('[data-act="desktop"]').addEventListener('click', (e) => {
      e.stopPropagation();
      sendToDesktop(it.url);
    });
    const actBtn = div.querySelector('[data-act="copy"], [data-act="dl"]');
    actBtn.addEventListener('click', (e) => {
      e.stopPropagation();
      if (actBtn.dataset.act === 'copy') {
        navigator.clipboard.writeText(it.url).then(() => showToast(t('copied'))).catch(() => showToast(t('fail')));
      } else {
        download(it);
      }
    });
    list.appendChild(div);
  }
}

/* 发送到桌面版：通过原生桥接直接下载到 fast-downloader/downloads（无需打开桌面程序） */
function sendToDesktop(url) {
  try {
    chrome.runtime.sendNativeMessage('com.fast_downloader.helper', { url }, (resp) => {
      if (chrome.runtime.lastError || !resp) {
        showToast(t('needDesktop'));
        return;
      }
      if (resp.ok) showToast(t('sentDesktop'));
      else showToast(t('fail') + ': ' + (resp.error || '').slice(0, 80));
    });
  } catch (e) {
    showToast(t('needDesktop'));
  }
}

function download(it) {
  let filename = '';
  try {
    filename = decodeURIComponent(it.url.split('?')[0].split('/').pop() || '');
  } catch (e) {}
  if (!filename || !/\.[a-z0-9]{2,5}$/i.test(filename)) filename = 'video-' + Date.now() + '.mp4';
  filename = filename.replace(/[\\/:*?"<>|]/g, '_');
  // 下载到系统下载文件夹下的 FastDownloader 子目录，方便集中管理
  chrome.downloads.download(
    { url: it.url, filename: 'FastDownloader/' + filename, conflictAction: 'uniquify' },
    (id) => {
      if (chrome.runtime.lastError) showToast(t('fail') + ': ' + chrome.runtime.lastError.message);
      else showToast(t('downloading'));
    }
  );
}

document.getElementById('btnRescan').addEventListener('click', async () => {
  const tab = await getActiveTab();
  if (tab) scan(tab);
});

document.getElementById('btnCopyId').addEventListener('click', () => {
  navigator.clipboard.writeText(chrome.runtime.id)
    .then(() => showToast(t('idCopied')))
    .catch(() => showToast(t('fail')));
});

document.getElementById('langBtn').addEventListener('click', async () => {
  lang = lang === 'zh' ? 'en' : 'zh';
  applyI18n();
  await chrome.storage.local.set({ lang });
  const tab = await getActiveTab();
  if (tab) scan(tab);
});

(async function init() {
  const saved = await chrome.storage.local.get('lang');
  if (saved.lang) lang = saved.lang;
  applyI18n();
  const tab = await getActiveTab();
  if (!tab || !tab.id) {
    document.getElementById('status').textContent = 'No active tab';
    return;
  }
  scan(tab);
})();
