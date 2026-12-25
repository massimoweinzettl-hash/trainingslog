/* Freunde-Version (eingefroren), erzeugt von app/freunde-build.py. */
/* Trainingslog – Service Worker: macht die App offline nutzbar.
   Antwortet aus dem Cache und holt im Hintergrund die neue Fassung. Anfragen mit dem Parameter „fresh“
   (Versionsprüfung der App) gehen direkt ans Netz. CACHE nur ändern, wenn sich FILES ändert – dann auch SWC/SWF in index.html anpassen (cacheHeal). */
const CACHE = "tlfreunde-v443";
const FILES = [
  "./",
  "./index.html",
  "./style.css",
  "./manifest.webmanifest",
  "./icon-192.png",
  "./icon-512.png",
  "./apple-touch-icon.png",
  "./inter.woff2",
  "./space-grotesk.woff2",
  "./zxing.min.js",
  "./bls.js",
  "./koerperkarte.png",
  "./koerperkarte-licht.jpg",
  "./maskottchen/quark-home.png",
  "./maskottchen/quark-train.png",
  "./maskottchen/quark-prog.png",
  "./maskottchen/quark-body.png",
  "./maskottchen/quark-plan.png",
  "./maskottchen/quark-nacht-home.png",
  "./maskottchen/quark-nacht-train.png",
  "./maskottchen/quark-nacht-prog.png",
  "./maskottchen/quark-nacht-body.png",
  "./maskottchen/quark-nacht-plan.png",
  "./maskottchen/quark-morgen-home.png",
  "./maskottchen/quark-morgen-train.png",
  "./maskottchen/quark-morgen-prog.png",
  "./maskottchen/quark-morgen-body.png",
  "./maskottchen/quark-morgen-plan.png",
  "./maskottchen/quark-mittag-home.png",
  "./maskottchen/quark-mittag-train.png",
  "./maskottchen/quark-mittag-prog.png",
  "./maskottchen/quark-mittag-body.png",
  "./maskottchen/quark-mittag-plan.png",
  "./maskottchen/quark-kaffee-home.png",
  "./maskottchen/quark-kaffee-train.png",
  "./maskottchen/quark-kaffee-prog.png",
  "./maskottchen/quark-kaffee-body.png",
  "./maskottchen/quark-kaffee-plan.png",
  "./vorrat/schrank.png",
  "./vorrat/quark.png",
  "./vorrat/flocken.png",
  "./vorrat/reis.png",
  "./vorrat/nudeln.png",
  "./vorrat/whey.png",
  "./vorrat/fischdose.png",
  "./vorrat/erdnuss.png",
  "./vorrat/oel.png",
  "./vorrat/obstkorb.png",
  "./vorrat/eier.png",
  "./vorrat/becher.png",
  "./vorrat/beeren.png",
  "./vorrat/karton.png",
  "./vorrat/kapseldose.png",
  "./vorrat/beutel.png",
  "./vorrat/tropfen.png",
  "./vorrat/schachtel.png",
  "./vorrat/riegelbox.png",
  "./vorrat/riegel.png",
  "./heute/erholung.png", "./heute/gewicht.png", "./heute/kalorien.png", "./heute/koffein.png", "./heute/schlaf.png", "./heute/schritte.png", "./heute/trinken-flasche.png"
];

self.addEventListener("install", (event) => {
  event.waitUntil(caches.open(CACHE).then((c) => c.addAll(FILES)).then(() => self.skipWaiting()));
});

/* Nur eigene alte Caches löschen (seit v350): Beta (/beta/, „tlbeta-…“) und Freunde-Version („tlfreunde-…“)
   liegen unter derselben Adresse und behalten so ihren Offline-Speicher. */
self.addEventListener("activate", (event) => {
  event.waitUntil(
    caches.keys()
      .then((keys) => Promise.all(keys.filter((k) => k.indexOf("tlfreunde-") === 0 && k !== CACHE).map((k) => caches.delete(k))))
      .then(() => self.clients.claim())
  );
});

/* Die App selbst (index.html) seit v84: zuerst aus dem Netz, damit Updates sofort ankommen. Antwortet das Netz nicht
   innerhalb von 2,5 s oder ist es weg, kommt die gespeicherte Fassung – offline bleibt alles nutzbar.
   Alles andere (Schriften, Icons, zxing): sofort aus dem Cache, im Hintergrund auffrischen.
   Ausgelagerter Code (CODE, seit der Neugestaltung: style.css, später JS-Module) wie die Seite: zuerst aus dem Netz, am
   HTTP-Cache vorbei („no-cache“ = beim Server nachfragen), damit Seite und Gestaltung nach einem Update nie auseinanderlaufen.
   index.html bindet sie mit ?v=<APP_VERSION> ein, sonst nähme der Browser die alte Fassung aus seinem Speicher. */
const CODE = ["/style.css"];
const isCode = (url) => CODE.some((p) => url.pathname.endsWith(p));
const isPage = (req, url) => req.mode === "navigate" || url.pathname.endsWith("/") || url.pathname.endsWith("/index.html");
self.addEventListener("fetch", (event) => {
  const req = event.request;
  const url = new URL(req.url);
  if (req.method !== "GET" || url.origin !== self.location.origin || url.searchParams.has("fresh")) return;
  event.respondWith((async () => {
    const cache = await caches.open(CACHE);
    const hit = await cache.match(req, { ignoreSearch: true });
    const code = isCode(url);
    const fresh = (code ? fetch(url.href, { cache: "no-cache" }) : fetch(req)).then((res) => {
      if (res.ok) cache.put(code ? url.origin + url.pathname : req, res.clone());   // Code ohne ?v=… ablegen: je Datei nur eine Fassung
      return res;
    });
    if (code || isPage(req, url)) {
      const timeout = new Promise((r) => setTimeout(() => r(null), 2500));
      const net = await Promise.race([fresh.catch(() => null), timeout]);
      if (net && net.ok) return net;
      if (hit) { event.waitUntil(fresh.catch(() => {})); return hit; }
      return fresh;
    }
    if (hit) { event.waitUntil(fresh.catch(() => {})); return hit; }
    return fresh;
  })());
});
