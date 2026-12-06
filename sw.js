const CACHE = "qimo-20261206133750";
const SHELL = ["./", "./index.html", "./data/manifest.json", "./data/idx.json", "./manifest.webmanifest"];

self.addEventListener("install", (e)=>{
  e.waitUntil(caches.open(CACHE).then(c=>c.addAll(SHELL)).then(()=>self.skipWaiting()));
});
self.addEventListener("activate", (e)=>{
  e.waitUntil(caches.keys().then(ks=>Promise.all(
    ks.filter(k=>k!==CACHE).map(k=>caches.delete(k))
  )).then(()=>self.clients.claim()));
});
self.addEventListener("fetch", (e)=>{
  const req = e.request;
  if(req.method !== "GET" || new URL(req.url).origin !== location.origin) return;
  if(req.mode === "navigate"){
    e.respondWith(fetch(req).catch(()=> caches.match("./index.html")));
    return;
  }
  // 数据文件网络优先：改题后刷新即刻生效，离线时回落到缓存
  if(new URL(req.url).pathname.indexOf("/data/") > -1){
    e.respondWith(
      fetch(req).then(res=>{
        if(res.ok) caches.open(CACHE).then(c=>c.put(req, res.clone()));
        return res;
      }).catch(()=> caches.match(req))
    );
    return;
  }
  e.respondWith(
    caches.match(req).then(hit=>{
      const net = fetch(req).then(res=>{
        if(res.ok) caches.open(CACHE).then(c=>c.put(req, res.clone()));
        return res;
      }).catch(()=> hit);
      return hit || net;
    })
  );
});
