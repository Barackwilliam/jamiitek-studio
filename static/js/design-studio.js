/* Poster design studio (DEC-035). Everything is edited in the browser with Fabric.js, so each change
   shows at once. The server only stores the design (canvas JSON) and the finished picture. */
(function () {
  "use strict";

  var root = document.getElementById("ds");
  var dataEl = document.getElementById("ds-data");
  if (!root || !dataEl) return;
  var fabric = window.fabric;
  var D = JSON.parse(dataEl.textContent);
  var $ = function (id) { return document.getElementById(id); };
  var t = function (key) { return root.getAttribute("data-" + key) || ""; };

  var EXTRA = ["name", "dsRole", "selectable", "evented", "lockMovementX", "lockMovementY", "lockScalingX",
    "lockScalingY", "lockRotation", "hasControls", "dsLocked", "dsUpper", "dsQr"];
  var KIND = D.kind || "poster";
  var FONTS = [
    ["Sora", 800, "ds-f-sora", "Sora"], ["Inter", 600, "ds-f-inter", "Inter"],
    ["Poppins", 800, "ds-f-poppins", "Poppins"], ["Montserrat", 800, "ds-f-montserrat", "Montserrat"],
    ["Playfair Display", 900, "ds-f-playfair", "Playfair Display"], ["Bebas Neue", 400, "ds-f-bebas", "BEBAS NEUE"],
    ["Pacifico", 400, "ds-f-pacifico", "Pacifico"], ["Oswald", 700, "ds-f-oswald", "Oswald"],
    ["Great Vibes", 400, "ds-f-vibes", "Great Vibes"], ["Cormorant Garamond", 600, "ds-f-cormorant", "Cormorant"]
  ];
  var WEIGHTS = { "Sora": [700, 800], "Inter": [400, 600], "Poppins": [400, 700, 800], "Montserrat": [500, 800],
    "Playfair Display": [700, 900], "Bebas Neue": [400], "Pacifico": [400], "Oswald": [500, 700],
    "Great Vibes": [400], "Cormorant Garamond": [600] };
  var INK = "#0b1730", MUTED = "#5a667e", PAPER = "#f6f8fc", GOLD = "#f5a623", WHITE = "#ffffff";

  // ------------------------------------------------------------------ colour helpers
  function rgb(hex) {
    hex = (hex || "").replace("#", "");
    if (hex.length !== 6) return [27, 76, 140];
    return [0, 2, 4].map(function (i) { return parseInt(hex.substr(i, 2), 16); });
  }
  function hex(c) { return "#" + c.map(function (v) { return ("0" + Math.round(v).toString(16)).slice(-2); }).join(""); }
  function mix(a, b, k) { var x = rgb(a), y = rgb(b); return hex(x.map(function (v, i) { return v + (y[i] - v) * k; })); }
  function lum(h) {
    return rgb(h).map(function (c) { c /= 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); })
      .reduce(function (s, c, i) { return s + c * [0.2126, 0.7152, 0.0722][i]; }, 0);
  }
  function deep(h) { var c = h; for (var i = 0; i < 12 && lum(c) >= 0.045; i++) c = mix(c, "#060c1c", 0.22); return c; }
  function toHex(value) {
    if (typeof value !== "string") return "#000000";
    if (/^#[0-9a-f]{6}$/i.test(value)) return value.toLowerCase();
    var m = value.match(/rgba?\((\d+),\s*(\d+),\s*(\d+)/);
    return m ? hex([+m[1], +m[2], +m[3]]) : "#000000";
  }
  var BRAND = /^#[0-9a-f]{6}$/i.test(D.brand || "") ? D.brand.toLowerCase() : "#1b4c8c";
  var DEEP = deep(BRAND);

  function initials(name) {
    var s = (name || "").split(/\s+/).filter(function (w) { return w && /[\w]/.test(w[0]); }).map(function (w) { return w[0]; });
    return (s.slice(0, 2).join("") || "JT").toUpperCase();
  }

  // ------------------------------------------------------------------ canvas and zoom
  var size = D.sizes[D.format] || [1080, 1080];
  var W = size[0], H = size[1], zoom = 1;
  var canvas, history = [], future = [], busy = false, dirty = false, posterId = D.posterId;
  // Designs and uploaded photos are kept on this device when the browser allows it (DEC-042).
  var STORE = window.StudioStore, onDevice = false, localId = null, localCreated = null;
  // A visitor without an account (DEC-047): their design is kept on this device only, and guest-gate.js asks them
  // to create an account after a few changes or when they save or download.
  var GUEST = !!D.guest, claimed = false;
  function emit(name, detail) { root.dispatchEvent(new CustomEvent(name, { detail: detail || {} })); }
  function gate(reason) { emit("ds:gate", { reason: reason }); }
  var keepSoon = (function () {
    var timer;
    return function () {
      clearTimeout(timer);
      timer = setTimeout(function () { if (onDevice) saveOnDevice().then(function () { markDirty(false); }, function () {}); }, 1200);
    };
  })();
  function guestChanged() { if (!GUEST) return; emit("ds:change"); keepSoon(); }

  var PHONE = window.matchMedia("(max-width: 760px), (max-height: 520px) and (max-width: 1000px)");
  function phone() { return PHONE.matches; }
  // On phones a tool or the selected part opens as a sheet above the tool bar; the canvas shrinks to fit (DEC-040).
  var fitLater = false;
  function refit() {
    if (!phone()) return;
    if (canvas && canvas._currentTransform) { fitLater = true; return; }  // not while a finger is moving a part
    fit(); setTimeout(fit, 60);
  }
  function fit() {
    var stage = $("ds-stage");
    var extra = 0;
    ["ds-pages", "ds-guide-note"].forEach(function (id) { var el = $(id); if (el && !el.hidden) extra += el.offsetHeight + 12; });
    var pad = phone() ? 20 : 40;
    var maxW = stage.clientWidth - pad, maxH = stage.clientHeight - pad - 4 - extra;
    zoom = Math.max(0.1, Math.min(maxW / W, maxH / H));
    canvas.setDimensions({ width: Math.round(W * zoom), height: Math.round(H * zoom) });
    canvas.setZoom(zoom);
    canvas.requestRenderAll();
  }

  function bg() { return canvas.getObjects().find(function (o) { return o.dsRole === "bg"; }); }
  function makeBg(fill) {
    return new fabric.Rect({ left: 0, top: 0, width: W, height: H, fill: fill || WHITE, dsRole: "bg", name: "Background",
      selectable: false, evented: false, hasControls: false, objectCaching: false });
  }
  function grad(top, bottom, w, h) {
    return new fabric.Gradient({ type: "linear", coords: { x1: 0, y1: 0, x2: 0, y2: h || H },
      colorStops: [{ offset: 0, color: top }, { offset: 1, color: bottom }] });
  }
  function shadow(blur, y, alpha) {
    return new fabric.Shadow({ color: "rgba(0,0,0," + (alpha || 0.3) + ")", blur: blur || 30, offsetX: 0, offsetY: y || 14 });
  }

  // ------------------------------------------------------------------ building blocks
  function text(str, o) {
    return new fabric.Textbox(str || "", Object.assign({
      fontFamily: "Inter", fontWeight: 400, fontSize: 40, fill: INK, lineHeight: 1.15, width: W * 0.8,
      splitByGrapheme: false, editable: true, name: "Text"
    }, o || {}));
  }
  function button(label, o) {
    o = o || {};
    var fs = o.fontSize || 40;
    var txt = new fabric.FabricText(label || "Button", { fontFamily: "Sora", fontWeight: 700, fontSize: fs,
      fill: o.color || INK, originX: "center", originY: "center", dsRole: "label" });
    var padX = fs * 1.1, h = fs * 2.3;
    var box = new fabric.Rect({ width: txt.width + padX * 2, height: h, rx: h / 2, ry: h / 2,
      fill: o.fill || GOLD, originX: "center", originY: "center", dsRole: "box" });
    return new fabric.Group([box, txt], { left: o.left || 0, top: o.top || 0, dsRole: "button", name: "Button",
      shadow: o.shadow === false ? null : shadow(20, 10, 0.25) });
  }
  function chip(o) {
    o = o || {};
    var h = o.height || 72, dark = !!o.dark;
    var circle = new fabric.Circle({ radius: h / 2, fill: GOLD, left: 0, top: 0 });
    var ini = new fabric.FabricText(initials(D.name), { fontFamily: "Sora", fontWeight: 800, fontSize: h * 0.4,
      fill: INK, originX: "center", originY: "center", left: h / 2, top: h / 2 });
    var label = new fabric.FabricText(D.name || "", { fontFamily: "Inter", fontWeight: 600, fontSize: h * 0.42,
      fill: dark ? INK : WHITE, left: h * 1.3, top: h * 0.26, dsRole: "label" });
    return new fabric.Group([circle, ini, label], { left: o.left || 64, top: o.top || 64, dsRole: "chip", name: "Business name" });
  }
  function pill(str, o) {
    o = o || {};
    var fs = o.fontSize || 28;
    var txt = new fabric.FabricText(str, { fontFamily: "Inter", fontWeight: 600, fontSize: fs, fill: o.color || INK,
      originX: "center", originY: "center", dsRole: "label" });
    var h = fs * 2.2;
    var box = new fabric.Rect({ width: txt.width + fs * 1.8, height: h, rx: h / 2, ry: h / 2, fill: o.fill || WHITE,
      stroke: o.stroke || mix(BRAND, WHITE, 0.55), strokeWidth: 2, originX: "center", originY: "center", dsRole: "box" });
    return new fabric.Group([box, txt], { left: o.left || 0, top: o.top || 0, dsRole: "button", name: "Label" });
  }

  function loadImage(url) {
    return fabric.FabricImage.fromURL(url, { crossOrigin: "anonymous" });
  }
  // Scale an image to cover a box and crop it to that box (rounded or round), keeping the crop when moved.
  function cover(img, box, radius, round) {
    var s = Math.max(box.w / img.width, box.h / img.height);
    var cw = box.w / s, ch = box.h / s;
    var clip = round
      ? new fabric.Circle({ radius: Math.min(cw, ch) / 2, originX: "center", originY: "center" })
      : new fabric.Rect({ width: cw, height: ch, rx: (radius || 0) / s, ry: (radius || 0) / s, originX: "center", originY: "center" });
    img.set({ scaleX: s, scaleY: s, originX: "center", originY: "center", left: box.x + box.w / 2, top: box.y + box.h / 2,
      clipPath: clip, dsRole: "photo", name: "Photo" });
    img.setCoords();
    return img;
  }
  function placeholder(box, radius, round) {
    var g = round
      ? new fabric.Circle({ radius: Math.min(box.w, box.h) / 2, left: box.x, top: box.y })
      : new fabric.Rect({ left: box.x, top: box.y, width: box.w, height: box.h, rx: radius || 0, ry: radius || 0 });
    g.set({ fill: grad(mix(BRAND, WHITE, 0.25), DEEP, box.w, box.h), dsRole: "frame", name: "Photo frame" });
    return g;
  }
  async function photoInto(box, radius, round) {
    var url = D.start.photo || (D.photos && D.photos[0] && D.photos[0].url);
    if (url) {
      try { return cover(await loadImage(url), box, radius, round); } catch (e) { /* fall back below */ }
    }
    return placeholder(box, radius, round);
  }
  // The i-th photo of the library (or the poster's own photo first), else a frame to tap and fill.
  async function photoAt(i, box, radius, round) {
    var list = (D.start.photo ? [{ url: D.start.photo }] : []).concat(D.photos || []);
    if (list.length) {
      try { return cover(await loadImage(list[i % list.length].url), box, radius, round); } catch (e) { /* fall back below */ }
    }
    return placeholder(box, radius, round);
  }
  async function logoAt(url, box) {
    var img = await loadImage(url);
    var s = Math.min(box.w / img.width, box.h / img.height);
    img.set({ scaleX: s, scaleY: s, left: box.x + (box.w - img.width * s) / 2, top: box.y + (box.h - img.height * s) / 2,
      name: "Logo", dsRole: "logo" });
    return img;
  }
  // A QR code as one vector shape on a light tile, so it prints sharp at any size.
  function qr(value, size, ink, paper) {
    var q = window.qrcode(0, "M");
    window.qrcode.stringToBytes = window.qrcode.stringToBytesFuncs["UTF-8"];
    q.addData(String(value || " "));
    q.make();
    var n = q.getModuleCount(), quiet = 2, cell = size / (n + 2 * quiet), d = [];
    for (var r = 0; r < n; r++) {
      for (var c = 0; c < n; c++) {
        if (!q.isDark(r, c)) continue;
        var run = 1; while (c + run < n && q.isDark(r, c + run)) run++;
        d.push("M" + c + " " + r + "h" + run + "v1h-" + run + "z");
        c += run - 1;
      }
    }
    var path = new fabric.Path(d.join(""), { left: quiet * cell, top: quiet * cell, scaleX: cell, scaleY: cell, fill: ink || INK, strokeWidth: 0 });
    var tile = new fabric.Rect({ left: 0, top: 0, width: size, height: size, rx: cell * 1.5, ry: cell * 1.5, fill: paper || WHITE });
    return new fabric.Group([tile, path], { name: "QR code", dsRole: "qr", dsQr: String(value || "") });
  }
  function accentBar(x, y, color) {
    return new fabric.Rect({ left: x, top: y, width: 88, height: 10, rx: 5, ry: 5, fill: color || GOLD, name: "Accent" });
  }

  // ------------------------------------------------------------------ templates (match the pack posters)
  // Poster words: the poster's own, else the business's facts, else examples to change.
  function words() {
    var s = D.start, b = D.biz || {}, phone = (b.phones || [])[0];
    var about = String(b.description || "").split(/(?<=[.!?])\s/)[0] || "";
    if (about.length > 110) about = about.slice(0, 109).replace(/\s+\S*$/, "") + "…";
    return {
      head: s.headline || b.name || D.name || "Your headline here",
      sub: s.subtext || about || "Say what you offer in a few words",
      cta: s.cta || (phone ? "Call " + phone : "Call 0700 000 000")
    };
  }
  var TEMPLATES = {
    blank: async function () { return [makeBg(WHITE)]; },
    spotlight: async function () {
      var w = words(), m = 64, u = W / 1080, items = [makeBg(grad(mix(DEEP, BRAND, 0.45), DEEP))];
      items.push(chip({ left: m, top: m }));
      var head = text(w.head, { left: m, width: W - 2 * m, fontFamily: "Sora", fontWeight: 800,
        fontSize: 88 * u, fill: WHITE, lineHeight: 1.05, name: "Headline" });
      var sub = w.sub ? text(w.sub, { left: m, width: W - 2 * m, fontSize: 34 * u, fill: mix(WHITE, BRAND, 0.22), lineHeight: 1.3, name: "Supporting text" }) : null;
      var btn = w.cta ? button(w.cta, { left: m, fill: WHITE, fontSize: 36 * u }) : null;
      var blockH = 44 + head.height + (sub ? 24 + sub.height : 0) + (btn ? 36 + btn.height : 0);
      var top = m + 108 * u;
      var card = { x: m, y: top, w: W - 2 * m, h: Math.max(H * 0.25, H - m - blockH - 40 - top) };
      var ph = await photoInto(card, 40);
      ph.shadow = shadow(40, 24, 0.4);
      items.push(ph);
      var y = card.y + card.h + 40;
      items.push(accentBar(m, y));
      y += 44; head.set({ top: y }); items.push(head); y += head.height;
      if (sub) { y += 24; sub.set({ top: y }); items.push(sub); y += sub.height; }
      if (btn) { btn.set({ top: y + 36 }); items.push(btn); }
      return items;
    },
    split: async function () {
      var w = words(), m = 64, u = W / 1080, bar = 132 * u, items = [makeBg(PAPER)];
      items.push(new fabric.Circle({ left: W * 0.40, top: -H * 0.30, radius: W * 0.5, fill: mix(BRAND, WHITE, 0.84),
        name: "Soft shape", scaleY: (H * 0.96) / W }));
      items.push(chip({ left: m, top: m, height: 68 * u, dark: true }));
      var d = Math.round(Math.min(W * 0.54, (H - bar) * 0.62)), cx = W - d * 0.42, cy = (H - bar) * 0.47;
      items.push(new fabric.Circle({ radius: d / 2 + 16, left: cx - d / 2 - 16, top: cy - d / 2 - 16, fill: BRAND,
        shadow: shadow(30, 16, 0.3), name: "Photo ring" }));
      items.push(await photoInto({ x: cx - d / 2, y: cy - d / 2, w: d, h: d }, 0, true));
      items.push(new fabric.Circle({ radius: 27 * u, left: cx - d / 2 + 14, top: cy + d / 2 - 70 * u, fill: GOLD, stroke: PAPER, strokeWidth: 6, name: "Dot" }));
      var tw = Math.max(W * 0.3, cx - d / 2 - 16 - m - 36);
      var head = text(w.head, { left: m, width: tw, fontFamily: "Sora", fontWeight: 800, fontSize: 76 * u, lineHeight: 1.05, fill: INK, name: "Headline" });
      var sub = w.sub ? text(w.sub, { left: m, width: tw, fontSize: 30 * u, fill: MUTED, lineHeight: 1.35, name: "Supporting text" }) : null;
      var block = head.height + 52 + (sub ? sub.height : 0);
      var y = Math.max(m + 110 * u, cy - block / 2);
      head.set({ top: y }); items.push(head); y += head.height;
      items.push(new fabric.Rect({ left: m, top: y + 18, width: 80, height: 10, rx: 5, ry: 5, fill: BRAND, name: "Accent" }));
      y += 52;
      if (sub) { sub.set({ top: y }); items.push(sub); }
      var x = m;
      (D.chips || []).slice(0, 3).forEach(function (c) {
        var p = pill(c, { left: x, top: H - bar - 40 - 62 * u, fontSize: 28 * u });
        if (x + p.width <= W - m) { items.push(p); x += p.width + 14; }
      });
      items.push(new fabric.Rect({ left: 0, top: H - bar, width: W, height: bar, fill: DEEP, name: "Contact bar" }));
      if (w.cta) {
        var c = text(w.cta, { left: m, width: W - 2 * m, fontFamily: "Sora", fontWeight: 700, fontSize: 46 * u, fill: WHITE, name: "Contact" });
        c.set({ top: H - bar + (bar - c.height) / 2 }); items.push(c);
      }
      return items;
    },
    story: async function () {
      var w = words(), m = 64, u = W / 1080, items = [makeBg(DEEP)];
      items.push(await photoInto({ x: 0, y: 0, w: W, h: H * 0.68 }, 0));
      items.push(new fabric.Rect({ left: 0, top: H * 0.28, width: W, height: H * 0.41, name: "Fade",
        fill: new fabric.Gradient({ type: "linear", coords: { x1: 0, y1: 0, x2: 0, y2: H * 0.41 },
          colorStops: [{ offset: 0, color: "rgba(0,0,0,0)" }, { offset: 1, color: DEEP }] }) }));
      items.push(chip({ left: m, top: 90 * u, height: 80 * u }));
      var pad = 60, inner = W - 2 * m - 2 * pad, x = m + pad;
      var head = text(w.head, { left: x, width: inner, fontFamily: "Sora", fontWeight: 800, fontSize: 100 * u, fill: WHITE, lineHeight: 1.05, name: "Headline" });
      var sub = w.sub ? text(w.sub, { left: x, width: inner, fontSize: 40 * u, fill: mix(WHITE, BRAND, 0.18), lineHeight: 1.3, name: "Supporting text" }) : null;
      var btn = w.cta ? button(w.cta, { left: x, fontSize: 38 * u }) : null;
      var blockH = 44 + head.height + (sub ? 24 + sub.height : 0) + (btn ? 36 + btn.height : 0);
      var bottom = H - 170 * u, top = bottom - blockH - 2 * pad;
      items.push(new fabric.Rect({ left: m, top: top, width: W - 2 * m, height: blockH + 2 * pad, rx: 44, ry: 44,
        fill: "rgba(10,25,55,0.55)", stroke: "rgba(255,255,255,0.32)", strokeWidth: 2, name: "Glass card" }));
      var y = top + pad;
      items.push(accentBar(x, y));
      y += 44; head.set({ top: y }); items.push(head); y += head.height;
      if (sub) { y += 24; sub.set({ top: y }); items.push(sub); y += sub.height; }
      if (btn) { btn.set({ top: y + 36 }); items.push(btn); }
      var foot = text(D.name || "", { left: 0, width: W, textAlign: "center", fontWeight: 600, fontSize: 30 * u, fill: mix(WHITE, DEEP, 0.35), name: "Footer" });
      foot.set({ top: H - 80 * u - foot.height }); items.push(foot);
      return items;
    },
    bold: async function () {
      var w = words(), m = 72, u = W / 1080, items = [makeBg(grad("#ffb627", "#ff7a3d"))];
      items.push(chip({ left: m, top: m, height: 70 * u, dark: true }));
      var head = text(w.head.toUpperCase(), { left: m, top: m + 110 * u, width: W - 2 * m, fontFamily: "Bebas Neue",
        fontSize: (H > W ? 170 : 140) * u, lineHeight: 0.92, fill: INK, textAlign: "center", name: "Headline", dsUpper: true });
      items.push(head);
      var y = head.top + head.height + 24;
      if (w.sub) { var sb = text(w.sub, { left: m, top: y, width: W - 2 * m, textAlign: "center", fontWeight: 600, fontSize: 36 * u, fill: INK, lineHeight: 1.3, name: "Supporting text" }); items.push(sb); y += sb.height; }
      var btn = w.cta ? button(w.cta, { fill: INK, color: WHITE, fontSize: 40 * u }) : null;
      var bottom = H - m - (btn ? btn.height + 30 : 0);
      var d = Math.max(W * 0.2, Math.min(Math.min(W, H) * 0.5, bottom - y - 60));
      var py = y + 40 + (bottom - y - 40 - d) / 2;
      items.push(new fabric.Circle({ radius: d / 2 + 14, left: (W - d) / 2 - 14, top: py - 14, fill: WHITE, name: "Photo ring", shadow: shadow(40, 20, 0.3) }));
      items.push(await photoInto({ x: (W - d) / 2, y: py, w: d, h: d }, 0, true));
      if (btn) { btn.set({ left: (W - btn.width) / 2, top: H - m - btn.height }); items.push(btn); }
      return items;
    },
    minimal: async function () {
      var w = words(), m = 72, u = W / 1080, items = [makeBg(WHITE)];
      var yb = H - m, tail = [];
      if (w.cta) { var ct = text(w.cta, { left: m, width: W - 2 * m, fontFamily: "Sora", fontWeight: 700, fontSize: 36 * u, fill: BRAND, name: "Contact" }); yb -= ct.height; ct.set({ top: yb }); tail.push(ct); yb -= 20; }
      if (w.sub) { var sm = text(w.sub, { left: m, width: W - 2 * m, fontSize: 32 * u, fill: MUTED, lineHeight: 1.35, name: "Supporting text" }); yb -= sm.height; sm.set({ top: yb }); tail.push(sm); yb -= 28; }
      var head = text(w.head, { left: m, width: W - 2 * m, fontFamily: "Playfair Display", fontWeight: 900, fontSize: 84 * u, fill: INK, lineHeight: 1.05, name: "Headline" });
      yb -= head.height; head.set({ top: yb });
      var photoH = Math.max(H * 0.2, yb - 48 - m);
      items.push(await photoInto({ x: m, y: m, w: W - 2 * m, h: photoH }, 28));
      items.push(new fabric.Rect({ left: m, top: yb - 26, width: 60, height: 8, rx: 4, ry: 4, fill: GOLD, name: "Accent" }));
      items.push(head);
      return items.concat(tail);
    }
  };

  // ------------------------------------------------------------------ kinds, pages and details (DEC-038)
  var KINDS = null, info = {}, pages = null, cur = 0, histories = [];
  // Poster templates: the first five (DEC-035), then the phase 1 library (DEC-041), then a blank page.
  var posterList = null;
  function kindTemplates() {
    if (KIND !== "poster") return KINDS.templates[KIND];
    if (!posterList) {
      posterList = [["spotlight", "Spotlight"], ["split", "Split"], ["story", "Story"], ["bold", "Bold offer"], ["minimal", "Minimal"]].map(function (t) {
        return { id: t[0], label: t[1], build: async function () { return [await TEMPLATES[t[0]]()]; } };
      }).concat(KINDS.templates.poster || []).concat([{ id: "blank", label: "Blank page", build: async function () { return [[makeBg(WHITE)]]; } }]);
    }
    return posterList;
  }
  async function buildPages(name) {
    var list = kindTemplates();
    var tpl = list.find(function (x) { return x.id === name; }) || list[0];
    return tpl.build(info);
  }
  function pageJSON(items) { return { version: fabric.version, objects: items.map(function (o) { return o.toObject(EXTRA); }) }; }

  var lastTemplate = null, templateMark = 0;
  async function applyTemplate(name) {
    lastTemplate = name;
    busy = true;
    var built = await buildPages(name);
    canvas.clear();
    if (pages) {
      pages = built.map(pageJSON);
      cur = 0; histories = [];
      await canvas.loadFromJSON(pages[0]);
      canvas.getObjects().forEach(lockState);
    } else {
      built[0].forEach(function (o) { canvas.add(o); });
    }
    canvas.renderAll();
    busy = false;
    if (pages) { history = [snapshot()]; future = []; templateMark = 1; markDirty(true); refreshUndo(); renderPageBar(); guestChanged(); }
    else { record(); templateMark = history.length; }
  }

  async function loadPage(json) {
    busy = true;
    canvas.discardActiveObject();
    canvas.clear();
    await canvas.loadFromJSON(json);
    canvas.getObjects().forEach(lockState);
    canvas.renderAll();
    busy = false;
  }
  async function goPage(i) {
    if (!pages || i === cur || i < 0 || i >= pages.length) return;
    pages[cur] = canvas.toObject(EXTRA);
    histories[cur] = { history: history, future: future };
    cur = i;
    await loadPage(pages[cur]);
    var h = histories[cur];
    history = h ? h.history : [snapshot()]; future = h ? h.future : [];
    propsVisible(false); refreshUndo(); renderPageBar();
  }
  async function addPage(copy) {
    var limits = D.pageLimits || [1, 1];
    if (!pages || pages.length >= limits[1]) return;
    pages[cur] = canvas.toObject(EXTRA);
    histories[cur] = { history: history, future: future };
    var json = copy ? JSON.parse(JSON.stringify(pages[cur])) : { version: fabric.version, objects: [makeBg(WHITE).toObject(EXTRA)] };
    pages.splice(cur + 1, 0, json);
    histories.splice(cur + 1, 0, null);
    thumbs.splice(cur + 1, 0, null);
    cur += 1;
    await loadPage(pages[cur]);
    history = [snapshot()]; future = [];
    markDirty(true); propsVisible(false); refreshUndo(); renderPageBar();
  }
  async function removePage() {
    var limits = D.pageLimits || [1, 1];
    if (!pages || pages.length <= limits[0]) return;
    if (!window.confirm(t("delpage"))) return;
    pages.splice(cur, 1); histories.splice(cur, 1); thumbs.splice(cur, 1);
    cur = Math.min(cur, pages.length - 1);
    await loadPage(pages[cur]);
    var h = histories[cur];
    history = h ? h.history : [snapshot()]; future = h ? h.future : [];
    markDirty(true); refreshUndo(); renderPageBar();
  }
  function allPages() {
    if (!pages) return [canvas.toObject(EXTRA)];
    pages[cur] = canvas.toObject(EXTRA);
    return pages;
  }
  var thumbs = [];
  async function renderPageBar() {
    var bar = $("ds-pages");
    if (!bar || !pages) return;
    var names = (KINDS && KINDS.pageNames[KIND]) || null, limits = D.pageLimits || [1, 1];
    var wasHidden = bar.hidden;
    bar.hidden = false;
    bar.innerHTML = "";
    pages.forEach(function (pg, i) {
      var b = document.createElement("button");
      b.type = "button"; b.className = "ds-pg" + (i === cur ? " is-on" : "");
      b.setAttribute("aria-label", (names ? names[i] : t("page") + " " + (i + 1)));
      var img = document.createElement("img"); img.alt = "";
      if (thumbs[i] && i !== cur) img.src = thumbs[i];
      var cap = document.createElement("span"); cap.textContent = names ? (names[i] || i + 1) : String(i + 1);
      b.appendChild(img); b.appendChild(cap);
      b.addEventListener("click", function () { goPage(i); });
      bar.appendChild(b);
    });
    if (limits[1] > limits[0]) {
      var add = document.createElement("button");
      add.type = "button"; add.className = "ds-pg ds-pg--add"; add.textContent = "+ " + t("addpage");
      add.addEventListener("click", function () { addPage(false); });
      var dup = document.createElement("button");
      dup.type = "button"; dup.className = "ds-pg ds-pg--add"; dup.textContent = t("duppage");
      dup.addEventListener("click", function () { addPage(true); });
      var del = document.createElement("button");
      del.type = "button"; del.className = "ds-pg ds-pg--add ds-pg--del"; del.textContent = t("delpagebtn");
      del.disabled = pages.length <= limits[0];
      del.addEventListener("click", removePage);
      bar.appendChild(add); bar.appendChild(dup); bar.appendChild(del);
    }
    if (wasHidden) fit();
    // Small pictures of each page, drawn after the bar shows.
    var list = allPages();
    for (var i = 0; i < list.length; i++) {
      try { thumbs[i] = await renderPage(list[i], 140 / W, "jpeg", 0.7); } catch (e) { continue; }
      var im = bar.querySelectorAll(".ds-pg img")[i];
      if (im) im.src = thumbs[i];
    }
  }

  // Draw a saved page on a hidden canvas: for thumbnails, the saved picture, PNG and PDF.
  async function renderPage(json, mult, type, quality) {
    var sc = new fabric.StaticCanvas(document.createElement("canvas"), { width: W, height: H, enableRetinaScaling: false,
      renderOnAddRemove: false });
    try {
      await sc.loadFromJSON(json);
      sc.renderAll();
      return sc.toDataURL({ format: type || "png", quality: quality || 0.92, multiplier: mult || 1, enableRetinaScaling: false });
    } finally { sc.dispose(); }
  }

  // ------------------------------------------------------------------ Details tab: words that fill the design
  function buildDetails() {
    var pane = $("ds-details");
    if (!pane || KIND === "poster") return;
    var fields = KINDS.fields[KIND] || [];
    var box = $("ds-details-fields");
    box.innerHTML = "";
    fields.forEach(function (f) {
      var key = f[0], label = f[1], kind = f[2];
      var wrap = document.createElement("label"); wrap.className = "ds-field";
      var sp = document.createElement("span"); sp.textContent = label; wrap.appendChild(sp);
      var input;
      if (kind === "lang" || kind === "event") {
        input = document.createElement("select");
        KINDS.choices[kind].forEach(function (c) { var o = document.createElement("option"); o.value = c[0]; o.textContent = c[1]; input.appendChild(o); });
      } else if (kind === "area") {
        input = document.createElement("textarea"); input.rows = 3;
      } else {
        input = document.createElement("input"); input.type = "text";
      }
      input.value = info[key] == null ? "" : info[key];
      input.dataset.key = key;
      input.addEventListener("input", function () { info[key] = this.value; markDirty(true); });
      input.addEventListener("change", function () { info[key] = this.value; markDirty(true); });
      wrap.appendChild(input);
      box.appendChild(wrap);
    });
  }
  async function applyDetails() {
    if (history.length > templateMark && !window.confirm(t("redo-details"))) return;
    await applyTemplate(lastTemplate || (kindTemplates() || [{ id: "spotlight" }])[0].id);
    if (phone()) sheet(false);  // show the person their words on the design
  }
  async function buildTemplateButtons() {
    var list = kindTemplates(), box = $("ds-kind-templates");
    if (!list || !box) return;
    box.innerHTML = "";
    for (var i = 0; i < list.length; i++) {
      (function (tpl) {
        var b = document.createElement("button");
        b.type = "button"; b.dataset.kindTemplate = tpl.id;
        var img = document.createElement("img"); img.alt = ""; img.className = "ds-tthumb";
        img.style.aspectRatio = W + " / " + H;
        b.appendChild(img); b.appendChild(document.createTextNode(tpl.label));
        b.addEventListener("click", function () {
          if (history.length > templateMark && !window.confirm(t("confirm"))) return;
          applyTemplate(tpl.id);
        });
        box.appendChild(b);
      })(list[i]);
    }
    // Draw each template's picture only when its button comes into view, one at a time, so a long list stays light.
    var queue = [], running = false, imgs = box.querySelectorAll("img");
    async function drain() {
      if (running) return;
      running = true;
      while (queue.length) {
        var j = queue.shift();
        try {
          var built = await list[j].build(info);
          imgs[j].src = await renderPage(pageJSON(built[0]), 220 / W, "jpeg", 0.75);
        } catch (e) { /* the label is enough */ }
      }
      running = false;
    }
    function want(j) { if (imgs[j].dataset.asked) return; imgs[j].dataset.asked = "1"; queue.push(j); drain(); }
    if ("IntersectionObserver" in window) {
      var io = new IntersectionObserver(function (entries) {
        entries.forEach(function (e) { if (e.isIntersecting) { want(+e.target.dataset.i); io.unobserve(e.target); } });
      }, { root: null, rootMargin: "200px" });
      imgs.forEach(function (img, j) { img.dataset.i = j; io.observe(img); });
    } else {
      for (var j = 0; j < list.length; j++) want(j);
    }
  }

  // While the website's photos come in, ask for them and refill an untouched design.
  function pollPhotos() {
    if (!D.importing || !D.urls.photos) return;
    var tries = 0;
    var timer = setInterval(async function () {
      tries++;
      try {
        var res = await fetch(D.urls.photos, { credentials: "same-origin" });
        var body = await res.json();
        var more = body.photos.length > D.photos.length || body.logos.length > D.logos.length;
        D.photos = body.photos; D.logos = body.logos;
        if (more) {
          renderPhotos();
          if (!D.design && lastTemplate && history.length <= templateMark) { await applyTemplate(lastTemplate); markDirty(false); buildTemplateButtons(); }
        }
        if (!body.importing || tries > 60) clearInterval(timer);
      } catch (e) { clearInterval(timer); }
    }, 4000);
  }

  // ------------------------------------------------------------------ history and status
  function snapshot() { return JSON.stringify(canvas.toObject(EXTRA)); }
  function record() {
    if (busy) return;
    history.push(snapshot());
    if (history.length > 60) history.shift();
    future = [];
    markDirty(history.length > 1);
    refreshUndo();
    guestChanged();
  }
  var recordSoon = (function () { var timer; return function () { clearTimeout(timer); timer = setTimeout(record, 350); }; })();
  async function restore(json) {
    busy = true;
    await canvas.loadFromJSON(JSON.parse(json));
    canvas.getObjects().forEach(lockState);
    canvas.renderAll();
    busy = false;
    syncProps();
  }
  async function undo() { if (history.length < 2) return; future.push(history.pop()); await restore(history[history.length - 1]); markDirty(true); refreshUndo(); }
  async function redo() { if (!future.length) return; var s = future.pop(); history.push(s); await restore(s); markDirty(true); refreshUndo(); }
  function refreshUndo() { $("ds-undo").disabled = history.length < 2; $("ds-redo").disabled = !future.length; }
  function status(msg) { $("ds-status").textContent = msg; }
  function savedText() { return localId ? t("saved-device") : (posterId ? t("saved") : ""); }
  function markDirty(value) { dirty = value; status(value ? t("unsaved") : savedText()); }

  function lockState(o) {
    if (o.dsRole === "bg") { o.set({ selectable: false, evented: false }); return; }
    var locked = !!o.dsLocked;
    o.set({ lockMovementX: locked, lockMovementY: locked, lockScalingX: locked, lockScalingY: locked,
      lockRotation: locked, hasControls: !locked });
  }

  // ------------------------------------------------------------------ adding things
  function place(obj, center) {
    if (center !== false) {
      obj.set({ left: (W - obj.getScaledWidth()) / 2, top: (H - obj.getScaledHeight()) / 2 });
      if (obj.originX === "center") obj.set({ left: W / 2, top: H / 2 });
    }
    canvas.add(obj);
    canvas.setActiveObject(obj);
    obj.setCoords();
    canvas.requestRenderAll();
  }
  var ADD = {
    heading: function () { place(text("Your headline", { fontFamily: "Sora", fontWeight: 800, fontSize: 96 * W / 1080, width: W * 0.8, name: "Headline" })); },
    subheading: function () { place(text("A short line about your offer", { fontFamily: "Sora", fontWeight: 700, fontSize: 54 * W / 1080, width: W * 0.75, name: "Subheading" })); },
    body: function () { place(text("Tell people what you do, where you are and how to reach you.", { fontSize: 36 * W / 1080, width: W * 0.7, lineHeight: 1.35, name: "Body text" })); },
    button: function () { place(button("Call us today", { fontSize: 40 * W / 1080 })); },
    tag: function () { place(pill("NEW", { fill: INK, color: WHITE, stroke: INK, fontSize: 30 * W / 1080 })); },
    chip: function () { place(chip({ dark: lum(toHex(typeof (bg() || {}).fill === "string" ? bg().fill : "#000000")) > 0.5 })); },
    logo: function () { if (D.logos.length) addPicture(D.logos[0].url, true); else openTab("photos"); }
  };
  var SHAPES = {
    rect: function () { return new fabric.Rect({ width: W * 0.3, height: W * 0.3, fill: BRAND, name: "Square" }); },
    round: function () { return new fabric.Rect({ width: W * 0.4, height: W * 0.25, rx: 36, ry: 36, fill: BRAND, name: "Rounded box" }); },
    circle: function () { return new fabric.Circle({ radius: W * 0.15, fill: GOLD, name: "Circle" }); },
    triangle: function () { return new fabric.Triangle({ width: W * 0.3, height: W * 0.26, fill: BRAND, name: "Triangle" }); },
    line: function () { return new fabric.Rect({ width: W * 0.5, height: 8, rx: 4, ry: 4, fill: INK, name: "Line" }); },
    pill: function () { return new fabric.Rect({ width: W * 0.4, height: 90, rx: 45, ry: 45, fill: GOLD, name: "Pill" }); },
    star: function () {
      var pts = [], r1 = W * 0.14, r2 = r1 * 0.45;
      for (var i = 0; i < 10; i++) { var a = Math.PI / 5 * i - Math.PI / 2, r = i % 2 ? r2 : r1; pts.push({ x: Math.cos(a) * r, y: Math.sin(a) * r }); }
      return new fabric.Polygon(pts, { fill: GOLD, name: "Star" });
    },
    frame: function () { return placeholder({ x: 0, y: 0, w: W * 0.5, h: W * 0.5 }, 28); }
  };

  async function addPicture(url, isLogo) {
    var img = await loadImage(url);
    var target = isLogo ? W * 0.28 : W * 0.6;
    var s = Math.min(target / img.width, target / img.height);
    img.set({ scaleX: s, scaleY: s, name: isLogo ? "Logo" : "Photo", dsRole: isLogo ? "logo" : "photo" });
    place(img);
  }
  async function photoAsBackground(url) {
    var img = await loadImage(url);
    cover(img, { x: 0, y: 0, w: W, h: H }, 0);
    img.set({ name: "Background photo" });
    canvas.add(img);
    canvas.moveObjectTo(img, 1);
    canvas.setActiveObject(img);
    canvas.requestRenderAll();
  }
  async function replacePhoto(target, url) {
    var img = await loadImage(url);
    var w = target.getScaledWidth(), h = target.getScaledHeight();
    var clip = target.clipPath, round = clip && clip.type && clip.type.toLowerCase() === "circle";
    var radius = clip && clip.rx ? clip.rx * target.scaleX : 0;
    if (clip) { w = (clip.width || clip.radius * 2) * target.scaleX; h = (clip.height || clip.radius * 2) * target.scaleY; }
    var center = target.getCenterPoint();
    cover(img, { x: center.x - w / 2, y: center.y - h / 2, w: w, h: h }, radius, round);
    img.set({ angle: target.angle, opacity: target.opacity, shadow: target.shadow, name: target.name, dsRole: target.dsRole === "frame" ? "photo" : target.dsRole });
    if (!clip && target.dsRole !== "frame") img.set({ clipPath: null, scaleX: target.scaleX * (target.width / img.width), scaleY: target.scaleX * (target.width / img.width) });
    var index = canvas.getObjects().indexOf(target);
    canvas.remove(target);
    canvas.insertAt(index, img);
    canvas.setActiveObject(img);
    canvas.requestRenderAll();
    record();
  }

  // ------------------------------------------------------------------ properties panel
  var props = $("ds-props");
  function active() { return canvas.getActiveObject(); }
  function isText(o) { return o && /text/i.test(o.type || ""); }
  function textOf(o) {
    if (!o) return null;
    if (isText(o)) return o;
    if (o.type && o.type.toLowerCase() === "group") return o.getObjects().find(function (c) { return c.dsRole === "label"; }) || null;
    return null;
  }
  function boxOf(o) {
    if (!o) return null;
    if (o.type && o.type.toLowerCase() === "group") return o.getObjects().find(function (c) { return c.dsRole === "box"; }) || null;
    return /rect|circle|triangle|polygon|path/i.test(o.type || "") ? o : null;
  }
  function isImage(o) { return o && /image/i.test(o.type || ""); }
  var propsWasHidden = true;
  function propsVisible(on) {
    props.hidden = !on;
    root.classList.toggle("ds--props", on);
    if (propsWasHidden !== !on) { propsWasHidden = !on; if (window.innerWidth > 1100) setTimeout(fit, 0); else refit(); }
  }
  function showGroup(name, on) { props.querySelectorAll('[data-for="' + name + '"]').forEach(function (el) { el.hidden = !on; }); }

  function syncProps() {
    var o = active();
    if (!o || o.type === "activeselection" || o.type === "activeSelection") {
      propsVisible(!!o);
      if (o) { showGroup("text", false); showGroup("fill", false); showGroup("image", false); }
      return;
    }
    propsVisible(true);
    $("ds-props-title").textContent = o.name || "Selected";
    var tx = textOf(o), box = boxOf(o);
    showGroup("text", !!tx);
    showGroup("fill", !!box || o.dsRole === "frame");
    showGroup("image", isImage(o) || o.dsRole === "frame");
    showGroup("radius", !!box && /rect/i.test(box.type));
    if (tx) {
      $("p-text").value = tx.text;
      $("p-font").value = tx.fontFamily;
      $("p-size").value = Math.round(tx.fontSize * (o.scaleY || 1) * (tx === o ? 1 : 1));
      $("p-bold").setAttribute("aria-pressed", String(+tx.fontWeight >= 700));
      $("p-italic").setAttribute("aria-pressed", String(tx.fontStyle === "italic"));
      $("p-upper").setAttribute("aria-pressed", String(!!o.dsUpper));
      props.querySelectorAll("[data-align]").forEach(function (b) { b.setAttribute("aria-pressed", String((tx.textAlign || "left") === b.dataset.align)); });
      $("p-text-color").value = toHex(tx.fill);
      $("p-line").value = tx.lineHeight || 1.16;
      $("p-spacing").value = tx.charSpacing || 0;
    }
    if (box) {
      $("p-fill").value = toHex(typeof box.fill === "string" ? box.fill : BRAND);
      $("p-stroke").value = toHex(box.stroke || "#000000");
      $("p-stroke-w").value = box.strokeWidth || 0;
      $("p-radius").value = box.rx || 0;
    }
    if (isImage(o)) {
      var c = o.clipPath;
      $("p-img-radius").value = c && c.rx && c.width ? Math.round(c.rx / Math.min(c.width, c.height) * 100) : 0;
    }
    $("p-opacity").value = o.opacity == null ? 1 : o.opacity;
    $("p-shadow").checked = !!o.shadow;
    $("p-lock").textContent = o.dsLocked ? $("p-lock").dataset.unlock : $("p-lock").dataset.lock;
  }

  // Rebuild a button or label group so its box fits new words.
  function relayout(group) {
    var tx = textOf(group), box = boxOf(group);
    if (!tx || !box || group.dsRole !== "button") return;
    tx.initDimensions && tx.initDimensions();
    var padX = tx.fontSize * (box.stroke && box.strokeWidth ? 0.9 : 1.1);
    box.set({ width: tx.width + padX * 2 });
    group.triggerLayout ? group.triggerLayout() : group.setCoords();
  }

  function setText(prop, value) {
    var o = active(), tx = textOf(o);
    if (!tx) return;
    tx.set(prop, value);
    if (tx !== o) relayout(o);
    tx.initDimensions && tx.initDimensions();
    o.setCoords();
    canvas.requestRenderAll();
    recordSoon();
  }

  function bindProps() {
    $("p-text").addEventListener("input", function () {
      var o = active();
      var v = this.value;
      setText("text", o && o.dsUpper ? v.toUpperCase() : v);
    });
    var fontSel = $("p-font");
    FONTS.forEach(function (f) { var op = document.createElement("option"); op.value = f[0]; op.textContent = f[0]; fontSel.appendChild(op); });
    fontSel.addEventListener("change", function () {
      var tx = textOf(active()); if (!tx) return;
      var weights = WEIGHTS[this.value] || [400];
      var bold = +tx.fontWeight >= 700;
      setText("fontWeight", bold ? weights[weights.length - 1] : weights[0]);
      setText("fontFamily", this.value);
    });
    $("p-size").addEventListener("input", function () {
      var o = active(), v = +this.value; if (!v) return;
      if (o && isText(o) && o.scaleY !== 1) o.set({ scaleX: 1, scaleY: 1 });
      setText("fontSize", v);
    });
    $("p-bold").addEventListener("click", function () {
      var tx = textOf(active()); if (!tx) return;
      var weights = WEIGHTS[tx.fontFamily] || [400, 700];
      var bold = +tx.fontWeight >= 700;
      setText("fontWeight", bold ? weights[0] : weights[weights.length - 1]);
      syncProps();
    });
    $("p-italic").addEventListener("click", function () {
      var tx = textOf(active()); if (!tx) return;
      setText("fontStyle", tx.fontStyle === "italic" ? "normal" : "italic"); syncProps();
    });
    $("p-upper").addEventListener("click", function () {
      var o = active(), tx = textOf(o); if (!tx) return;
      o.dsUpper = !o.dsUpper;
      setText("text", o.dsUpper ? tx.text.toUpperCase() : tx.text.charAt(0) + tx.text.slice(1).toLowerCase());
      syncProps();
    });
    props.querySelectorAll("[data-align]").forEach(function (b) {
      b.addEventListener("click", function () { setText("textAlign", b.dataset.align); syncProps(); });
    });
    $("p-text-color").addEventListener("input", function () { setText("fill", this.value); });
    $("p-line").addEventListener("input", function () { setText("lineHeight", +this.value); });
    $("p-spacing").addEventListener("input", function () { setText("charSpacing", +this.value); });

    function setBox(prop, value) {
      var o = active(), box = boxOf(o) || (o && o.dsRole === "frame" ? o : null); if (!box) return;
      box.set(prop, value);
      if (prop === "rx") box.set("ry", value);
      canvas.requestRenderAll(); recordSoon();
    }
    $("p-fill").addEventListener("input", function () { setBox("fill", this.value); });
    $("p-stroke").addEventListener("input", function () { setBox("stroke", this.value); });
    $("p-stroke-w").addEventListener("input", function () { setBox("strokeWidth", +this.value); });
    $("p-radius").addEventListener("input", function () { setBox("rx", +this.value); });
    $("p-img-radius").addEventListener("input", function () {
      var o = active(); if (!isImage(o)) return;
      var c = o.clipPath;
      if (!c || /circle/i.test(c.type)) {
        c = new fabric.Rect({ width: o.width, height: o.height, originX: "center", originY: "center" });
        o.clipPath = c;
      }
      var r = Math.min(c.width, c.height) * (+this.value / 100);
      c.set({ rx: r, ry: r });
      o.dirty = true; canvas.requestRenderAll(); recordSoon();
    });
    $("p-replace").addEventListener("click", function () { replaceMode = true; openTab("photos", true); });
    $("p-flip").addEventListener("click", function () { var o = active(); if (!o) return; o.set("flipX", !o.flipX); canvas.requestRenderAll(); record(); });
    $("p-opacity").addEventListener("input", function () { var o = active(); if (!o) return; o.set("opacity", +this.value); canvas.requestRenderAll(); recordSoon(); });
    $("p-shadow").addEventListener("change", function () { var o = active(); if (!o) return; o.set("shadow", this.checked ? shadow(30, 14, 0.3) : null); canvas.requestRenderAll(); record(); });
    props.querySelectorAll("[data-arrange]").forEach(function (b) {
      b.addEventListener("click", function () {
        var o = active(); if (!o) return;
        var how = b.dataset.arrange;
        if (how === "front") canvas.bringObjectToFront(o);
        if (how === "forward") canvas.bringObjectForward(o);
        if (how === "backward") canvas.sendObjectBackwards(o);
        if (how === "back") canvas.sendObjectToBack(o);
        if (how === "center") { o.set({ left: W / 2 - (o.originX === "center" ? 0 : o.getScaledWidth() / 2) }); o.setCoords(); }
        var b0 = bg(); if (b0) canvas.sendObjectToBack(b0);
        canvas.requestRenderAll(); record();
      });
    });
    $("p-dup").addEventListener("click", duplicate);
    $("p-lock").addEventListener("click", function () { var o = active(); if (!o) return; o.dsLocked = !o.dsLocked; lockState(o); syncProps(); canvas.requestRenderAll(); record(); });
    $("p-delete").addEventListener("click", removeActive);
    $("ds-deselect").addEventListener("click", function () { canvas.discardActiveObject(); canvas.requestRenderAll(); propsVisible(false); });
  }

  async function duplicate() {
    var o = active(); if (!o) return;
    var copy = await o.clone(EXTRA);
    copy.set({ left: o.left + 30, top: o.top + 30, dsLocked: false });
    lockState(copy);
    canvas.add(copy); canvas.setActiveObject(copy); canvas.requestRenderAll(); record();
  }
  function removeActive() {
    var sel = canvas.getActiveObjects();
    if (!sel.length) return;
    sel.forEach(function (o) { if (o.dsRole !== "bg") canvas.remove(o); });
    canvas.discardActiveObject(); canvas.requestRenderAll(); propsVisible(false); record();
  }

  // ------------------------------------------------------------------ panels
  var replaceMode = false, bgPhotoMode = false;
  function sheet(on) { root.classList.toggle("ds--sheet", on); refit(); }
  function openTab(name, scroll) {
    if (scroll && phone()) {
      var again = root.querySelector('.ds-tab.is-on[data-tab="' + name + '"]') && root.classList.contains("ds--sheet") && !root.classList.contains("ds--props");
      if (root.classList.contains("ds--props")) {
        if (!replaceMode && !bgPhotoMode) { canvas.discardActiveObject(); canvas.requestRenderAll(); }
        propsVisible(false);
      }
      sheet(!again);
    }
    root.querySelectorAll(".ds-tab").forEach(function (b) { b.classList.toggle("is-on", b.dataset.tab === name); });
    root.querySelectorAll(".ds-pane").forEach(function (p) { p.hidden = p.dataset.pane !== name; });
    var title = $("ds-photos-title");
    title.textContent = replaceMode ? title.dataset.replace : title.dataset.add;
    if (scroll && phone()) $("ds-panel").scrollTop = 0;
  }
  function photoButton(item, isLogo) {
    var b = document.createElement("button");
    b.type = "button";
    if (isLogo) b.className = "is-logo";
    var img = document.createElement("img");
    img.src = item.thumb; img.alt = ""; img.loading = "lazy"; img.width = 120; img.height = 120;
    b.appendChild(img);
    b.addEventListener("click", async function () {
      var o = active();
      if (replaceMode && o && (isImage(o) || o.dsRole === "frame")) { replaceMode = false; await replacePhoto(o, item.url); openTab("photos"); return; }
      if (bgPhotoMode) { bgPhotoMode = false; await photoAsBackground(item.url); record(); return; }
      replaceMode = false;
      var frame = o && o.dsRole === "frame" ? o : null;
      if (frame) { await replacePhoto(frame, item.url); return; }
      await addPicture(item.url, isLogo); record();
    });
    return b;
  }
  function renderPhotos() {
    var box = $("ds-photos");
    box.textContent = "";
    D.photos.forEach(function (p) { box.appendChild(photoButton(p, false)); });
    D.logos.forEach(function (p) { box.appendChild(photoButton(p, true)); });
    $("ds-photos-empty").hidden = !!(D.photos.length || D.logos.length);
  }
  function swatch(color, onPick, wide) {
    var b = document.createElement("button");
    b.type = "button";
    b.className = "ds-swatch" + (wide ? " ds-swatch--wide" : "");
    b.setAttribute("aria-label", typeof color === "string" ? color : "gradient");
    var cnv = document.createElement("canvas"); cnv.width = 44; cnv.height = 44; // Paint the swatch without inline styles (CSP).
    var ctx = cnv.getContext("2d");
    if (Array.isArray(color)) { var g = ctx.createLinearGradient(0, 0, 0, 44); g.addColorStop(0, color[0]); g.addColorStop(1, color[1]); ctx.fillStyle = g; }
    else ctx.fillStyle = color;
    ctx.fillRect(0, 0, 44, 44);
    b.style.backgroundImage = "url(" + cnv.toDataURL() + ")";
    b.style.backgroundSize = "cover";
    b.addEventListener("click", function () { onPick(color); });
    return b;
  }
  function setBackground(color) {
    var b0 = bg(); if (!b0) { b0 = makeBg(WHITE); canvas.insertAt(0, b0); }
    b0.set("fill", Array.isArray(color) ? grad(color[0], color[1]) : color);
    canvas.requestRenderAll(); record();
  }
  function bindPanels() {
    root.querySelectorAll(".ds-tab").forEach(function (b) { b.addEventListener("click", function () { replaceMode = false; bgPhotoMode = false; openTab(b.dataset.tab, true); }); });
    root.querySelectorAll("[data-template]").forEach(function (b) {
      b.addEventListener("click", function () {
        if (history.length > 1 && !window.confirm(t("confirm"))) return;
        applyTemplate(b.dataset.template);
      });
    });
    root.querySelectorAll("[data-add]").forEach(function (b) { b.addEventListener("click", function () { ADD[b.dataset.add](); if (b.dataset.add !== "logo") record(); }); });
    root.querySelectorAll("[data-shape]").forEach(function (b) { b.addEventListener("click", function () { place(SHAPES[b.dataset.shape]()); record(); }); });
    var samples = $("ds-font-samples");
    FONTS.forEach(function (f) {
      var b = document.createElement("button");
      b.type = "button"; b.className = f[2]; b.textContent = f[3];
      b.addEventListener("click", function () {
        var tx = textOf(active());
        if (tx) { setText("fontWeight", f[1]); setText("fontFamily", f[0]); syncProps(); }
        else { place(text(f[0] === "Bebas Neue" ? "YOUR HEADLINE" : "Your headline", { fontFamily: f[0], fontWeight: f[1], fontSize: 90 * W / 1080, width: W * 0.8, name: "Headline" })); record(); }
      });
      samples.appendChild(b);
    });
    renderPhotos();
    var presets = $("ds-bg-presets");
    [BRAND, DEEP, WHITE, PAPER, INK, GOLD, mix(BRAND, WHITE, 0.85)].forEach(function (c) { presets.appendChild(swatch(c, setBackground)); });
    [[mix(DEEP, BRAND, 0.45), DEEP], ["#ffb627", "#ff7a3d"], ["#1b4c8c", "#0a2245"], [WHITE, mix(BRAND, WHITE, 0.75)]]
      .forEach(function (g) { presets.appendChild(swatch(g, setBackground, true)); });
    $("ds-bg-color").value = BRAND;
    $("ds-bg-color").addEventListener("input", function () { var b0 = bg(); if (b0) { b0.set("fill", this.value); canvas.requestRenderAll(); recordSoon(); } });
    $("ds-bg-photo").addEventListener("click", function () { bgPhotoMode = true; openTab("photos", true); });
    var brandBox = $("ds-brand-swatches");
    [BRAND, DEEP, GOLD, "#ff7a3d", INK, WHITE, mix(BRAND, WHITE, 0.7)].forEach(function (c) {
      brandBox.appendChild(swatch(c, function (color) {
        var o = active(); if (!o) return;
        var tx = textOf(o), box = boxOf(o);
        if (isText(o)) setText("fill", color);
        else if (box) { box.set("fill", color); canvas.requestRenderAll(); record(); }
        else if (tx) setText("fill", color);
      }));
    });
    var upload = $("ds-upload");
    upload.querySelector("input[type=file]").addEventListener("change", function () { uploadImage(upload, this); });
  }

  // Shrink a picture in the browser: a photo to 1600 px (JPEG), a logo to 800 px (PNG, keeps see-through parts).
  function shrink(file, max, type) {
    return new Promise(function (resolve, reject) {
      var fr = new FileReader();  // a data: address, because the page's security rules allow data: pictures but not blob:
      fr.onerror = function () { reject(new Error(t("not-image"))); };
      fr.onload = function () {
        var img = new Image();
        img.onload = function () {
          var k = Math.min(1, max / Math.max(img.naturalWidth, img.naturalHeight)), c = document.createElement("canvas");
          c.width = Math.max(1, Math.round(img.naturalWidth * k)); c.height = Math.max(1, Math.round(img.naturalHeight * k));
          c.getContext("2d").drawImage(img, 0, 0, c.width, c.height);
          resolve(c.toDataURL(type, 0.86));
        };
        img.onerror = function () { reject(new Error(t("not-image"))); };
        img.src = fr.result;
      };
      fr.readAsDataURL(file);
    });
  }
  async function uploadOnDevice(form, input) {
    var file = input.files[0], logo = form.querySelector("[name=logo]").checked;
    if (!form.querySelector("[name=rights]").checked) throw new Error(t("rights"));
    if (file.size > 15 * 1024 * 1024) throw new Error(t("too-big"));
    if (!/^image\//.test(file.type || "")) throw new Error(t("not-image"));
    var url = await shrink(file, logo ? 800 : 1600, logo ? "image/png" : "image/jpeg");
    var thumb = await shrink(file, 240, "image/jpeg");
    var rec = await STORE.savePhoto({ projectId: D.projectId, logo: logo, url: url, thumb: thumb });
    return { item: { id: rec.id, url: url, thumb: thumb }, logo: logo };
  }
  async function uploadImage(form, input) {
    var err = $("ds-upload-error");
    err.hidden = true;
    if (!input.files.length) return;
    if (GUEST && !onDevice) { input.value = ""; gate("upload"); return; }
    if (onDevice) {
      try {
        var got = await uploadOnDevice(form, input);
        (got.logo ? D.logos : D.photos).unshift(got.item);
        renderPhotos();
        input.value = "";
        var sel = active();
        if (replaceMode && sel && (isImage(sel) || sel.dsRole === "frame")) { replaceMode = false; await replacePhoto(sel, got.item.url); }
        else { await addPicture(got.item.url, got.logo); record(); }
      } catch (e) { err.textContent = e.message; err.hidden = false; input.value = ""; }
      return;
    }
    var fd = new FormData();
    fd.append("image", input.files[0]);
    if (form.querySelector("[name=rights]").checked) fd.append("rights", "on");
    if (form.querySelector("[name=logo]").checked) fd.append("kind", "logo");
    try {
      var res = await fetch(D.urls.upload, { method: "POST", body: fd, headers: { "X-CSRFToken": csrf() }, credentials: "same-origin" });
      var body = await res.json();
      if (!res.ok) throw new Error(body.error || "Upload failed");
      var item = { id: body.id, url: body.url, thumb: body.thumb };
      (body.kind === "logo" ? D.logos : D.photos).unshift(item);
      renderPhotos();
      input.value = "";
      var o = active();
      if (replaceMode && o && (isImage(o) || o.dsRole === "frame")) { replaceMode = false; await replacePhoto(o, item.url); }
      else { await addPicture(item.url, body.kind === "logo"); record(); }
    } catch (e) { err.textContent = e.message; err.hidden = false; input.value = ""; }
  }

  function csrf() {
    var m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/);
    if (m) return decodeURIComponent(m[1]);
    var el = document.querySelector("input[name=csrfmiddlewaretoken]");
    return el ? el.value : "";
  }

  // ------------------------------------------------------------------ size change, export, save
  async function changeFormat(fmt) {
    var next = D.sizes[fmt]; if (!next) return;
    if ($("ds-pdf")) $("ds-pdf").hidden = !(D.print && D.print[fmt]);
    if ($("ds-guide-note")) $("ds-guide-note").hidden = !(D.print && D.print[fmt] && D.print[fmt].bleed);
    if (lastTemplate && history.length === templateMark) {
      W = next[0]; H = next[1]; D.format = fmt; fit();
      await applyTemplate(lastTemplate);
      buildTemplateButtons();
      return;
    }
    var k = Math.min(next[0] / W, next[1] / H);
    var dx = (next[0] - W * k) / 2, dy = (next[1] - H * k) / 2;
    W = next[0]; H = next[1]; D.format = fmt;
    canvas.getObjects().forEach(function (o) {
      if (o.dsRole === "bg") { o.set({ width: W, height: H, left: 0, top: 0 }); if (o.fill && o.fill.coords) o.set("fill", grad(o.fill.colorStops[0].color, o.fill.colorStops[o.fill.colorStops.length - 1].color)); return; }
      o.set({ left: o.left * k + dx, top: o.top * k + dy, scaleX: o.scaleX * k, scaleY: o.scaleY * k });
      o.setCoords();
    });
    fit(); record();
  }
  // Custom size (DEC-041): any width and height; the design is resized to fit, like any other size change.
  var sizeBefore = null;
  function askSize() {
    var dlg = $("ds-size-dialog"), cur = D.sizes.custom || [W, H];
    sizeBefore = D.format;
    $("ds-size-w").value = Math.round(cur[0]); $("ds-size-h").value = Math.round(cur[1]); $("ds-size-error").hidden = true;
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", "");
  }
  function closeSize(apply) {
    var dlg = $("ds-size-dialog");
    if (apply) {
      var lim = D.customLimits || [200, 4000], w = parseInt($("ds-size-w").value, 10), hh = parseInt($("ds-size-h").value, 10);
      if (!(w >= lim[0] && w <= lim[1] && hh >= lim[0] && hh <= lim[1])) { $("ds-size-error").hidden = false; return; }
      D.sizes.custom = [w, hh];
      if (dlg.close) dlg.close(); else dlg.removeAttribute("open");
      if (D.format === "custom") { D.format = ""; }
      changeFormat("custom");
      $("ds-format").value = "custom";
      return;
    }
    if (dlg.close) dlg.close(); else dlg.removeAttribute("open");
    if (sizeBefore && sizeBefore !== "custom") $("ds-format").value = sizeBefore;
  }
  function bindSizeDialog() {
    if (!$("ds-size-dialog")) return;
    $("ds-size-form").addEventListener("submit", function (e) { e.preventDefault(); closeSize(true); });
    $("ds-size-cancel").addEventListener("click", function () { closeSize(false); });
    $("ds-size-dialog").addEventListener("cancel", function (e) { e.preventDefault(); closeSize(false); });
    root.querySelectorAll("[data-size]").forEach(function (b) {
      b.addEventListener("click", function () { var p = b.dataset.size.split("x"); $("ds-size-w").value = p[0]; $("ds-size-h").value = p[1]; });
    });
  }
  function safeName() {
    return ((D.name || "design").toLowerCase().replace(/[^a-z0-9]+/g, "-").replace(/^-|-$/g, "") || "design") + "-" + KIND + "-" + D.format;
  }
  function dataUrlToBlob(url, type) {
    var parts = url.split(","), bytes = atob(parts[1]), arr = new Uint8Array(bytes.length);
    for (var i = 0; i < bytes.length; i++) arr[i] = bytes.charCodeAt(i);
    return new Blob([arr], { type: type || "image/png" });
  }
  function dataUrlBytes(url) {
    var bytes = atob(url.split(",")[1]), arr = new Uint8Array(bytes.length);
    for (var i = 0; i < bytes.length; i++) arr[i] = bytes.charCodeAt(i);
    return arr;
  }
  function saveBlob(blob, name) {
    var a = document.createElement("a"), url = URL.createObjectURL(blob);
    a.href = url; a.download = name;
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(url); }, 4000);
  }
  async function download() {
    if (GUEST) { gate("download"); return; }
    canvas.discardActiveObject(); canvas.requestRenderAll();
    var url = await renderPage(canvas.toObject(EXTRA), 1, "png");
    var page = pages ? "-" + (((KINDS.pageNames[KIND] || [])[cur]) || (cur + 1)).toString().toLowerCase() : "";
    saveBlob(dataUrlToBlob(url), safeName() + page + ".png");
  }

  // A print PDF made here in the browser (DEC-038): every page as a 300 dpi JPEG on a page of the paper's size.
  // TrimBox marks where the printer cuts when the design has bleed.
  function buildPdf(images, wPt, hPt, bleedPt) {
    var enc = new TextEncoder(), parts = [], offsets = [], size = 0;
    function push(x) { var b = typeof x === "string" ? enc.encode(x) : x; parts.push(b); size += b.length; }
    function obj(n, body) { offsets[n] = size; push(n + " 0 obj\n"); body(); push("\nendobj\n"); }
    var f = function (v) { return (Math.round(v * 100) / 100).toString(); };
    var count = images.length, kids = [];
    for (var i = 0; i < count; i++) kids.push((3 + i * 3) + " 0 R");
    push("%PDF-1.4\n%\xE2\xE3\xCF\xD3\n");
    obj(1, function () { push("<< /Type /Catalog /Pages 2 0 R >>"); });
    obj(2, function () { push("<< /Type /Pages /Count " + count + " /Kids [" + kids.join(" ") + "] >>"); });
    images.forEach(function (im, i) {
      var page = 3 + i * 3, content = page + 1, image = page + 2;
      var box = "[0 0 " + f(wPt) + " " + f(hPt) + "]";
      var trim = "[" + f(bleedPt) + " " + f(bleedPt) + " " + f(wPt - bleedPt) + " " + f(hPt - bleedPt) + "]";
      obj(page, function () {
        push("<< /Type /Page /Parent 2 0 R /MediaBox " + box + " /BleedBox " + box + " /TrimBox " + trim +
          " /Resources << /XObject << /Im0 " + image + " 0 R >> >> /Contents " + content + " 0 R >>");
      });
      var draw = "q " + f(wPt) + " 0 0 " + f(hPt) + " 0 0 cm /Im0 Do Q";
      obj(content, function () { push("<< /Length " + draw.length + " >>\nstream\n" + draw + "\nendstream"); });
      obj(image, function () {
        push("<< /Type /XObject /Subtype /Image /Width " + im.w + " /Height " + im.h + " /ColorSpace /DeviceRGB /BitsPerComponent 8" +
          " /Filter /DCTDecode /Length " + im.bytes.length + " >>\nstream\n");
        push(im.bytes);
        push("\nendstream");
      });
    });
    var xref = size, total = 3 + count * 3;
    push("xref\n0 " + total + "\n0000000000 65535 f \n");
    for (var n = 1; n < total; n++) push(("0000000000" + offsets[n]).slice(-10) + " 00000 n \n");
    push("trailer\n<< /Size " + total + " /Root 1 0 R >>\nstartxref\n" + xref + "\n%%EOF\n");
    return new Blob(parts, { type: "application/pdf" });
  }
  async function downloadPdf() {
    if (GUEST) { gate("download"); return; }
    var info2 = D.print && D.print[D.format];
    if (!info2) return;
    var btn = $("ds-pdf"); btn.disabled = true; status(t("making-pdf"));
    try {
      canvas.discardActiveObject(); canvas.requestRenderAll();
      var mmW = info2.mm[0], mmH = info2.mm[1], px = Math.round(mmW / 25.4 * 300), mult = px / W;
      var list = allPages(), images = [];
      for (var i = 0; i < list.length; i++) {
        var url = await renderPage(list[i], mult, "jpeg", 0.93);
        images.push({ bytes: dataUrlBytes(url), w: Math.round(W * mult), h: Math.round(H * mult) });
      }
      var pt = 72 / 25.4;
      saveBlob(buildPdf(images, mmW * pt, mmH * pt, info2.bleed * pt), safeName() + ".pdf");
      status(dirty ? t("unsaved") : savedText());
    } catch (e) { status(t("pdf-failed")); }
    btn.disabled = false;
  }
  function firstText(page) {
    var best = null;
    ((page && page.objects) || []).forEach(function (x) {
      if (!/text/i.test(x.type || "") || !(x.text || "").trim()) return;
      var size = (x.fontSize || 0) * (x.scaleY || 1);
      if (!best || size > best.size) best = { size: size, text: x.text };
    });
    return best ? best.text.trim().replace(/\s+/g, " ").slice(0, 80) : "";
  }
  async function saveOnDevice() {
    var list = allPages(), design;
    if (pages) design = { pages: list, info: info };
    else { design = canvas.toObject(EXTRA); if (KIND !== "poster") design.info = info; }
    var thumb = await renderPage(list[0], Math.min(1, 480 / Math.max(W, H)), "jpeg", 0.82);
    var rec = await STORE.saveDesign({ id: localId || undefined, createdAt: localCreated || undefined, projectId: D.projectId, projectName: D.name,
      kind: KIND, format: D.format, width: Math.round(W), height: Math.round(H), pages: list.length, title: firstText(list[0]) || D.name,
      thumb: thumb, design: design, fromServer: posterId || null });
    localId = rec.id; localCreated = rec.createdAt;
    var url = D.urls.editor + "?kind=" + encodeURIComponent(KIND) + "&format=" + encodeURIComponent(D.format) + "&local=" + encodeURIComponent(localId);
    if (window.history && location.pathname + location.search !== url) window.history.replaceState(null, "", url);
  }
  async function save() {
    var btn = $("ds-save");
    if (GUEST) {
      if (onDevice) { try { await saveOnDevice(); markDirty(false); } catch (e) { /* the window still opens */ } }
      gate("save");
      return;
    }
    btn.disabled = true; status(t("saving"));
    if (onDevice) {
      try { await saveOnDevice(); markDirty(false); }
      catch (e) { status(t("failed")); }
      btn.disabled = false;
      return;
    }
    try {
      var fd = new FormData(), design;
      var list = allPages();
      if (pages) design = { pages: list, info: info };
      else { design = canvas.toObject(EXTRA); if (KIND !== "poster") design.info = info; }
      fd.append("kind", KIND);
      fd.append("format", D.format);
      fd.append("width", Math.round(W)); fd.append("height", Math.round(H));
      fd.append("design", JSON.stringify(design));
      fd.append("picture", dataUrlToBlob(await renderPage(list[0], 1, "png")), "poster.png");
      if (posterId) fd.append("poster", posterId);
      if (D.packId) fd.append("pack", D.packId);
      var res = await fetch(D.urls.save, { method: "POST", body: fd, headers: { "X-CSRFToken": csrf() }, credentials: "same-origin" });
      var body = await res.json();
      if (!res.ok) throw new Error(body.error || t("failed"));
      posterId = body.id;
      if (window.history && location.pathname !== body.editUrl) window.history.replaceState(null, "", body.editUrl);
      markDirty(false);
    } catch (e) { status(e.message || t("failed")); }
    btn.disabled = false;
  }

  function bindKeys() {
    document.addEventListener("keydown", function (e) {
      var o = active();
      var typing = /input|textarea|select/i.test((e.target || {}).tagName) || (o && o.isEditing);
      if (typing) return;
      var mod = e.ctrlKey || e.metaKey;
      if (mod && e.key.toLowerCase() === "z") { e.preventDefault(); e.shiftKey ? redo() : undo(); }
      else if (mod && e.key.toLowerCase() === "y") { e.preventDefault(); redo(); }
      else if (mod && e.key.toLowerCase() === "d") { e.preventDefault(); duplicate(); }
      else if (mod && e.key.toLowerCase() === "s") { e.preventDefault(); save(); }
      else if ((e.key === "Delete" || e.key === "Backspace") && o) { e.preventDefault(); removeActive(); }
      else if (o && /^Arrow/.test(e.key)) {
        e.preventDefault();
        var step = e.shiftKey ? 20 : 2;
        if (e.key === "ArrowLeft") o.left -= step; if (e.key === "ArrowRight") o.left += step;
        if (e.key === "ArrowUp") o.top -= step; if (e.key === "ArrowDown") o.top += step;
        o.setCoords(); canvas.requestRenderAll(); recordSoon();
      }
    });
    window.addEventListener("beforeunload", function (e) { if (dirty) { e.preventDefault(); e.returnValue = ""; } });
  }

  // ------------------------------------------------------------------ what the kind templates may use
  function printInfo() { return D.print && D.print[D.format]; }
  function bleedPx() { var p = printInfo(); return p ? p.bleed * W / p.mm[0] : 0; }
  function safePx() { var p = printInfo(); return p ? bleedPx() + 4 * W / p.mm[0] : 64; }
  var kit = {
    fabric: fabric, D: D, W: function () { return W; }, H: function () { return H; },
    colors: { BRAND: BRAND, DEEP: DEEP, INK: INK, MUTED: MUTED, PAPER: PAPER, GOLD: GOLD, WHITE: WHITE },
    mix: mix, deep: deep, lum: lum, initials: initials, text: text, button: button, pill: pill, chip: chip, makeBg: makeBg,
    grad: grad, shadow: shadow, words: words, photoAt: photoAt, logoAt: logoAt, qr: qr, bleed: bleedPx, safe: safePx
  };
  // The printer's cutting line, drawn on screen only.
  function drawGuides(opt) {
    var b = bleedPx();
    if (!b || !opt || opt.ctx !== canvas.contextContainer) return;
    var ctx = opt.ctx, v = canvas.viewportTransform;
    ctx.save();
    ctx.transform(v[0], v[1], v[2], v[3], v[4], v[5]);
    ctx.setLineDash([10 / zoom, 8 / zoom]);
    ctx.lineWidth = 1.5 / zoom;
    ctx.strokeStyle = "rgba(230, 40, 90, 0.9)";
    ctx.strokeRect(b, b, W - 2 * b, H - 2 * b);
    ctx.restore();
  }

  // ------------------------------------------------------------------ start
  async function loadFonts() {
    var jobs = [];
    Object.keys(WEIGHTS).forEach(function (fam) { WEIGHTS[fam].forEach(function (w) { jobs.push(document.fonts.load(w + " 40px '" + fam + "'")); }); });
    try { await Promise.all(jobs); } catch (e) { /* draw with fallback fonts */ }
    if (fabric.cache && fabric.cache.clearFontCache) fabric.cache.clearFontCache();
  }

  async function openFromDevice() {
    onDevice = STORE ? await STORE.available() : false;
    if (!onDevice) return;
    if (D.start.local) {
      var rec = await STORE.getDesign(D.start.local);
      // Just signed up or logged in: the design made as a visitor moves into this business.
      if (rec && D.start.claim && rec.projectId === "guest" && rec.kind === KIND) {
        rec.projectId = D.projectId; rec.projectName = D.name;
        await STORE.saveDesign(rec);
        var theirs = await STORE.listPhotos("guest");
        for (var p = 0; p < theirs.length; p++) { theirs[p].projectId = D.projectId; await STORE.savePhoto(theirs[p]); }
        claimed = true;
      }
      if (rec && String(rec.projectId) === String(D.projectId) && rec.kind === KIND) {
        localId = rec.id; localCreated = rec.createdAt; D.design = rec.design; D.start.askSize = false;
        if (rec.format === "custom") D.sizes.custom = [rec.width, rec.height];
        if (D.sizes[rec.format]) D.format = rec.format;
        var sz = D.sizes[D.format]; W = sz[0]; H = sz[1];
      } else {
        D.start.missing = true;
      }
    }
    var photos = await STORE.listPhotos(D.projectId);
    for (var i = photos.length - 1; i >= 0; i--) {
      (photos[i].logo ? D.logos : D.photos).unshift({ id: photos[i].id, url: photos[i].url, thumb: photos[i].thumb || photos[i].url });
    }
  }
  async function start() {
    $("ds-loading").textContent = t("loading");
    try { await openFromDevice(); } catch (e) { onDevice = false; }
    fabric.Object.prototype.transparentCorners = false;
    fabric.Object.prototype.cornerColor = "#f5a623";
    fabric.Object.prototype.cornerStrokeColor = "#ffffff";
    fabric.Object.prototype.borderColor = "#f5a623";
    fabric.Object.prototype.cornerStyle = "circle";
    fabric.Object.prototype.cornerSize = 14;
    fabric.Object.prototype.touchCornerSize = 30;
    canvas = new fabric.Canvas("ds-canvas", { preserveObjectStacking: true, selectionColor: "rgba(245,166,35,.12)",
      selectionBorderColor: "#f5a623", enableRetinaScaling: true });
    $("ds-format").value = D.format;
    fit();
    await loadFonts();
    KINDS = window.dsKinds ? window.dsKinds(kit) : { templates: {}, defaults: function () { return {}; }, fields: {}, choices: {}, pageNames: {} };
    if (KIND !== "poster" && !KINDS.templates[KIND]) KIND = "poster";
    info = (D.design && D.design.info) || (KIND === "poster" ? {} : KINDS.defaults(KIND));
    if (D.pageLimits) pages = (D.design && Array.isArray(D.design.pages)) ? D.design.pages.slice() : [];
    busy = true;
    if (pages && pages.length) {
      await canvas.loadFromJSON(pages[0]);
      canvas.getObjects().forEach(lockState);
    } else if (!pages && D.design && Array.isArray(D.design.objects)) {
      await canvas.loadFromJSON(D.design);
      canvas.getObjects().forEach(lockState);
    } else if (KIND !== "poster" || kindTemplates().some(function (x) { return x.id === D.start.template; })) {
      var wanted = kindTemplates().find(function (x) { return x.id === D.start.template; });
      lastTemplate = (wanted || kindTemplates()[0]).id;
      var built = await buildPages(lastTemplate);
      if (pages) { pages = built.map(pageJSON); await canvas.loadFromJSON(pages[0]); canvas.getObjects().forEach(lockState); }
      else built[0].forEach(function (o) { canvas.add(o); });
    } else {
      lastTemplate = TEMPLATES[D.start.template] ? D.start.template
        : (D.start.blank ? "blank" : (TEMPLATES[D.start.layout] ? D.start.layout : "spotlight"));
      var items = await TEMPLATES[lastTemplate]();
      items.forEach(function (o) { canvas.add(o); });
    }
    canvas.renderAll();
    busy = false;
    $("ds-loading").textContent = "";
    history = [snapshot()];
    templateMark = lastTemplate ? 1 : 0;
    refreshUndo();
    markDirty(false);
    if (D.start.missing) status(t("not-found"));
    if (claimed) { status(t("saved-device")); emit("ds:claimed"); }
    if (claimed && window.history) window.history.replaceState(null, "", location.href.replace(/([?&])claim=1&?/, "$1").replace(/[?&]$/, ""));

    canvas.on("object:modified", record);
    canvas.on("text:changed", function () { syncProps(); recordSoon(); });
    canvas.on("selection:created", syncProps);
    canvas.on("selection:updated", syncProps);
    canvas.on("selection:cleared", function () { propsVisible(false); });
    canvas.on("object:scaling", function (e) {
      var o = e.target;
      if (isText(o) && o.type.toLowerCase() === "textbox" && (e.transform.corner === "ml" || e.transform.corner === "mr")) return;
    });
    canvas.on("mouse:dblclick", function (e) {
      var o = e.target;
      if (o && o.type && o.type.toLowerCase() === "group" && textOf(o)) { $("p-text").focus(); $("p-text").select(); }
    });

    $("ds-undo").addEventListener("click", undo);
    $("ds-redo").addEventListener("click", redo);
    $("ds-save").addEventListener("click", save);
    $("ds-download").addEventListener("click", download);
    if ($("ds-pdf")) { $("ds-pdf").hidden = !printInfo(); $("ds-pdf").addEventListener("click", downloadPdf); }
    if ($("ds-guide-note")) { $("ds-guide-note").hidden = !bleedPx(); fit(); }
    if ($("ds-details-apply")) $("ds-details-apply").addEventListener("click", applyDetails);
    canvas.on("after:render", drawGuides);
    buildDetails();
    renderPageBar();
    buildTemplateButtons();
    pollPhotos();
    $("ds-format").addEventListener("change", function () { if (this.value === "custom") askSize(); else changeFormat(this.value); });
    bindSizeDialog();
    window.addEventListener("resize", (function () { var tm; return function () { clearTimeout(tm); tm = setTimeout(fit, 120); }; })());
    bindProps();
    bindPanels();
    bindKeys();
    openTab(KIND !== "poster" && !D.design ? "details" : "designs");
    if (D.start.askSize) setTimeout(askSize, 300);
    if (phone() && KIND !== "poster" && !D.design) sheet(true);
    $("ds-sheet-close").addEventListener("click", function () { sheet(false); });
    canvas.on("mouse:up", function () { if (fitLater) { fitLater = false; refit(); } });
    window.dsStudio = { canvas: canvas, guest: GUEST,
      // For the sign-up window: keep the design on this device now and say where it can be opened again.
      keep: async function () {
        if (!onDevice) return null;
        await saveOnDevice(); markDirty(false);
        return { local: localId, kind: KIND, format: D.format, thumb: await renderPage(allPages()[0], Math.min(1, 360 / Math.max(W, H)), "jpeg", 0.85) };
      },
      thumb: function () { return renderPage(allPages()[0], Math.min(1, 360 / Math.max(W, H)), "jpeg", 0.85); },
      setInfo: function (o) { Object.assign(info, o || {}); return true; },
      renderTemplate: function (id, width) {
        window.dsThumb = null;
        buildPages(id).then(function (built) { return renderPage(pageJSON(built[0]), width / W, "png"); })
          .then(function (url) { window.dsThumb = url; }, function (e) { window.dsThumb = "error:" + e; });
        return true;
      }, select: function (name) { var o = canvas.getObjects().find(function (x) { return x.name === name; }); if (o) { canvas.setActiveObject(o); syncProps(); canvas.requestRenderAll(); } return !!o; } };
    emit("ds:ready");
  }

  if (fabric) start(); else window.addEventListener("load", function () { fabric = window.fabric; if (fabric) start(); });
})();
