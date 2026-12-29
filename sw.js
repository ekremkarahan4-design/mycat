/* My Cat çevrimdışı desteği: oyun dosyaları önce ağdan, bağlantı yoksa kayıttan */
const C='mycat-1';
self.addEventListener('install',e=>{self.skipWaiting();e.waitUntil(caches.open(C).then(c=>Promise.all(['./','icon.png','manifest.json','https://cdnjs.cloudflare.com/ajax/libs/three.js/r128/three.min.js'].map(u=>c.add(u).catch(()=>{})))))});
self.addEventListener('activate',e=>e.waitUntil(caches.keys().then(k=>Promise.all(k.filter(n=>n!==C&&n.startsWith('mycat-')).map(n=>caches.delete(n)))).then(()=>self.clients.claim())));
self.addEventListener('fetch',e=>{const r=e.request;if(r.method!=='GET')return;const u=new URL(r.url),oz=u.origin===self.location.origin;
  if(oz&&u.searchParams.has('c'))return; /* sürüm denetimi her zaman ağdan */
  if(u.hostname==='cdnjs.cloudflare.com'){e.respondWith(caches.match(r).then(h=>h||fetch(r).then(y=>{if(y.ok||y.type==='opaque'){const k=y.clone();caches.open(C).then(c=>c.put(r,k))}return y})));return}
  if(!oz)return;const ad=r.mode==='navigate'?'./':u.pathname.split('/').pop()||'./';
  /* büyük karakter dosyası sürümlü: aynı sürüm kayıttaysa tekrar indirme */
  if(ad==='karakterler.js'){e.respondWith(caches.open(C).then(c=>c.match(r).then(h=>h||fetch(r).then(y=>{if(y.ok){const k=y.clone();c.keys().then(ks=>Promise.all(ks.filter(q=>q.url.includes('karakterler.js')).map(q=>c.delete(q)))).then(()=>c.put(r,k))}return y}).catch(()=>c.match(r,{ignoreSearch:true})))));return}
  e.respondWith(fetch(r).then(y=>{if(y.ok){const k=y.clone();caches.open(C).then(c=>c.put(ad,k))}return y}).catch(()=>caches.match(ad).then(h=>h||Response.error())))});
