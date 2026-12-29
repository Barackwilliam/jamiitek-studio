/* Designs and photos kept on the person's own device (DEC-042), in the browser's IndexedDB, not on the server.
   window.StudioStore: designs (save, open, list, delete), photos (save, list) and a backup file to move them to another
   phone or computer. Everything here stays in this browser until the person backs it up or clears the browser. */
(function () {
  "use strict";
  var DB = "jamiitek-studio", VERSION = 1, dbp = null;

  function open() {
    if (dbp) return dbp;
    dbp = new Promise(function (resolve, reject) {
      if (!window.indexedDB) { reject(new Error("no-indexeddb")); return; }
      var req = indexedDB.open(DB, VERSION);
      req.onupgradeneeded = function () {
        var db = req.result;
        if (!db.objectStoreNames.contains("designs")) db.createObjectStore("designs", { keyPath: "id" }).createIndex("updatedAt", "updatedAt");
        if (!db.objectStoreNames.contains("photos")) db.createObjectStore("photos", { keyPath: "id" }).createIndex("projectId", "projectId");
      };
      req.onsuccess = function () { resolve(req.result); };
      req.onerror = function () { reject(req.error || new Error("indexeddb")); };
      req.onblocked = function () { reject(new Error("indexeddb-blocked")); };
    });
    dbp.catch(function () { dbp = null; });
    return dbp;
  }
  function run(store, mode, work) {
    return open().then(function (db) {
      return new Promise(function (resolve, reject) {
        var tx = db.transaction(store, mode), os = tx.objectStore(store), out;
        var req = work(os);
        if (req) req.onsuccess = function () { out = req.result; };
        tx.oncomplete = function () { resolve(out); };
        tx.onerror = tx.onabort = function () { reject(tx.error || new Error("indexeddb")); };
      });
    });
  }
  function all(store) { return run(store, "readonly", function (os) { return os.getAll(); }).then(function (x) { return x || []; }); }
  function uid(prefix) {
    var r = (window.crypto && crypto.getRandomValues) ? Array.prototype.map.call(crypto.getRandomValues(new Uint8Array(8)), function (b) {
      return ("0" + b.toString(16)).slice(-2); }).join("") : String(Math.random()).slice(2);
    return prefix + Date.now().toString(36) + r;
  }
  // Ask the browser not to clear this data when the phone runs low on space (it may still say no).
  function persist() {
    try { if (navigator.storage && navigator.storage.persist) return navigator.storage.persist(); } catch (e) { /* not offered */ }
    return Promise.resolve(false);
  }

  var Store = {
    available: function () { return open().then(function () { return true; }, function () { return false; }); },
    uid: uid,
    persist: persist,
    saveDesign: function (rec) {
      rec.id = rec.id || uid("d");
      rec.updatedAt = Date.now();
      rec.createdAt = rec.createdAt || rec.updatedAt;
      return run("designs", "readwrite", function (os) { return os.put(rec); }).then(function () { persist(); return rec; });
    },
    getDesign: function (id) { return run("designs", "readonly", function (os) { return os.get(String(id)); }); },
    deleteDesign: function (id) { return run("designs", "readwrite", function (os) { return os.delete(String(id)); }); },
    listDesigns: function () {
      return all("designs").then(function (list) { return list.sort(function (a, b) { return (b.updatedAt || 0) - (a.updatedAt || 0); }); });
    },
    savePhoto: function (rec) {
      rec.id = rec.id || uid("p");
      rec.createdAt = rec.createdAt || Date.now();
      return run("photos", "readwrite", function (os) { return os.put(rec); }).then(function () { persist(); return rec; });
    },
    listPhotos: function (projectId) {
      return all("photos").then(function (list) {
        return list.filter(function (p) { return String(p.projectId) === String(projectId); })
          .sort(function (a, b) { return (b.createdAt || 0) - (a.createdAt || 0); });
      });
    },
    // One file with every design and photo, to keep or to open on another device.
    backup: function () {
      return Promise.all([all("designs"), all("photos")]).then(function (r) {
        return new Blob([JSON.stringify({ app: "jamiitek-studio", kind: "backup", version: 1, exportedAt: new Date().toISOString(),
          designs: r[0], photos: r[1] })], { type: "application/json" });
      });
    },
    // Read a backup file; a design already here is kept if it is newer than the one in the file.
    restore: function (file) {
      return new Promise(function (resolve, reject) {
        var fr = new FileReader();
        fr.onerror = function () { reject(new Error("read")); };
        fr.onload = function () {
          var data;
          try { data = JSON.parse(fr.result); } catch (e) { reject(new Error("not-a-backup")); return; }
          if (!data || data.app !== "jamiitek-studio" || data.kind !== "backup" || !Array.isArray(data.designs)) { reject(new Error("not-a-backup")); return; }
          var designs = data.designs.filter(function (d) { return d && typeof d.id === "string" && d.design; });
          var photos = (data.photos || []).filter(function (p) { return p && typeof p.id === "string" && /^data:image\//.test(p.url || ""); });
          all("designs").then(function (have) {
            var newer = {};
            have.forEach(function (d) { newer[d.id] = d.updatedAt || 0; });
            var put = designs.filter(function (d) { return !(d.id in newer) || (d.updatedAt || 0) > newer[d.id]; });
            return run("designs", "readwrite", function (os) { put.forEach(function (d) { os.put(d); }); return null; })
              .then(function () { return run("photos", "readwrite", function (os) { photos.forEach(function (p) { os.put(p); }); return null; }); })
              .then(function () { persist(); resolve({ designs: put.length, photos: photos.length }); });
          }).catch(reject);
        };
        fr.readAsText(file);
      });
    }
  };
  window.StudioStore = Store;
})();
