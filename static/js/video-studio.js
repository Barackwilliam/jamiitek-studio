/* Video studio (DEC-036). Every scene is edited here and the video is made on this device: frames are
   drawn on a canvas and recorded with MediaRecorder, so a 20-second video takes about 20 seconds. */
(function () {
  "use strict";

  var root = document.getElementById("vs");
  var dataEl = document.getElementById("vs-data");
  if (!root || !dataEl) return;
  var D = JSON.parse(dataEl.textContent);
  var $ = function (id) { return document.getElementById(id); };
  var t = function (key) { return root.getAttribute("data-" + key) || ""; };
  var INK = "#0b1730", GOLD = "#f5a623", WHITE = "#ffffff";
  var FADE = 0.45, END = 3;
  var SIZES = { portrait: [1080, 1920], square: [1080, 1080], landscape: [1920, 1080] };

  // ------------------------------------------------------------------ colours
  function rgb(h) { h = (h || "").replace("#", ""); return h.length === 6 ? [0, 2, 4].map(function (i) { return parseInt(h.substr(i, 2), 16); }) : [27, 76, 140]; }
  function hex(c) { return "#" + c.map(function (v) { return ("0" + Math.round(v).toString(16)).slice(-2); }).join(""); }
  function mix(a, b, k) { var x = rgb(a), y = rgb(b); return hex(x.map(function (v, i) { return v + (y[i] - v) * k; })); }
  function lum(h) { return rgb(h).map(function (c) { c /= 255; return c <= 0.03928 ? c / 12.92 : Math.pow((c + 0.055) / 1.055, 2.4); }).reduce(function (s, c, i) { return s + c * [0.2126, 0.7152, 0.0722][i]; }, 0); }
  function deep(h) { var c = h; for (var i = 0; i < 12 && lum(c) >= 0.045; i++) c = mix(c, "#060c1c", 0.22); return c; }
  function rgba(h, a) { var c = rgb(h); return "rgba(" + c[0] + "," + c[1] + "," + c[2] + "," + a + ")"; }
  function initials(name) {
    var s = (name || "").split(/\s+/).filter(function (w) { return w && /\w/.test(w[0]); }).map(function (w) { return w[0]; });
    return (s.slice(0, 2).join("") || "JT").toUpperCase();
  }

  // ------------------------------------------------------------------ the plan (timeline)
  var brand0 = /^#[0-9a-f]{6}$/i.test(D.brand || "") ? D.brand.toLowerCase() : "#1b4c8c";
  function newScene(s) {
    s = s || {};
    return { duration: +s.duration || 4, text: s.text || "", caption: s.caption || "", photo: s.photo || "",
      motion: s.motion || "zoom-in", anim: s.anim || "rise", place: s.place || "bottom", font: s.font || "Sora",
      color: s.color || WHITE, panel: s.panel || deep(brand0) };
  }
  var P = D.design && Array.isArray(D.design.scenes) ? D.design : {
    aspect: D.start.aspect || "portrait", quality: "720", brand: brand0, bars: true, chip: true,
    scenes: D.start.scenes.map(function (s, i) {
      return newScene(Object.assign({}, s, { motion: ["zoom-in", "pan-left", "zoom-out", "pan-right"][i % 4], anim: i === 0 ? "pop" : "rise" }));
    }),
    endCard: { on: true, cta: D.start.cta || "" }, music: { id: null }
  };
  P.scenes = P.scenes.map(newScene);
  P.endCard = P.endCard || { on: true, cta: "" };
  P.music = P.music || { id: null };
  var current = 0; // selected scene; -1 = end card

  function total() { return P.scenes.reduce(function (s, x) { return s + x.duration; }, 0) + (P.endCard.on ? END : 0); }
  function timeline() {
    var out = [], at = 0;
    P.scenes.forEach(function (s, i) { out.push({ i: i, start: at, end: at + s.duration, scene: s }); at += s.duration; });
    if (P.endCard.on) out.push({ i: -1, start: at, end: at + END, scene: null });
    return out;
  }

  // ------------------------------------------------------------------ pictures
  var images = {};
  function img(url) {
    if (!url) return null;
    if (images[url]) return images[url].complete && images[url].naturalWidth ? images[url] : null;
    var im = new Image();
    im.onload = function () { draw(playhead); renderList(); };
    im.src = url;
    images[url] = im;
    return null;
  }
  var logoImg = null;
  if (D.logo) { logoImg = new Image(); logoImg.src = D.logo; }

  // ------------------------------------------------------------------ drawing
  var canvas = $("vs-canvas"), ctx = canvas.getContext("2d");
  var W = 1080, H = 1920, U = 1;
  function setSize(w, h) { canvas.width = w; canvas.height = h; W = w; H = h; U = Math.min(w, h) / 1080; }
  function previewSize() {
    var s = SIZES[P.aspect];
    var k = 960 / Math.max(s[0], s[1]);
    setSize(Math.round(s[0] * k / 2) * 2, Math.round(s[1] * k / 2) * 2);
    fitPreview();
  }
  function fitPreview() {
    var box = $("vs-preview-box");
    var stage = box.parentElement;
    var top = stage.getBoundingClientRect().top + window.scrollY;
    var maxH = Math.max(240, window.innerHeight - top - 110), maxW = Math.max(200, stage.clientWidth - 32);
    if (window.innerWidth <= 760) maxH = window.innerHeight * 0.55;
    var k = Math.min(maxW / W, maxH / H);
    canvas.style.width = Math.round(W * k) + "px";
    canvas.style.height = Math.round(H * k) + "px";
  }
  function ease(x) { x = Math.max(0, Math.min(1, x)); return 1 - Math.pow(1 - x, 3); }
  function rr(x, y, w, h, r) {
    ctx.beginPath(); ctx.moveTo(x + r, y); ctx.arcTo(x + w, y, x + w, y + h, r); ctx.arcTo(x + w, y + h, x, y + h, r);
    ctx.arcTo(x, y + h, x, y, r); ctx.arcTo(x, y, x + w, y, r); ctx.closePath();
  }
  function wrap(text, font, maxW, maxLines) {
    ctx.font = font;
    var words = (text || "").split(/\s+/).filter(Boolean), lines = [], line = "";
    words.forEach(function (w) {
      var test = line ? line + " " + w : w;
      if (ctx.measureText(test).width <= maxW || !line) line = test; else { lines.push(line); line = w; }
    });
    if (line) lines.push(line);
    return lines.slice(0, maxLines);
  }
  function fitText(text, family, weight, maxW, start, min, maxLines) {
    var size = start;
    while (size > min) {
      var font = weight + " " + size + "px '" + family + "'";
      var lines = wrap(text, font, maxW, maxLines + 1);
      if (lines.length <= maxLines) return { font: font, size: size, lines: lines };
      size -= 4;
    }
    var f = weight + " " + min + "px '" + family + "'";
    return { font: f, size: min, lines: wrap(text, f, maxW, maxLines) };
  }
  function weightFor(family) { return { "Sora": 800, "Poppins": 800, "Montserrat": 800, "Playfair Display": 900, "Oswald": 700, "Bebas Neue": 400, "Pacifico": 400 }[family] || 700; }

  function drawPhoto(scene, k) {
    var im = img(scene.photo);
    var dark = deep(P.brand);
    if (!im) {
      var g = ctx.createLinearGradient(0, 0, 0, H);
      g.addColorStop(0, mix(P.brand, WHITE, 0.2)); g.addColorStop(1, dark);
      ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
      ctx.fillStyle = "rgba(255,255,255,.12)";
      ctx.beginPath(); ctx.arc(W * 0.85, H * 0.15, Math.min(W, H) * 0.45, 0, Math.PI * 2); ctx.fill();
      return;
    }
    var s = Math.max(W / im.naturalWidth, H / im.naturalHeight);
    var zoom = 1, dx = 0;
    if (scene.motion === "zoom-in") zoom = 1.04 + 0.12 * k;
    if (scene.motion === "zoom-out") zoom = 1.16 - 0.12 * k;
    if (scene.motion === "pan-left" || scene.motion === "pan-right") { zoom = 1.14; dx = (scene.motion === "pan-left" ? 1 : -1) * (k - 0.5) * W * 0.1; }
    var w = im.naturalWidth * s * zoom, h = im.naturalHeight * s * zoom;
    ctx.drawImage(im, (W - w) / 2 - dx, (H - h) * 0.45, w, h);
  }

  function drawScene(scene, lt, index) {
    var k = lt / scene.duration;
    drawPhoto(scene, k);
    var dark = deep(P.brand);
    var g = ctx.createLinearGradient(0, 0, 0, H);
    if (scene.place === "top") { g.addColorStop(0, rgba(dark, 0.85)); g.addColorStop(0.55, rgba(dark, 0)); }
    else if (scene.place === "center") { g.addColorStop(0, rgba(dark, 0.25)); g.addColorStop(0.5, rgba(dark, 0.55)); g.addColorStop(1, rgba(dark, 0.25)); }
    else { g.addColorStop(0, "rgba(0,0,0,.35)"); g.addColorStop(0.35, rgba(dark, 0)); g.addColorStop(0.6, rgba(dark, 0.15)); g.addColorStop(1, rgba(dark, 0.92)); }
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);

    var m = 70 * U, maxW = W - 2 * m;
    var head = fitText(scene.text, scene.font, weightFor(scene.font), maxW, (P.aspect === "landscape" ? 96 : 110) * U, 44 * U, 3);
    var cap = scene.caption ? fitText(scene.caption, "Inter", 600, maxW, 38 * U, 26 * U, 3) : null;
    var lineH = head.size * 1.08, capH = cap ? cap.size * 1.35 : 0;
    var blockH = 30 * U + head.lines.length * lineH + (cap ? 24 * U + cap.lines.length * capH : 0);
    var y = scene.place === "top" ? (P.bars ? 230 : 150) * U : scene.place === "center" ? (H - blockH) / 2 : H - m - blockH - 30 * U;

    // Text entrance.
    var a = ease(lt / 0.6), rise = 0, scale = 1, shown = 1;
    if (scene.anim === "rise") rise = (1 - a) * 60 * U;
    if (scene.anim === "pop") { scale = 0.85 + 0.15 * ease(lt / 0.35); a = ease(lt / 0.3); }
    if (scene.anim === "type") { shown = Math.min(1, lt / Math.max(0.8, scene.duration * 0.5)); a = 1; }
    ctx.save();
    ctx.globalAlpha *= a;
    ctx.translate(m, y + rise);
    if (scale !== 1) { ctx.translate(maxW / 2, blockH / 2); ctx.scale(scale, scale); ctx.translate(-maxW / 2, -blockH / 2); }
    // Panel behind the words, for contrast on any photo.
    ctx.fillStyle = rgba(scene.panel, 0.55);
    rr(-28 * U, -28 * U, maxW + 56 * U, blockH + 40 * U, 34 * U); ctx.fill();
    ctx.fillStyle = GOLD; rr(0, 0, 88 * U, 10 * U, 5 * U); ctx.fill();
    ctx.fillStyle = scene.color; ctx.font = head.font; ctx.textBaseline = "top";
    var yy = 30 * U, budget = Math.round((scene.text || "").length * shown);
    head.lines.forEach(function (line) {
      var part = scene.anim === "type" ? line.slice(0, Math.max(0, budget)) : line;
      budget -= line.length + 1;
      ctx.fillText(part, 0, yy); yy += lineH;
    });
    if (cap) {
      yy += 24 * U; ctx.font = cap.font; ctx.fillStyle = mix(scene.color, P.brand, 0.2);
      var capAlpha = ease((lt - 0.35) / 0.6);
      ctx.globalAlpha *= capAlpha;
      cap.lines.forEach(function (line) { ctx.fillText(line, 0, yy); yy += capH; });
    }
    ctx.restore();
  }

  function drawEnd(lt) {
    var dark = deep(P.brand);
    var g = ctx.createLinearGradient(0, 0, W, H);
    g.addColorStop(0, mix(dark, P.brand, 0.5)); g.addColorStop(1, dark);
    ctx.fillStyle = g; ctx.fillRect(0, 0, W, H);
    ctx.fillStyle = "rgba(255,255,255,.07)";
    for (var y = 30 * U; y < H; y += 54 * U) for (var x = 30 * U; x < W; x += 54 * U) { ctx.beginPath(); ctx.arc(x, y, 2.4 * U, 0, Math.PI * 2); ctx.fill(); }
    var a = ease(lt / 0.5), r = 120 * U * (0.8 + 0.2 * a), cx = W / 2, cy = H * 0.4;
    ctx.save(); ctx.globalAlpha *= a;
    ctx.fillStyle = WHITE; ctx.beginPath(); ctx.arc(cx, cy, r, 0, Math.PI * 2); ctx.fill();
    if (logoImg && logoImg.complete && logoImg.naturalWidth) {
      var s = Math.min(r * 1.3 / logoImg.naturalWidth, r * 1.3 / logoImg.naturalHeight);
      ctx.drawImage(logoImg, cx - logoImg.naturalWidth * s / 2, cy - logoImg.naturalHeight * s / 2, logoImg.naturalWidth * s, logoImg.naturalHeight * s);
    } else {
      ctx.fillStyle = INK; ctx.font = "800 " + (r * 0.8) + "px 'Sora'"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(initials(D.name), cx, cy + r * 0.04);
    }
    ctx.textAlign = "center"; ctx.textBaseline = "top"; ctx.fillStyle = WHITE;
    var name = fitText(D.name, "Sora", 800, W - 140 * U, 76 * U, 40 * U, 2);
    ctx.font = name.font;
    var yy = cy + r + 50 * U;
    name.lines.forEach(function (l) { ctx.fillText(l, cx, yy); yy += name.size * 1.1; });
    if (P.endCard.cta) {
      var b = ease((lt - 0.4) / 0.5);
      ctx.globalAlpha = a * b;
      ctx.font = "700 " + (44 * U) + "px 'Sora'";
      var tw = Math.min(W - 160 * U, ctx.measureText(P.endCard.cta).width), ph = 104 * U, pw = tw + 110 * U;
      var py = yy + 40 * U + (1 - b) * 30 * U;
      ctx.fillStyle = GOLD; rr(cx - pw / 2, py, pw, ph, ph / 2); ctx.fill();
      ctx.fillStyle = INK; ctx.textBaseline = "middle"; ctx.fillText(P.endCard.cta, cx, py + ph / 2, W - 200 * U);
    }
    ctx.restore();
  }

  function drawChrome(time) {
    var items = timeline();
    if (P.bars) {
      var gap = 10 * U, m = 40 * U, n = items.length, bw = (W - 2 * m - gap * (n - 1)) / n;
      items.forEach(function (it, i) {
        var x = m + i * (bw + gap), f = Math.max(0, Math.min(1, (time - it.start) / (it.end - it.start)));
        ctx.fillStyle = "rgba(255,255,255,.35)"; rr(x, 34 * U, bw, 8 * U, 4 * U); ctx.fill();
        if (f > 0) { ctx.fillStyle = WHITE; rr(x, 34 * U, Math.max(8 * U, bw * f), 8 * U, 4 * U); ctx.fill(); }
      });
    }
    var cur = items.find(function (it) { return time >= it.start && time < it.end; });
    if (P.chip && !(cur && cur.i === -1)) {
      var h = 70 * U, x0 = 40 * U, y0 = (P.bars ? 70 : 40) * U;
      ctx.fillStyle = GOLD; ctx.beginPath(); ctx.arc(x0 + h / 2, y0 + h / 2, h / 2, 0, Math.PI * 2); ctx.fill();
      ctx.fillStyle = INK; ctx.font = "800 " + (h * 0.4) + "px 'Sora'"; ctx.textAlign = "center"; ctx.textBaseline = "middle";
      ctx.fillText(initials(D.name), x0 + h / 2, y0 + h / 2 + 1);
      ctx.textAlign = "left"; ctx.fillStyle = WHITE; ctx.font = "600 " + (h * 0.42) + "px 'Inter'";
      ctx.shadowColor = "rgba(0,0,0,.45)"; ctx.shadowBlur = 8 * U;
      ctx.fillText(D.name, x0 + h * 1.25, y0 + h / 2 + 1, W * 0.7);
      ctx.shadowBlur = 0;
    }
  }

  function drawAt(time) {
    var items = timeline();
    ctx.save();
    ctx.fillStyle = "#000"; ctx.fillRect(0, 0, W, H);
    var idx = items.findIndex(function (it) { return time < it.end; });
    if (idx < 0) idx = items.length - 1;
    var it = items[idx];
    var lt = Math.max(0, time - it.start);
    if (it.i === -1) drawEnd(lt); else drawScene(it.scene, lt, it.i);
    // Crossfade into the next scene.
    var next = items[idx + 1];
    if (next && time > it.end - FADE) {
      ctx.globalAlpha = (time - (it.end - FADE)) / FADE;
      var nlt = Math.max(0, time - next.start);
      if (next.i === -1) drawEnd(nlt); else drawScene(next.scene, nlt, next.i);
      ctx.globalAlpha = 1;
    }
    drawChrome(time);
    ctx.restore();
  }
  var playhead = 0;
  function draw(time) { playhead = time; drawAt(time); updateClock(); }

  // ------------------------------------------------------------------ music
  var audioCtx = null, musicBuffer = null, musicNode = null, musicGain = null, recordDest = null;
  function ac() { if (!audioCtx) { var A = window.AudioContext || window.webkitAudioContext; audioCtx = A ? new A() : null; } return audioCtx; }
  async function loadMusic() {
    musicBuffer = null;
    var item = D.music.find(function (m) { return String(m.id) === String(P.music.id); });
    if (!item || !ac()) return;
    try {
      var res = await fetch(item.url, { credentials: "same-origin" });
      var buf = await res.arrayBuffer();
      musicBuffer = await new Promise(function (ok, bad) { audioCtx.decodeAudioData(buf, ok, bad); });
    } catch (e) { musicBuffer = null; }
  }
  function startMusic(offset, toRecorder) {
    stopMusic();
    if (!musicBuffer || !ac()) return;
    if (audioCtx.state === "suspended") audioCtx.resume();
    musicNode = audioCtx.createBufferSource(); musicNode.buffer = musicBuffer; musicNode.loop = true;
    musicGain = audioCtx.createGain();
    var now = audioCtx.currentTime, end = total();
    musicGain.gain.setValueAtTime(offset < 0.8 ? 0 : 0.9, now);
    musicGain.gain.linearRampToValueAtTime(0.9, now + Math.max(0.01, 0.8 - offset));
    var fadeAt = now + Math.max(0, end - 1.5 - offset);
    musicGain.gain.setValueAtTime(0.9, fadeAt); musicGain.gain.linearRampToValueAtTime(0, fadeAt + 1.5);
    musicNode.connect(musicGain);
    musicGain.connect(audioCtx.destination);
    if (toRecorder && recordDest) musicGain.connect(recordDest);
    musicNode.start(now, offset % musicBuffer.duration);
  }
  function stopMusic() { if (musicNode) { try { musicNode.stop(); } catch (e) { /* already stopped */ } musicNode.disconnect(); musicNode = null; } }

  // ------------------------------------------------------------------ playback
  var playing = false, playStart = 0, playFrom = 0, raf = 0;
  function play() {
    if (playing) return pause();
    playing = true; $("vs-play").classList.add("is-on");
    if (playhead >= total() - 0.05) playhead = 0;
    playFrom = playhead; playStart = performance.now();
    startMusic(playFrom, false);
    loop();
  }
  function loop() {
    if (!playing) return;
    var time = playFrom + (performance.now() - playStart) / 1000;
    if (time >= total()) { draw(total() - 0.001); pause(); return; }
    draw(time);
    raf = requestAnimationFrame(loop);
  }
  function pause() { playing = false; cancelAnimationFrame(raf); stopMusic(); $("vs-play").classList.remove("is-on"); }
  function fmt(s) { s = Math.max(0, s); return Math.floor(s / 60) + ":" + ("0" + Math.floor(s % 60)).slice(-2); }
  function updateClock() {
    $("vs-time").textContent = fmt(playhead) + " / " + fmt(total());
    if (!seeking) $("vs-seek").value = Math.round(playhead / total() * 1000);
  }
  var seeking = false;

  // ------------------------------------------------------------------ scene list and properties
  function photoThumb(url) { var p = D.photos.find(function (x) { return x.url === url; }); return p ? p.thumb : ""; }
  function renderList() {
    var list = $("vs-list");
    list.textContent = "";
    P.scenes.forEach(function (s, i) { list.appendChild(item(i, t("scene") + " " + (i + 1), s.text || "—", s.photo)); });
    if (P.endCard.on) list.appendChild(item(-1, t("end"), P.endCard.cta || D.name, ""));
    $("vs-total").textContent = fmt(total());
  }
  function item(i, title, sub, photo) {
    var li = document.createElement("li");
    var b = document.createElement("button");
    b.type = "button"; b.className = "vs-item" + (i === current ? " is-on" : "");
    var thumb = photoThumb(photo);
    if (thumb) { var im = document.createElement("img"); im.className = "vs-thumb"; im.src = thumb; im.alt = ""; im.width = 52; im.height = 52; b.appendChild(im); }
    else { var ph = document.createElement("span"); ph.className = "vs-thumb"; b.appendChild(ph); }
    var tx = document.createElement("span");
    var bb = document.createElement("b"); bb.textContent = title;
    var sm = document.createElement("small"); sm.textContent = sub;
    tx.appendChild(bb); tx.appendChild(sm); b.appendChild(tx);
    b.addEventListener("click", function () { select(i); });
    li.appendChild(b);
    return li;
  }
  function startOf(i) { var it = timeline().find(function (x) { return x.i === i; }); return it ? it.start : 0; }
  function select(i) {
    current = i; pause();
    $("vs-scene-props").hidden = i === -1;
    $("vs-end-props").hidden = i !== -1;
    if (i >= 0) fillScene(); else { $("e-cta").value = P.endCard.cta; $("e-on").checked = P.endCard.on; }
    renderList();
    draw(startOf(i) + (i === -1 ? 1.2 : Math.min(1.2, P.scenes[i].duration * 0.6)));
  }
  function fillScene() {
    var s = P.scenes[current]; if (!s) return;
    $("vs-scene-title").textContent = t("scene") + " " + (current + 1);
    $("s-text").value = s.text; $("s-caption").value = s.caption; $("s-duration").value = s.duration;
    $("s-dur-label").textContent = s.duration + " s";
    $("s-motion").value = s.motion; $("s-anim").value = s.anim; $("s-place").value = s.place; $("s-font").value = s.font;
    $("s-color").value = s.color; $("s-panel").value = s.panel;
    var box = $("s-photos");
    box.textContent = "";
    var none = document.createElement("button"); none.type = "button"; none.textContent = "—"; if (!s.photo) none.className = "is-on";
    none.addEventListener("click", function () { s.photo = ""; changed(); fillScene(); });
    box.appendChild(none);
    D.photos.forEach(function (p) {
      var b = document.createElement("button"); b.type = "button"; if (p.url === s.photo) b.className = "is-on";
      var im = document.createElement("img"); im.src = p.thumb; im.alt = ""; im.loading = "lazy"; im.width = 80; im.height = 80;
      b.appendChild(im);
      b.addEventListener("click", function () { s.photo = p.url; img(p.url); changed(); fillScene(); });
      box.appendChild(b);
    });
  }
  var dirty = false, lastBlob = null, lastExt = "mp4", videoId = D.videoId;
  function changed() {
    dirty = true; lastBlob = null; $("vs-save").disabled = true; $("vs-result").hidden = true;
    $("vs-status").textContent = t("unsaved");
    renderList(); draw(playing ? playhead : (current >= 0 ? startOf(current) + Math.min(1.2, (P.scenes[current] || {}).duration * 0.6 || 1) : startOf(-1) + 1.2));
  }
  function bindScene() {
    function on(id, prop, number) {
      $(id).addEventListener("input", function () {
        var s = P.scenes[current]; if (!s) return;
        s[prop] = number ? +this.value : this.value;
        if (prop === "duration") $("s-dur-label").textContent = s.duration + " s";
        changed();
      });
    }
    on("s-text", "text"); on("s-caption", "caption"); on("s-duration", "duration", true);
    on("s-motion", "motion"); on("s-anim", "anim"); on("s-place", "place"); on("s-font", "font");
    on("s-color", "color"); on("s-panel", "panel");
    ["s-motion", "s-anim", "s-place", "s-font"].forEach(function (id) { $(id).addEventListener("change", function () { $(id).dispatchEvent(new Event("input")); }); });
    $("s-up").addEventListener("click", function () {
      if (current <= 0) return;
      var s = P.scenes.splice(current, 1)[0]; P.scenes.splice(current - 1, 0, s); current -= 1; changed(); fillScene();
    });
    $("s-dup").addEventListener("click", function () {
      var s = P.scenes[current]; if (!s || P.scenes.length >= 20) return;
      P.scenes.splice(current + 1, 0, newScene(JSON.parse(JSON.stringify(s)))); current += 1; changed(); fillScene();
    });
    $("s-del").addEventListener("click", function () {
      if (P.scenes.length <= 1) return;
      P.scenes.splice(current, 1); current = Math.min(current, P.scenes.length - 1); changed(); fillScene();
    });
    $("vs-add").addEventListener("click", function () {
      if (P.scenes.length >= 20) return;
      var last = P.scenes[P.scenes.length - 1] || {};
      P.scenes.push(newScene({ text: "", photo: D.photos.length ? D.photos[P.scenes.length % D.photos.length].url : "", font: last.font, panel: last.panel }));
      current = P.scenes.length - 1; select(current); changed(); $("s-text").focus();
    });
    $("e-cta").addEventListener("input", function () { P.endCard.cta = this.value; changed(); });
    $("e-on").addEventListener("change", function () { P.endCard.on = this.checked; if (!this.checked) current = 0; select(this.checked ? -1 : 0); changed(); });
    var music = $("v-music");
    D.music.forEach(function (m) { var o = document.createElement("option"); o.value = m.id; o.textContent = m.name; music.appendChild(o); });
    music.value = P.music.id == null ? "" : String(P.music.id);
    music.addEventListener("change", async function () { P.music.id = this.value ? +this.value : null; await loadMusic(); changed(); });
    $("v-brand").value = P.brand;
    $("v-brand").addEventListener("input", function () { P.brand = this.value; changed(); });
    $("v-bars").checked = !!P.bars; $("v-bars").addEventListener("change", function () { P.bars = this.checked; changed(); });
    $("v-chip").checked = !!P.chip; $("v-chip").addEventListener("change", function () { P.chip = this.checked; changed(); });
    $("vs-aspect").value = P.aspect;
    $("vs-aspect").addEventListener("change", function () { P.aspect = this.value; previewSize(); changed(); });
    $("vs-quality").value = P.quality || "720";
    $("vs-quality").addEventListener("change", function () { P.quality = this.value; changed(); });
    var up = $("vs-upload");
    up.querySelector("input[type=file]").addEventListener("change", function () { uploadPhoto(up, this); });
  }
  function csrf() { var m = document.cookie.match(/(?:^|;\s*)csrftoken=([^;]+)/); return m ? decodeURIComponent(m[1]) : ""; }
  async function uploadPhoto(form, input) {
    var err = $("vs-upload-error"); err.hidden = true;
    if (!input.files.length) return;
    var fd = new FormData(); fd.append("image", input.files[0]);
    if (form.querySelector("[name=rights]").checked) fd.append("rights", "on");
    try {
      var res = await fetch(D.urls.upload, { method: "POST", body: fd, headers: { "X-CSRFToken": csrf() }, credentials: "same-origin" });
      var body = await res.json();
      if (!res.ok) throw new Error(body.error || "Upload failed");
      D.photos.unshift({ id: body.id, url: body.url, thumb: body.thumb });
      if (P.scenes[current]) P.scenes[current].photo = body.url;
      img(body.url); input.value = ""; changed(); fillScene();
    } catch (e) { err.textContent = e.message; err.hidden = false; input.value = ""; }
  }

  // ------------------------------------------------------------------ making the video
  function pickType() {
    var types = ["video/mp4;codecs=avc1.42E01E,mp4a.40.2", "video/mp4;codecs=avc1", "video/mp4",
      "video/webm;codecs=vp9,opus", "video/webm;codecs=vp8,opus", "video/webm"];
    if (!window.MediaRecorder) return "";
    return types.find(function (x) { return MediaRecorder.isTypeSupported(x); }) || "";
  }
  async function make() {
    var type = pickType();
    if (!type || !canvas.captureStream) { $("vs-status").textContent = t("nosupport"); return; }
    pause();
    var btn = $("vs-make"); btn.disabled = true; $("vs-save").disabled = true;
    $("vs-status").textContent = t("making");
    var s = SIZES[P.aspect], hd = P.quality === "1080";
    var k = hd ? 1 : (P.aspect === "landscape" ? 1280 / 1920 : 720 / 1080);
    var wasW = W, wasH = H;
    setSize(Math.round(s[0] * k), Math.round(s[1] * k));
    fitPreview();
    var stream = canvas.captureStream(30);
    if (musicBuffer && ac()) {
      recordDest = audioCtx.createMediaStreamDestination();
      recordDest.stream.getAudioTracks().forEach(function (tr) { stream.addTrack(tr); });
    }
    var chunks = [];
    var rec = new MediaRecorder(stream, { mimeType: type, videoBitsPerSecond: hd ? 8000000 : 4500000 });
    rec.ondataavailable = function (e) { if (e.data && e.data.size) chunks.push(e.data); };
    var done = new Promise(function (ok) { rec.onstop = ok; });
    draw(0);
    rec.start(250);
    startMusic(0, true);
    var start = performance.now(), end = total();
    await new Promise(function (ok) {
      (function frame() {
        var time = (performance.now() - start) / 1000;
        if (time >= end) { draw(end - 0.001); ok(); return; }
        draw(time);
        requestAnimationFrame(frame);
      })();
    });
    await new Promise(function (ok) { setTimeout(ok, 200); });
    rec.stop(); stopMusic();
    await done;
    stream.getTracks().forEach(function (tr) { tr.stop(); });
    recordDest = null;
    lastExt = type.indexOf("mp4") >= 0 ? "mp4" : "webm";
    lastBlob = new Blob(chunks, { type: type.split(";")[0] });
    var url = URL.createObjectURL(lastBlob);
    var v = $("vs-video"); v.src = url;
    $("vs-download").href = url; $("vs-download").download = (D.name || "video").toLowerCase().replace(/[^a-z0-9]+/g, "-") + "." + lastExt;
    $("vs-result").hidden = false;
    setSize(wasW, wasH); previewSize(); draw(0);
    $("vs-result").scrollIntoView({ block: "nearest", behavior: "smooth" });
    btn.disabled = false; $("vs-save").disabled = false;
    $("vs-status").textContent = t("ready");
  }
  async function save() {
    if (!lastBlob) return;
    var btn = $("vs-save"); btn.disabled = true; $("vs-status").textContent = t("saving");
    try {
      var res = await fetch(D.urls.save, { method: "POST", body: buildForm(), headers: { "X-CSRFToken": csrf() }, credentials: "same-origin" });
      var body = await res.json();
      if (!res.ok) throw new Error(body.error || t("failed"));
      videoId = body.id; dirty = false;
      if (location.pathname !== body.editUrl) history.replaceState(null, "", body.editUrl);
      $("vs-status").textContent = t("saved");
    } catch (e) { $("vs-status").textContent = e.message || t("failed"); btn.disabled = false; }
  }
  function buildForm() {
    var fd = new FormData();
    fd.append("aspect", P.aspect);
    fd.append("design", JSON.stringify(P));
    fd.append("video", lastBlob, "video." + lastExt);
    if (videoId) fd.append("video_pk", videoId);
    if (D.packId) fd.append("pack", D.packId);
    return fd;
  }

  // ------------------------------------------------------------------ start
  async function start() {
    previewSize();
    var fonts = ["800 40px 'Sora'", "600 40px 'Inter'", "800 40px 'Poppins'", "800 40px 'Montserrat'", "400 40px 'Bebas Neue'",
      "900 40px 'Playfair Display'", "700 40px 'Oswald'", "400 40px 'Pacifico'"];
    try { await Promise.all(fonts.map(function (f) { return document.fonts.load(f); })); } catch (e) { /* fallback fonts */ }
    P.scenes.forEach(function (s) { img(s.photo); });
    await loadMusic();
    bindScene();
    select(0);
    $("vs-play").addEventListener("click", play);
    $("vs-make").addEventListener("click", make);
    $("vs-save").addEventListener("click", save);
    var seek = $("vs-seek");
    seek.addEventListener("input", function () { seeking = true; pause(); draw(+this.value / 1000 * total()); });
    seek.addEventListener("change", function () { seeking = false; });
    window.addEventListener("resize", fitPreview);
    window.addEventListener("beforeunload", function (e) { if (dirty || (lastBlob && !videoId)) { e.preventDefault(); e.returnValue = ""; } });
    window.vsStudio = { plan: P, draw: draw, total: total };
  }
  start();
})();
