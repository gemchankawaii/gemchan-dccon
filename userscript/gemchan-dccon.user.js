// ==UserScript==
// @name         Gem-chan DCCON Renderer (Mobile AIS + Gemini + AGY Web)
// @namespace    https://github.com/gemchankawaii/gemchan-dccon
// @version      1.0.0
// @description  Dynamically renders unlimited [[콘:이름]] tags as DCCON stickers in Google AI Studio, Gemini Web, and Antigravity Web without reinstalling when new icons are added.
// @author       gemchankawaii
// @match        https://aistudio.google.com/*
// @match        https://gemini.google.com/*
// @match        https://antigravity.google.com/*
// @updateURL    https://raw.githubusercontent.com/gemchankawaii/gemchan-dccon/main/userscript/gemchan-dccon.user.js
// @downloadURL  https://raw.githubusercontent.com/gemchankawaii/gemchan-dccon/main/userscript/gemchan-dccon.user.js
// @grant        GM_xmlhttpRequest
// @grant        GM_registerMenuCommand
// @connect      cdn.jsdelivr.net
// @connect      raw.githubusercontent.com
// @run-at       document-idle
// ==/UserScript==

(function () {
  'use strict';

  const MANIFEST_URLS = [
    'https://raw.githubusercontent.com/gemchankawaii/gemchan-dccon/main/manifest.json',
    'https://cdn.jsdelivr.net/gh/gemchankawaii/gemchan-dccon@main/manifest.json',
  ];
  const CACHE_KEY = 'gemchan_dccon_manifest_v1';
  const SIZE_KEY = 'gemchan_dccon_size_v1';
  const CACHE_TTL_MS = 10 * 60 * 1000; // 10 minutes

  const TAG_RE = /\[\[콘:([^\]]+)\]\]/g;
  const SKIP_TAGS = new Set(['SCRIPT', 'STYLE', 'TEXTAREA', 'INPUT', 'CODE', 'PRE', 'NOSCRIPT']);
  const SKIP_SELECTORS = [
    'ms-system-instructions',
    '.system-instructions',
    'ms-prompt-input-wrapper',
    '.prompt-input',
    '[data-testid*="system"]',
    '[role="textbox"]',
    '.monaco-editor',
    '.cm-editor',
  ].join(',');

  let iconMap = new Map();
  let cdnBase = 'https://cdn.jsdelivr.net/gh/gemchankawaii/gemchan-dccon@main/icons/';
  let rawBase = 'https://raw.githubusercontent.com/gemchankawaii/gemchan-dccon/main/icons/';
  let stickerSize = Number(localStorage.getItem(SIZE_KEY)) || 96;

  function applyManifest(manifest) {
    if (!manifest || !Array.isArray(manifest.icons)) return false;
    const next = new Map();
    const ver = encodeURIComponent(manifest.version || '1');
    cdnBase = manifest.cdnBase || cdnBase;
    rawBase = manifest.rawBase || rawBase;

    for (const item of manifest.icons) {
      if (!item || !item.name || !item.file) continue;
      const entry = {
        name: item.name,
        url: `${cdnBase}${item.file}?v=${ver}`,
        fallbackUrl: `${rawBase}${item.file}?v=${ver}`,
      };
      next.set(item.name.trim(), entry);
      if (Array.isArray(item.aliases)) {
        for (const alias of item.aliases) {
          if (alias && typeof alias === 'string') {
            next.set(alias.trim(), entry);
          }
        }
      }
    }
    iconMap = next;
    return true;
  }

  function fetchText(url) {
    return new Promise((resolve, reject) => {
      if (typeof GM_xmlhttpRequest === 'function') {
        GM_xmlhttpRequest({
          method: 'GET',
          url: `${url}${url.includes('?') ? '&' : '?'}t=${Date.now()}`,
          timeout: 12000,
          onload: (res) => {
            if (res.status >= 200 && res.status < 300) resolve(res.responseText);
            else reject(new Error(`HTTP ${res.status}`));
          },
          onerror: () => reject(new Error('Network error')),
          ontimeout: () => reject(new Error('Timeout')),
        });
      } else {
        fetch(`${url}?t=${Date.now()}`, { cache: 'no-store' })
          .then((r) => {
            if (!r.ok) throw new Error(`HTTP ${r.status}`);
            return r.text();
          })
          .then(resolve)
          .catch(reject);
      }
    });
  }

  async function refreshManifest(force = false) {
    if (!force) {
      try {
        const cachedRaw = localStorage.getItem(CACHE_KEY);
        if (cachedRaw) {
          const cached = JSON.parse(cachedRaw);
          if (cached?.data && applyManifest(cached.data)) {
            scan(document.body);
            if (Date.now() - (cached.ts || 0) < CACHE_TTL_MS) return;
          }
        }
      } catch (_) {}
    }

    for (const url of MANIFEST_URLS) {
      try {
        const txt = await fetchText(url);
        const data = JSON.parse(txt);
        if (applyManifest(data)) {
          try {
            localStorage.setItem(CACHE_KEY, JSON.stringify({ ts: Date.now(), data }));
          } catch (_) {}
          scan(document.body);
          return;
        }
      } catch (_) {
        // try next URL
      }
    }
  }

  function shouldSkip(node) {
    let el = node.parentElement;
    while (el) {
      if (SKIP_TAGS.has(el.tagName)) return true;
      if (el.isContentEditable) return true;
      if (el.matches && el.matches(SKIP_SELECTORS)) return true;
      el = el.parentElement;
    }
    return false;
  }

  function makeStickerElement(entry) {
    const img = document.createElement('img');
    img.className = 'gemchan-dccon-img';
    img.src = entry.url;
    img.alt = `[콘:${entry.name}]`;
    img.title = entry.name;
    img.loading = 'lazy';
    img.decoding = 'async';
    img.referrerPolicy = 'no-referrer';
    img.style.cssText = [
      'display:inline-block',
      `width:${stickerSize}px`,
      `height:${stickerSize}px`,
      'object-fit:contain',
      'vertical-align:middle',
      'margin:4px 4px',
      'border-radius:12px',
      'user-select:none',
    ].join(';');
    img.addEventListener(
      'error',
      () => {
        if (img.dataset.fallbackTried) return;
        img.dataset.fallbackTried = '1';
        img.src = entry.fallbackUrl;
      },
      { once: true }
    );
    return img;
  }

  function replaceTextNode(textNode) {
    if (iconMap.size === 0) return;
    const text = textNode.nodeValue;
    if (!text || !text.includes('[[콘:')) return;
    if (shouldSkip(textNode)) return;

    TAG_RE.lastIndex = 0;
    let match;
    let lastIdx = 0;
    const frag = document.createDocumentFragment();
    let changed = false;

    while ((match = TAG_RE.exec(text)) !== null) {
      const key = match[1].trim();
      const entry = iconMap.get(key);
      if (!entry) continue;

      if (match.index > lastIdx) {
        frag.appendChild(document.createTextNode(text.slice(lastIdx, match.index)));
      }
      frag.appendChild(makeStickerElement(entry));
      lastIdx = TAG_RE.lastIndex;
      changed = true;
    }

    if (!changed) return;
    if (lastIdx < text.length) {
      frag.appendChild(document.createTextNode(text.slice(lastIdx)));
    }
    textNode.parentNode?.replaceChild(frag, textNode);
  }

  function scan(root) {
    if (!root || iconMap.size === 0) return;
    const walker = document.createTreeWalker(root, NodeFilter.SHOW_TEXT);
    const targets = [];
    let node;
    while ((node = walker.nextNode())) {
      if (node.nodeValue && node.nodeValue.includes('[[콘:')) {
        targets.push(node);
      }
    }
    for (const t of targets) replaceTextNode(t);
  }

  let scheduled = false;
  function scheduleScan() {
    if (scheduled) return;
    scheduled = true;
    requestAnimationFrame(() => {
      scheduled = false;
      scan(document.body);
    });
  }

  // Tampermonkey menu commands for easy management on mobile/desktop
  if (typeof GM_registerMenuCommand === 'function') {
    GM_registerMenuCommand('🔄 디시콘 목록 새로고침 (manifest.json)', () => {
      refreshManifest(true).then(() => {
        alert(`젬쨩콘 새로고침 완료! (현재 ${iconMap.size}개 등록됨)`);
      });
    });
    GM_registerMenuCommand('📐 스티커 크기 변경 (80 / 96 / 120px)', () => {
      const sizes = [80, 96, 120];
      const next = sizes[(sizes.indexOf(stickerSize) + 1) % sizes.length];
      stickerSize = next;
      localStorage.setItem(SIZE_KEY, String(next));
      document.querySelectorAll('.gemchan-dccon-img').forEach((el) => {
        el.style.width = `${next}px`;
        el.style.height = `${next}px`;
      });
    });
  }

  const observer = new MutationObserver(scheduleScan);
  if (document.body) {
    observer.observe(document.body, { childList: true, subtree: true, characterData: true });
  }

  refreshManifest(false);
})();
