/* CoinginAI 晨報 Service Worker — HTML 網路優先(每天抓最新),其餘資源快取優先。 */
const CACHE = 'coinginai-v3';
const CORE = [
  './index.html', './archive.html', './about.html', './manifest.webmanifest',
  './icons/icon-192.png', './icons/icon-512.png', './icons/icon-maskable-512.png'
];

self.addEventListener('install', (e) => {
  e.waitUntil(
    caches.open(CACHE)
      .then((c) => Promise.all(CORE.map((u) => c.add(u).catch(() => {}))))
      .then(() => self.skipWaiting())
  );
});

self.addEventListener('activate', (e) => {
  e.waitUntil(
    caches.keys()
      .then((ks) => Promise.all(ks.filter((k) => k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

self.addEventListener('fetch', (e) => {
  const req = e.request;
  if (req.method !== 'GET') return;
  const isHTML = req.mode === 'navigate' || (req.headers.get('accept') || '').includes('text/html');

  if (isHTML) {
    // 網路優先:拿到最新晨報;離線時退回快取,再退回首頁
    e.respondWith(
      fetch(req).then((r) => {
        const cp = r.clone();
        caches.open(CACHE).then((c) => c.put(req, cp)).catch(() => {});
        return r;
      }).catch(() => caches.match(req).then((m) => m || caches.match('./index.html')))
    );
    return;
  }

  // 圖示 / 字型 / opencc / 資料:快取優先 + 背景更新
  e.respondWith(
    caches.match(req).then((m) => {
      const net = fetch(req).then((r) => {
        caches.open(CACHE).then((c) => c.put(req, r.clone())).catch(() => {});
        return r;
      }).catch(() => m);
      return m || net;
    })
  );
});
