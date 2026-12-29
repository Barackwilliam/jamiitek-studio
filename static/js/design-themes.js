/* Phase 1 template library (DEC-041): 60 original JamiiTek templates in Kiswahili, made only of shapes, text and the
   business's own photos, so they cost nothing to serve and adapt to any size the person picks.
   design-kinds.js calls window.dsThemes(kit, h) and adds what it returns to its own lists. Every template returns
   a list of pages, and each page is a list of Fabric objects. Words in [brackets] are examples to change. */
(function () {
  "use strict";

  window.dsThemes = function (kit, h) {
    var fabric = kit.fabric, C = kit.colors, mix = kit.mix, text = kit.text, button = kit.button;
    var rect = h.rect, circle = h.circle, line = h.line, fit = h.fit, lines = h.lines, check = h.check;

    // ---------------------------------------------------------------- sizes and words
    function S() {
      var W = kit.W(), H = kit.H();
      return { W: W, H: H, u: Math.min(W, H) / 1080, wide: W > H * 1.2, tall: H > W * 1.45 };
    }
    function words() { return kit.words(); }
    function bizName() { return (kit.D.biz && kit.D.biz.name) || kit.D.name || "[Jina la biashara]"; }
    function phone() { var p = ((kit.D.biz && kit.D.biz.phones) || [])[0]; return p || "[0700 000 000]"; }
    function year() { return String(new Date().getFullYear() + (new Date().getMonth() === 11 ? 1 : 0)); }

    // ---------------------------------------------------------------- building blocks
    function diag(c1, c2, w, hh) {
      return new fabric.Gradient({ type: "linear", coords: { x1: 0, y1: 0, x2: w, y2: hh },
        colorStops: [{ offset: 0, color: c1 }, { offset: 1, color: c2 }] });
    }
    function radial(c1, c2, r) {
      return new fabric.Gradient({ type: "radial", coords: { x1: r, y1: r, r1: 0, x2: r, y2: r, r2: r },
        colorStops: [{ offset: 0, color: c1 }, { offset: 1, color: c2 }] });
    }
    function glow(cx, cy, r, color, alpha) {
      return circle({ left: cx - r, top: cy - r, radius: r, fill: radial(color, "rgba(0,0,0,0)", r), opacity: alpha == null ? 1 : alpha,
        name: "Glow", selectable: true });
    }
    function T(str, o) { return text(str, Object.assign({ textAlign: "left" }, o)); }
    // A heading that shrinks to fit its box.
    function head(str, o, maxH, min) {
      return fit(text(str, Object.assign({ fontFamily: "Sora", fontWeight: 800, lineHeight: 1.04, name: "Headline" }, o)), maxH, min || 24);
    }
    function centre(obj, W) { obj.set({ left: (W - obj.width) / 2 }); return obj; }
    function poly(points, o) { return new fabric.Polygon(points, Object.assign({ name: "Shape" }, o)); }
    function star(cx, cy, r1, r2, n, o) {
      var pts = [];
      for (var i = 0; i < n * 2; i++) {
        var r = i % 2 ? r2 : r1, a = Math.PI * i / n - Math.PI / 2;
        pts.push({ x: cx + r * Math.cos(a), y: cy + r * Math.sin(a) });
      }
      return poly(pts, Object.assign({ name: "Star" }, o));
    }
    // A repeatable sprinkle of dots or stars (same pattern every time).
    function seeded(seed) { var s = seed || 7; return function () { s = (s * 9301 + 49297) % 233280; return s / 233280; }; }
    function confetti(n, colors, area, seed, o) {
      var r = seeded(seed), out = [];
      for (var i = 0; i < n; i++) {
        var x = area.x + r() * area.w, y = area.y + r() * area.h, sz = (o && o.size || 12) * (0.5 + r()), c = colors[i % colors.length];
        if (o && o.stars) out.push(star(x, y, sz, sz * 0.45, 5, { fill: c, opacity: 0.85, name: "Sparkle" }));
        else if (i % 3 === 0) out.push(rect({ left: x, top: y, width: sz * 1.6, height: sz * 0.6, angle: r() * 180, fill: c, rx: 2, ry: 2, name: "Confetti" }));
        else out.push(circle({ left: x, top: y, radius: sz / 2, fill: c, name: "Confetti" }));
      }
      return out;
    }
    function rays(cx, cy, n, len, color, alpha, spread, start) {
      var out = [], a0 = start == null ? -Math.PI : start, span = spread == null ? Math.PI : spread;
      for (var i = 0; i < n; i++) {
        var a = a0 + span * (i + 0.5) / n, w = span / n * 0.45;
        out.push(poly([{ x: cx, y: cy }, { x: cx + len * Math.cos(a - w), y: cy + len * Math.sin(a - w) },
          { x: cx + len * Math.cos(a + w), y: cy + len * Math.sin(a + w) }], { fill: color, opacity: alpha, name: "Ray" }));
      }
      return out;
    }
    // An arch (a box with a round top) drawn with curves, so Fabric measures it right.
    function archPath(w, hh) {
      var r = w / 2, k = 0.5523 * r;
      return "M0 " + hh + " L0 " + r + " C0 " + (r - k) + " " + (r - k) + " 0 " + r + " 0 C" + (r + k) + " 0 " + w + " " + (r - k) + " " + w + " " + r +
        " L" + w + " " + hh + " Z";
    }
    function arch(x, y, w, hh, o) { return new fabric.Path(archPath(w, hh), Object.assign({ left: x, top: y, name: "Arch" }, o)); }
    async function archPhoto(i, x, y, w, hh) {
      var p = await kit.photoAt(i, { x: x, y: y, w: w, h: hh }, 0);
      if (p.dsRole === "photo") {
        var sc = p.scaleX || 1;
        p.clipPath = new fabric.Path(archPath(w / sc, hh / sc), { originX: "center", originY: "center", left: 0, top: 0 });
      } else {
        p = new fabric.Path(archPath(w, hh), { left: x, top: y, fill: p.fill, dsRole: "frame", name: "Photo frame" });
      }
      return p;
    }
    function balloon(cx, cy, r, color) {
      return [
        new fabric.Path("M0 0 C " + (-r * 0.3) + " " + r * 0.8 + " " + r * 0.3 + " " + r * 1.4 + " 0 " + r * 2.2,
          { left: cx, top: cy + r * 1.15, fill: "", stroke: mix(color, "#000000", 0.25), strokeWidth: 2, name: "String" }),
        new fabric.Ellipse({ left: cx - r, top: cy - r * 1.15, rx: r, ry: r * 1.15, fill: diag(mix(color, "#ffffff", 0.35), color, r * 2, r * 2.3),
          name: "Balloon" }),
        poly([{ x: cx - r * 0.12, y: cy + r * 1.22 }, { x: cx + r * 0.12, y: cy + r * 1.22 }, { x: cx, y: cy + r * 1.08 }],
          { fill: color, name: "Balloon knot" })
      ];
    }
    function crescent(cx, cy, r, color, bg) {
      return [circle({ left: cx - r, top: cy - r, radius: r, fill: color, name: "Moon" }),
        circle({ left: cx - r * 0.55, top: cy - r * 1.05, radius: r * 0.92, fill: bg, name: "Moon shadow" })];
    }
    function lantern(cx, top, len, s, color) {
      return [line(cx, top, cx, top + len, color, 2, { name: "Lantern line" }),
        poly([{ x: cx - 22 * s, y: top + len }, { x: cx + 22 * s, y: top + len }, { x: cx + 30 * s, y: top + len + 46 * s },
          { x: cx + 22 * s, y: top + len + 92 * s }, { x: cx - 22 * s, y: top + len + 92 * s }, { x: cx - 30 * s, y: top + len + 46 * s }],
          { fill: color, opacity: 0.95, name: "Lantern" }),
        rect({ left: cx - 12 * s, top: top + len + 26 * s, width: 24 * s, height: 40 * s, rx: 6 * s, ry: 6 * s, fill: "#fff3c4", opacity: 0.9, name: "Lantern light" })];
    }
    function ornamentBall(cx, top, len, r, color) {
      return [line(cx, top, cx, top + len, "#d9b46a", 2, { name: "Ornament line" }),
        circle({ left: cx - r, top: top + len, radius: r, fill: diag(mix(color, "#ffffff", 0.4), color, r * 2, r * 2), name: "Ornament" }),
        rect({ left: cx - r * 0.25, top: top + len - r * 0.2, width: r * 0.5, height: r * 0.3, fill: "#d9b46a", name: "Ornament cap" })];
    }
    function snowflake(cx, cy, r, color, alpha) {
      var out = [];
      for (var i = 0; i < 3; i++) {
        var a = Math.PI * i / 3;
        out.push(line(cx - r * Math.cos(a), cy - r * Math.sin(a), cx + r * Math.cos(a), cy + r * Math.sin(a), color, Math.max(1.5, r / 9),
          { opacity: alpha == null ? 0.8 : alpha, name: "Snowflake", strokeLineCap: "round" }));
      }
      return out;
    }
    function badge(str, cx, cy, r, fill, ink, o) {
      var b = star(cx, cy, r, r * 0.86, 18, { fill: fill, name: "Badge" });
      var t = text(str, Object.assign({ left: cx - r * 0.8, width: r * 1.6, textAlign: "center", fontFamily: "Sora", fontWeight: 800,
        fontSize: r * 0.3, lineHeight: 0.95, fill: ink, name: "Badge text" }, o || {}));
      fit(t, r * 1.2, 14);
      t.set({ top: cy - t.height / 2 });
      return [b, t];
    }
    function chip(dark, s, x, y) { return kit.chip({ left: x, top: y, height: 66 * s.u, dark: dark }); }
    function rows(items, x, y, w, fs, color, mark, markColor) {
      var out = [];
      items.forEach(function (it) {
        if (mark === "tick") out.push(check(x, y + fs * 0.12, fs * 0.9, markColor || color));
        else out.push(circle({ left: x, top: y + fs * 0.38, radius: fs * 0.2, fill: markColor || color, name: "Dot" }));
        var t = T(it, { left: x + fs * 1.4, top: y, width: w - fs * 1.4, fontSize: fs, fontWeight: 600, fill: color, lineHeight: 1.2, name: "List item" });
        out.push(t); y += Math.max(t.height, fs) + fs * 0.5;
      });
      out.bottom = y;
      return out;
    }
    function contactLine(str, x, y, w, fs, color, align) {
      return T(str, { left: x, top: y, width: w, fontSize: fs, fontWeight: 600, fill: color, textAlign: align || "left", name: "Contact" });
    }

    // ================================================================ POSTERS: offers and sales
    async function promoBurst() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 64 * u, w = words(), items = [kit.makeBg(diag("#ffcf3f", "#ff7a3d", W, H))];
      items.push(circle({ left: W * 0.55, top: -W * 0.25, radius: W * 0.5, fill: "rgba(255,255,255,0.18)", name: "Circle" }));
      var ph = s.wide ? H * 0.78 : (s.tall ? Math.min(H * 0.48, W * 0.8) : H * 0.38), pw = s.wide ? W * 0.42 : ph;
      var px = s.wide ? W - pw - m : (W - pw) / 2, py = s.wide ? (H - ph) / 2 : H * (s.tall ? 0.2 : 0.14);
      var photo = await kit.photoAt(0, { x: px, y: py, w: pw, h: ph }, 0, true);
      photo.shadow = kit.shadow(40, 20, 0.3); items.push(photo);
      items = items.concat(badge("[30%]\nPUNGUZO", px + pw * 0.88, py + ph * 0.14, 120 * u, "#0b1730", "#ffcf3f"));
      items.push(chip(true, s, m, m));
      var tx = m, tw = s.wide ? W - pw - 3 * m : W - 2 * m, ty = s.wide ? H * 0.28 : py + ph + 36 * u;
      var t = head("OFA MAALUM!", { left: tx, top: ty, width: tw, fontSize: 120 * u, fill: "#0b1730", textAlign: s.wide ? "left" : "center" }, H * 0.16);
      items.push(t);
      var sub = fit(T(w.sub, { left: tx, top: t.top + t.height + 16 * u, width: tw, fontSize: 36 * u, fill: "#2a1702", textAlign: s.wide ? "left" : "center", name: "Short line" }), H * 0.12, 16);
      items.push(sub);
      var btn = button(w.cta, { fontSize: 36 * u, fill: "#0b1730", color: "#ffffff" });
      btn.set({ left: s.wide ? tx : (W - btn.width) / 2, top: Math.min(H - btn.height - m, sub.top + sub.height + 30 * u) });
      items.push(btn);
      return [items];
    }
    async function promoSplit() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 64 * u, w = words(), items = [kit.makeBg("#101828")];
      var photo = await kit.photoAt(0, s.wide ? { x: 0, y: 0, w: W * 0.55, h: H } : { x: 0, y: 0, w: W, h: H * 0.56 }, 0);
      items.push(photo);
      items.push(s.wide ? poly([{ x: W * 0.45, y: 0 }, { x: W, y: 0 }, { x: W, y: H }, { x: W * 0.35, y: H }], { fill: "#ffd23f", name: "Yellow panel" })
        : poly([{ x: 0, y: H * 0.5 }, { x: W, y: H * 0.42 }, { x: W, y: H }, { x: 0, y: H }], { fill: "#ffd23f", name: "Yellow panel" }));
      var x = s.wide ? W * 0.5 : m, tw = s.wide ? W * 0.5 - m : W - 2 * m, y = s.wide ? H * 0.16 : H * 0.55;
      items.push(T("PUNGUZO HADI", { left: x, top: y, width: tw, fontFamily: "Oswald", fontWeight: 700, fontSize: 54 * u, fill: "#101828", charSpacing: 80, name: "Kicker" }));
      var big = head("[50%]", { left: x, top: y + 66 * u, width: tw, fontFamily: "Bebas Neue", fontWeight: 400, fontSize: 260 * u, lineHeight: 0.85, fill: "#101828" }, s.wide ? H * 0.4 : H * 0.18);
      items.push(big);
      var name = fit(T(w.head, { left: x, top: big.top + big.height + 10 * u, width: tw, fontFamily: "Sora", fontWeight: 800, fontSize: 44 * u, fill: "#101828", name: "Business name" }), H * 0.08, 18);
      items.push(name);
      items.push(contactLine(w.cta, x, name.top + name.height + 18 * u, tw, 34 * u, "#101828"));
      return [items];
    }
    async function promoArrival() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 64 * u, w = words(), items = [kit.makeBg(diag("#f5efe6", "#ead9c6", W, H))];
      items.push(circle({ left: W / 2 - W * 0.42, top: s.wide ? -H * 0.2 : H * 0.12, radius: W * 0.42, fill: "#e2c8a8", opacity: 0.55, name: "Circle" }));
      var aw = s.wide ? W * 0.32 : W * 0.6, ah = s.wide ? H * 0.8 : H * 0.5, ax = s.wide ? W - aw - m * 1.5 : (W - aw) / 2, ay = s.wide ? H * 0.1 : H * 0.14;
      items.push(arch(ax - 14 * u, ay - 14 * u, aw + 28 * u, ah + 28 * u, { fill: "", stroke: "#8a5a3c", strokeWidth: 2.5 * u, name: "Arch line" }));
      items.push(await archPhoto(0, ax, ay, aw, ah));
      var tx = s.wide ? m * 1.5 : m, tw = s.wide ? W - aw - m * 4 : W - 2 * m, ty = s.wide ? H * 0.3 : ay + ah + 40 * u;
      items.push(T("MZIGO MPYA", { left: tx, top: ty, width: tw, fontFamily: "Montserrat", fontWeight: 800, fontSize: 30 * u, charSpacing: 400, fill: "#8a5a3c",
        textAlign: s.wide ? "left" : "center", name: "Kicker" }));
      var t = head("Umefika!", { left: tx, top: ty + 50 * u, width: tw, fontFamily: "Playfair Display", fontWeight: 900, fontSize: 120 * u, fill: "#3a2418",
        textAlign: s.wide ? "left" : "center" }, H * 0.14);
      items.push(t);
      var sub = fit(T(w.head + " · " + w.cta, { left: tx, top: t.top + t.height + 14 * u, width: tw, fontSize: 32 * u, fill: "#6a4a36", textAlign: s.wide ? "left" : "center", name: "Short line" }), H * 0.1, 14);
      items.push(sub);
      return [items];
    }
    async function promoPrice() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 64 * u, w = words(), items = [kit.makeBg("#eaf4ff")];
      items.push(rect({ left: 0, top: 0, width: W, height: s.wide ? H : H * 0.62, fill: diag("#1b4c8c", "#0a2245", W, H), name: "Top colour" }));
      var pw = s.wide ? W * 0.42 : W - 2 * m, ph = s.wide ? H - 2 * m : H * 0.44, px = s.wide ? W - pw - m : m, py = s.wide ? m : H * 0.14;
      var photo = await kit.photoAt(0, { x: px, y: py, w: pw, h: ph }, 30 * u); photo.shadow = kit.shadow(40, 20, 0.35); items.push(photo);
      items.push(chip(false, s, m, s.wide ? m : 30 * u));
      var tagW = 360 * u, tagH = 130 * u, tagX = s.wide ? px - tagW * 0.4 : W - m - tagW, tagY = s.wide ? H * 0.62 : py + ph - tagH * 0.5;
      items.push(new fabric.Path("M0 0 L" + (tagW - tagH / 2) + " 0 L" + tagW + " " + tagH / 2 + " L" + (tagW - tagH / 2) + " " + tagH + " L0 " + tagH + " Z",
        { left: tagX, top: tagY, fill: "#ffb627", shadow: kit.shadow(20, 10, 0.3), name: "Price tag" }));
      items.push(T("[TSh 25,000]", { left: tagX + 24 * u, top: tagY + tagH * 0.27, width: tagW - tagH * 0.6, fontFamily: "Sora", fontWeight: 800, fontSize: 48 * u, fill: "#2a1702", name: "Price" }));
      var tx = m, tw = s.wide ? W - pw - 3 * m : W - 2 * m, ty = s.wide ? H * 0.22 : py + ph + 90 * u;
      var t = head(w.head, { left: tx, top: ty, width: tw, fontSize: 70 * u, fill: s.wide ? "#ffffff" : "#0a2245" }, H * 0.14);
      items.push(t);
      items.push(fit(T(w.sub, { left: tx, top: t.top + t.height + 14 * u, width: tw, fontSize: 30 * u, fill: s.wide ? "#cfe0f7" : "#34405a", name: "Short line" }), H * 0.1, 14));
      items.push(contactLine(w.cta, tx, H - m - 40 * u, tw, 32 * u, s.wide ? "#ffffff" : "#0a2245"));
      return [items];
    }
    async function promoNeon() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 64 * u, w = words(), items = [kit.makeBg("#0b0620")];
      items.push(glow(W * 0.15, H * 0.2, W * 0.5, "#ff2fd1", 0.55), glow(W * 0.9, H * 0.85, W * 0.55, "#2f7bff", 0.55));
      items.push(rect({ left: m * 0.6, top: m * 0.6, width: W - m * 1.2, height: H - m * 1.2, rx: 30 * u, ry: 30 * u, fill: "", stroke: "#ff2fd1", strokeWidth: 4 * u,
        shadow: new fabric.Shadow({ color: "#ff2fd1", blur: 30 * u, offsetX: 0, offsetY: 0 }), name: "Neon frame" }));
      var y = s.wide ? H * 0.2 : H * 0.22;
      items.push(centre(T("USIKU WA", { top: y, width: W - 2 * m, textAlign: "center", fontFamily: "Oswald", fontWeight: 700, fontSize: 60 * u, charSpacing: 300, fill: "#7ff7ff", name: "Kicker" }), W));
      var t = head("[IJUMAA]", { top: y + 84 * u, width: W - 2 * m, textAlign: "center", fontFamily: "Bebas Neue", fontWeight: 400, fontSize: 280 * u, lineHeight: 0.9, fill: "#ffffff",
        shadow: new fabric.Shadow({ color: "#ff2fd1", blur: 40 * u, offsetX: 0, offsetY: 0 }) }, H * 0.3);
      items.push(centre(t, W));
      var sub = centre(fit(T(w.head + "\n[Muziki · Vinywaji · Burudani]", { top: t.top + t.height + 30 * u, width: W - 3 * m, textAlign: "center", fontSize: 38 * u, fontWeight: 600,
        fill: "#e8dcff", lineHeight: 1.35, name: "Short line" }), H * 0.16, 14), W);
      items.push(sub);
      var btn = button(w.cta, { fontSize: 34 * u, fill: "#ff2fd1", color: "#ffffff" });
      btn.set({ left: (W - btn.width) / 2, top: Math.min(H - m * 1.3 - btn.height, sub.top + sub.height + 40 * u) });
      items.push(btn);
      return [items];
    }
    async function promoHiring() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 70 * u, items = [kit.makeBg("#111111")];
      for (var i = -2; i < 14; i++) items.push(poly([{ x: i * 110 * u, y: 0 }, { x: i * 110 * u + 50 * u, y: 0 }, { x: i * 110 * u - 30 * u, y: 70 * u }, { x: i * 110 * u - 80 * u, y: 70 * u }],
        { fill: "#ffd23f", name: "Stripe" }));
      var t = head("TUNA-\nAJIRI!", { left: m, top: 130 * u, width: W - 2 * m, fontFamily: "Bebas Neue", fontWeight: 400, fontSize: 250 * u, lineHeight: 0.86, fill: "#ffd23f" }, H * 0.36);
      if (s.wide) t.set({ text: "TUNAAJIRI!" });
      items.push(t);
      items.push(T("Nafasi zilizo wazi:", { left: m, top: t.top + t.height + 30 * u, width: W - 2 * m, fontFamily: "Sora", fontWeight: 700, fontSize: 40 * u, fill: "#ffffff", name: "List heading" }));
      var list = rows(["[Mhudumu wa wateja]", "[Mpishi]", "[Dereva]"], m, t.top + t.height + 100 * u, W - 2 * m, 38 * u, "#ffffff", "tick", "#ffd23f");
      items = items.concat(list);
      items.push(rect({ left: 0, top: H - 130 * u, width: W, height: 130 * u, fill: "#ffd23f", name: "Bottom bar" }));
      items.push(T("Tuma CV: " + phone() + "  ·  " + bizName(), { left: m, top: H - 88 * u, width: W - 2 * m, fontFamily: "Sora", fontWeight: 800, fontSize: 34 * u, fill: "#111111", name: "Contact" }));
      return [items];
    }

    // ================================================================ POSTERS: greetings, holidays (one layout, many looks)
    // A centred greeting: decor first, then a small kicker, a big title, a line and the business name at the bottom.
    async function greet(o) {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 70 * u, items = [kit.makeBg(o.bg(W, H))];
      items = items.concat(await o.decor(s));
      var top = o.top != null ? H * o.top : (s.wide ? H * 0.22 : H * 0.3);
      if (o.kicker) items.push(centre(T(o.kicker, { top: top, width: W - 2 * m, textAlign: "center", fontFamily: o.kickerFont || "Montserrat", fontWeight: o.kickerWeight || 800,
        fontSize: 32 * u, charSpacing: 380, fill: o.accent, name: "Kicker" }), W));
      var t = text(o.title, { top: top + (o.kicker ? 64 * u : 0), width: W - 2 * m, textAlign: "center", fontFamily: o.font, fontWeight: o.weight || 400,
        fontSize: o.size * u, lineHeight: o.lh || 1.0, fill: o.ink, name: "Title", shadow: o.shadow || null });
      fit(t, H * (s.wide ? 0.42 : 0.3), 30); items.push(centre(t, W));
      var y = t.top + t.height + 26 * u;
      if (o.line) {
        var ln = centre(fit(T(o.line, { top: y, width: W - 3 * m, textAlign: "center", fontFamily: o.lineFont || "Inter", fontWeight: o.lineWeight || 600,
          fontStyle: o.lineStyle || "normal", fontSize: (o.lineSize || 36) * u, lineHeight: 1.35, fill: o.lineInk || o.ink, name: "Message" }), H * 0.18, 14), W);
        items.push(ln); y = ln.top + ln.height;
      }
      var name = centre(T(bizName(), { top: H - m - 50 * u, width: W - 2 * m, textAlign: "center", fontFamily: "Sora", fontWeight: 700, fontSize: 32 * u,
        fill: o.nameInk || o.accent, name: "Business name" }), W);
      items.push(name);
      return [items];
    }
    var GREET = [
      { id: "morning-sun", label: "Habari za asubuhi", build: function () { return greet({
        bg: function (W, H) { return kit.grad("#ffb36b", "#ffe8c7", W, H); }, accent: "#9a3b12", ink: "#5a1e06", font: "Great Vibes", size: 170,
        kicker: "SALAMU", title: "Habari za\nAsubuhi", line: "Siku njema imeanza. Tuko tayari kukuhudumia leo.", lineInk: "#7a3510",
        decor: async function (s) { var W = s.W, H = s.H; return [glow(W / 2, H * 0.98, W * 0.7, "#fff6d8", 0.9),
          circle({ left: W / 2 - W * 0.22, top: H * 0.78, radius: W * 0.22, fill: "#ffcf5c", name: "Sun" })].concat(rays(W / 2, H, 14, W * 0.9, "#ffffff", 0.12)); } }); } },
      { id: "morning-coffee", label: "Asubuhi njema", build: function () { return greet({
        bg: function () { return "#f4ece1"; }, accent: "#8a5a3c", ink: "#3a2418", font: "Playfair Display", weight: 900, size: 130, lh: 1.05,
        kicker: "ASUBUHI NJEMA", title: "Anza siku\nkwa tabasamu", line: "Kikombe cha chai, moyo wa shukrani na kazi njema.", lineFont: "Cormorant Garamond", lineStyle: "italic", lineSize: 42,
        decor: async function (s) { var W = s.W, H = s.H, u = s.u; return [rect({ left: 40 * u, top: 40 * u, width: W - 80 * u, height: H - 80 * u, fill: "", stroke: "#c9a27e", strokeWidth: 2 * u, name: "Frame" }),
          circle({ left: W - W * 0.32, top: -W * 0.12, radius: W * 0.28, fill: "#e6d2bb", name: "Circle" }), circle({ left: -W * 0.12, top: H - W * 0.24, radius: W * 0.26, fill: "#ead9c6", name: "Circle" })]; } }); } },
      { id: "thank-you", label: "Asante", build: function () { return greet({
        bg: function (W, H) { return diag("#ffe1e8", "#ffd1c1", W, H); }, accent: "#c23a5a", ink: "#8a1f3a", font: "Great Vibes", size: 200,
        kicker: "KWA WATEJA WETU", title: "Asante!", line: "Kwa kutuamini na kuwa nasi kila siku.", lineInk: "#7a2a3a",
        decor: async function (s) { return confetti(26, ["#ff7aa2", "#ffb36b", "#ffffff", "#c23a5a"], { x: 0, y: 0, w: s.W, h: s.H }, 11, { size: 20 * s.u }); } }); } },
      { id: "christmas-red", label: "Krismasi nyekundu", build: function () { return greet({
        bg: function (W, H) { return kit.grad("#c8102e", "#7a0718", W, H); }, accent: "#ffe7a8", ink: "#ffffff", font: "Great Vibes", size: 190,
        kicker: "HERI YA", title: "Krismasi", line: "Na Mwaka Mpya wenye baraka tele.", lineInk: "#ffe7a8",
        decor: async function (s) { var out = [], r = seeded(3); for (var i = 0; i < 22; i++) out = out.concat(snowflake(r() * s.W, r() * s.H, (10 + r() * 22) * s.u, "#ffffff", 0.45));
          return out.concat([star(s.W / 2, s.H * 0.16, 46 * s.u, 20 * s.u, 5, { fill: "#ffd23f", name: "Star" })]); } }); } },
      { id: "christmas-green", label: "Krismasi ya kijani", build: function () { return greet({
        bg: function (W, H) { return kit.grad("#0f4d34", "#062a1c", W, H); }, accent: "#d9b46a", ink: "#f6ecd4", font: "Playfair Display", weight: 900, size: 140, top: 0.42,
        kicker: "MERRY CHRISTMAS", title: "Krismasi\nNjema", line: "Furaha, amani na upendo kwako na familia yako.", lineFont: "Cormorant Garamond", lineStyle: "italic", lineSize: 40,
        decor: async function (s) { var W = s.W, u = s.u; return [].concat(ornamentBall(W * 0.18, 0, s.H * 0.16, 46 * u, "#c8102e"), ornamentBall(W * 0.38, 0, s.H * 0.08, 36 * u, "#d9b46a"),
          ornamentBall(W * 0.62, 0, s.H * 0.2, 52 * u, "#1b6f4f"), ornamentBall(W * 0.82, 0, s.H * 0.1, 40 * u, "#c8102e")); } }); } },
      { id: "newyear-gold", label: "Mwaka mpya dhahabu", build: function () { return greet({
        bg: function (W, H) { return kit.grad("#1a1a1a", "#000000", W, H); }, accent: "#e7c46a", ink: "#e7c46a", font: "Bebas Neue", size: 380, lh: 0.9,
        kicker: "HERI YA MWAKA MPYA", title: year(), line: "Mwaka wa mafanikio, afya na baraka.", lineInk: "#f2e6c8",
        shadow: new fabric.Shadow({ color: "rgba(231,196,106,0.45)", blur: 40, offsetX: 0, offsetY: 0 }),
        decor: async function (s) { return confetti(40, ["#e7c46a", "#fff1c1", "#b8892b"], { x: 0, y: 0, w: s.W, h: s.H }, 5, { size: 16 * s.u, stars: true }); } }); } },
      { id: "newyear-confetti", label: "Karibu mwaka mpya", build: function () { return greet({
        bg: function (W, H) { return diag("#0a2245", "#3a1c71", W, H); }, accent: "#ffd23f", ink: "#ffffff", font: "Sora", weight: 800, size: 150, lh: 1.0,
        kicker: "KARIBU", title: year() + "\nkwa kishindo!", line: "Asante kwa kuwa nasi mwaka uliopita.", lineInk: "#d7defa",
        decor: async function (s) { return confetti(60, ["#ffd23f", "#ff6b9a", "#5be7c4", "#7aa8ff"], { x: 0, y: 0, w: s.W, h: s.H * 0.35 }, 9, { size: 18 * s.u })
          .concat(confetti(30, ["#ffd23f", "#ff6b9a", "#5be7c4"], { x: 0, y: s.H * 0.8, w: s.W, h: s.H * 0.2 }, 21, { size: 16 * s.u })); } }); } },
      { id: "eid", label: "Eid Mubarak", build: function () { return greet({
        bg: function (W, H) { return kit.grad("#0b3b46", "#04161c", W, H); }, accent: "#e7c46a", ink: "#f6ecd4", font: "Great Vibes", size: 190, top: 0.46,
        kicker: "EID MUBARAK", title: "Idd Njema", line: "Mwenyezi Mungu akujalie amani na baraka tele.", lineInk: "#e9dcc0",
        decor: async function (s) { var W = s.W, u = s.u; return crescent(W * 0.5, s.H * 0.24, 90 * u, "#e7c46a", "#0a3540")
          .concat(lantern(W * 0.16, 0, s.H * 0.12, u, "#e7c46a"), lantern(W * 0.84, 0, s.H * 0.18, u, "#e7c46a"))
          .concat(confetti(24, ["#fff1c1"], { x: 0, y: 0, w: W, h: s.H * 0.5 }, 13, { size: 8 * u, stars: true })); } }); } },
      { id: "jumaa", label: "Ijumaa Kareem", build: function () { return greet({
        bg: function (W, H) { return kit.grad("#0d5c45", "#063326", W, H); }, accent: "#e7c46a", ink: "#ffffff", font: "Playfair Display", weight: 900, size: 140,
        kicker: "JUMAA MUBARAK", title: "Ijumaa\nKareem", line: "Siku njema ya Ijumaa kwako na familia yako.", lineInk: "#d8efe4",
        decor: async function (s) { var out = [], W = s.W, H = s.H, u = s.u, n = 6; for (var i = 0; i < n; i++) for (var j = 0; j < 2; j++) {
          out.push(star(W * (i + 0.5) / n, j ? H - 40 * u : 40 * u, 34 * u, 24 * u, 8, { fill: "", stroke: "#e7c46a", strokeWidth: 1.6 * u, opacity: 0.7, name: "Pattern" })); } return out; } }); } },
      { id: "easter", label: "Pasaka njema", build: function () { return greet({
        bg: function (W, H) { return kit.grad("#efe4ff", "#fff3d6", W, H); }, accent: "#6b3fa0", ink: "#3d2163", font: "Playfair Display", weight: 900, size: 140,
        kicker: "HERI YA", title: "Pasaka\nNjema", line: "Kristo amefufuka! Tumaini jipya kwa wote.", lineFont: "Cormorant Garamond", lineStyle: "italic", lineSize: 42, lineInk: "#5a3b80",
        decor: async function (s) { var W = s.W, H = s.H, u = s.u; return rays(W / 2, H * 0.98, 16, H * 0.9, "#ffd56b", 0.18)
          .concat([rect({ left: W / 2 - 9 * u, top: H * 0.06, width: 18 * u, height: 120 * u, fill: "#6b3fa0", name: "Cross" }),
            rect({ left: W / 2 - 45 * u, top: H * 0.06 + 30 * u, width: 90 * u, height: 16 * u, fill: "#6b3fa0", name: "Cross" })]); } }); } },
      { id: "uhuru", label: "Siku ya Uhuru", build: function () { return greet({
        bg: function () { return "#ffffff"; }, accent: "#1b8a3e", ink: "#111111", font: "Sora", weight: 800, size: 120, lh: 1.02, top: 0.36,
        kicker: "9 DESEMBA", title: "Heri ya Siku\nya Uhuru", line: "Tanzania yetu, fahari yetu. Uhuru na Kazi!", lineInk: "#333333", nameInk: "#1b8a3e",
        decor: async function (s) { var W = s.W, H = s.H, b = H * 0.2;
          return [poly([{ x: 0, y: 0 }, { x: W, y: 0 }, { x: W, y: b * 0.2 }, { x: 0, y: b }], { fill: "#1eb53a", name: "Green" }),
            poly([{ x: 0, y: b }, { x: W, y: b * 0.2 }, { x: W, y: b * 0.38 }, { x: 0, y: b * 1.18 }], { fill: "#fcd116", name: "Yellow" }),
            poly([{ x: 0, y: b * 1.18 }, { x: W, y: b * 0.38 }, { x: W, y: b * 0.62 }, { x: 0, y: b * 1.42 }], { fill: "#111111", name: "Black" }),
            poly([{ x: 0, y: b * 1.42 }, { x: W, y: b * 0.62 }, { x: W, y: b * 0.8 }, { x: 0, y: b * 1.6 }], { fill: "#fcd116", name: "Yellow" }),
            rect({ left: 0, top: H - H * 0.035, width: W, height: H * 0.035, fill: "#00a3dd", name: "Blue" })]; } }); } }
    ];

    // ================================================================ POSTERS: quotes and worship
    async function quote(o) {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 90 * u, items = [kit.makeBg(o.bg(W, H))];
      if (o.decor) items = items.concat(await o.decor(s));
      items.push(centre(T("\u201C", { top: s.wide ? H * 0.04 : H * 0.12, width: 300 * u, textAlign: "center", fontFamily: "Playfair Display", fontWeight: 900,
        fontSize: 300 * u, fill: o.accent, lineHeight: 1, name: "Quote mark" }), W));
      var q = text(o.quote, { top: s.wide ? H * 0.3 : H * 0.34, width: W - 2 * m, textAlign: "center", fontFamily: o.font, fontWeight: o.weight || 700,
        fontStyle: o.style || "normal", fontSize: (o.size || 78) * u, lineHeight: 1.25, fill: o.ink, name: "Quote" });
      fit(q, H * 0.36, 22); items.push(centre(q, W));
      items.push(rect({ left: W / 2 - 50 * u, top: q.top + q.height + 40 * u, width: 100 * u, height: 8 * u, rx: 4 * u, ry: 4 * u, fill: o.accent, name: "Accent" }));
      items.push(centre(T(o.by || bizName(), { top: q.top + q.height + 76 * u, width: W - 2 * m, textAlign: "center", fontFamily: "Sora", fontWeight: 700,
        fontSize: 32 * u, fill: o.muted || o.accent, name: "Author" }), W));
      return [items];
    }
    var QUOTES = [
      { id: "quote-dark", label: "Nukuu nyeusi", build: function () { return quote({ bg: function () { return "#0e0e10"; }, accent: "#ffb627", ink: "#ffffff",
        font: "Sora", weight: 800, quote: "Hatua ndogo kila siku huleta mabadiliko makubwa.", decor: async function (s) { return [glow(s.W, 0, s.W * 0.7, "#ffb627", 0.25)]; } }); } },
      { id: "quote-paper", label: "Nukuu ya karatasi", build: function () { return quote({ bg: function () { return "#f8f4ec"; }, accent: "#b8892b", ink: "#2b2118", muted: "#7a6a58",
        font: "Cormorant Garamond", weight: 600, style: "italic", size: 92, quote: "Usiogope kuanza upya. Ni nafasi ya kujenga kitu bora zaidi.",
        decor: async function (s) { return [rect({ left: 46 * s.u, top: 46 * s.u, width: s.W - 92 * s.u, height: s.H - 92 * s.u, fill: "", stroke: "#d8c7a8", strokeWidth: 2 * s.u, name: "Frame" })]; } }); } },
      { id: "mindset", label: "Amini, anza", build: function () { return quote({ bg: function (W, H) { return diag("#4f2bd9", "#e2368a", W, H); }, accent: "#ffd23f", ink: "#ffffff", muted: "#ffe6f2",
        font: "Bebas Neue", weight: 400, size: 150, quote: "AMINI.\nANZA.\nENDELEA.", decor: async function (s) { return [glow(0, s.H, s.W * 0.8, "#ffd23f", 0.3)]; } }); } },
      { id: "verse", label: "Mstari wa leo", build: function () { return quote({ bg: function (W, H) { return kit.grad("#13294b", "#0a1628", W, H); }, accent: "#e7c46a", ink: "#f4ecd8",
        font: "Cormorant Garamond", weight: 600, style: "italic", size: 84, quote: "[Andika mstari au ujumbe wa imani hapa.]", by: "[Kitabu 1:1]",
        decor: async function (s) { return rays(s.W / 2, -s.H * 0.05, 12, s.H * 0.9, "#ffffff", 0.06, Math.PI * 0.8, Math.PI * 0.1); } }); } }
    ];
    async function prayer() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 70 * u, items = [kit.makeBg(kit.grad("#24124a", "#0a0618", W, H))];
      items = items.concat(rays(W / 2, -H * 0.1, 14, H * 1.1, "#ffd98a", 0.08, Math.PI * 0.9, Math.PI * 0.05));
      items.push(glow(W / 2, H * 0.05, W * 0.55, "#ffd98a", 0.35));
      var y = s.wide ? H * 0.12 : H * 0.2;
      items.push(centre(T("KARIBU KWENYE", { top: y, width: W - 2 * m, textAlign: "center", fontFamily: "Montserrat", fontWeight: 800, fontSize: 32 * u, charSpacing: 400, fill: "#ffd98a", name: "Kicker" }), W));
      var t = centre(head("MAOMBI YA\n[JUMAPILI]", { top: y + 60 * u, width: W - 2 * m, textAlign: "center", fontFamily: "Oswald", fontWeight: 700, fontSize: 150 * u, lineHeight: 0.98, fill: "#ffffff" }, H * 0.3), W);
      items.push(t);
      var sub = centre(fit(T("Njoo tuombe pamoja. Wote mnakaribishwa!", { top: t.top + t.height + 24 * u, width: W - 3 * m, textAlign: "center", fontFamily: "Cormorant Garamond", fontStyle: "italic",
        fontWeight: 600, fontSize: 46 * u, fill: "#eadcff", name: "Message" }), H * 0.12, 16), W);
      items.push(sub);
      var by = Math.max(sub.top + sub.height + 50 * u, H * 0.66), bw = Math.min(W - 2 * m, 760 * u), bx = (W - bw) / 2;
      items.push(rect({ left: bx, top: by, width: bw, height: 170 * u, rx: 24 * u, ry: 24 * u, fill: "rgba(255,255,255,0.08)", stroke: "#ffd98a", strokeWidth: 1.5 * u, name: "Details box" }));
      items.push(T("SAA: [3:00 asubuhi]\nMAHALI: [Ukumbi wa kanisa]", { left: bx + 40 * u, top: by + 32 * u, width: bw - 80 * u, fontFamily: "Sora", fontWeight: 700, fontSize: 36 * u,
        lineHeight: 1.45, fill: "#ffffff", name: "Details" }));
      items.push(centre(T(bizName(), { top: H - m - 40 * u, width: W - 2 * m, textAlign: "center", fontFamily: "Sora", fontWeight: 700, fontSize: 30 * u, fill: "#ffd98a", name: "Business name" }), W));
      return [items];
    }
    async function notice() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 70 * u, w = words(), items = [kit.makeBg("#ffffff")];
      items.push(rect({ left: 0, top: 0, width: W, height: H * 0.26, fill: "#d92d20", name: "Top band" }));
      items.push(T("!", { left: m, top: H * 0.05, width: 120 * u, fontFamily: "Sora", fontWeight: 800, fontSize: 150 * u, fill: "#ffd23f", name: "Mark" }));
      items.push(head("TANGAZO", { left: m + 110 * u, top: H * 0.07, width: W - 2 * m - 110 * u, fontFamily: "Bebas Neue", fontWeight: 400, fontSize: 200 * u, lineHeight: 0.9, fill: "#ffffff" }, H * 0.16));
      var body = fit(T("[Andika tangazo lako hapa: tunafunga mapema Jumamosi hii, tunahamia jengo jipya, au huduma mpya imeanza.]",
        { left: m, top: H * 0.32, width: W - 2 * m, fontFamily: "Sora", fontWeight: 700, fontSize: 56 * u, lineHeight: 1.25, fill: "#1a1a1a", name: "Message" }), H * 0.42, 18);
      items.push(body);
      items.push(rect({ left: m, top: H - 190 * u, width: W - 2 * m, height: 4 * u, fill: "#d92d20", name: "Line" }));
      items.push(T(bizName() + "\n" + w.cta, { left: m, top: H - 160 * u, width: W - 2 * m, fontFamily: "Inter", fontWeight: 600, fontSize: 34 * u, lineHeight: 1.35, fill: "#1a1a1a", name: "Contact" }));
      return [items];
    }
    async function launch() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 70 * u, w = words(), items = [kit.makeBg(diag("#06283d", "#0f766e", W, H))];
      items.push(circle({ left: W * 0.5, top: -W * 0.3, radius: W * 0.55, fill: "rgba(255,255,255,0.06)", name: "Circle" }));
      var pw = s.wide ? W * 0.4 : W - 2 * m, ph = s.wide ? H - 2 * m : H * 0.4, px = s.wide ? W - pw - m : m, py = s.wide ? m : H * 0.46;
      var photo = await kit.photoAt(0, { x: px, y: py, w: pw, h: ph }, 26 * u); photo.shadow = kit.shadow(40, 20, 0.4); items.push(photo);
      var tx = m, tw = s.wide ? W - pw - 3 * m : W - 2 * m;
      items.push(T("UZINDUZI", { left: tx, top: s.wide ? H * 0.2 : H * 0.08, width: tw, fontFamily: "Montserrat", fontWeight: 800, fontSize: 32 * u, charSpacing: 420, fill: "#5eead4", name: "Kicker" }));
      var t = head("Karibu kwenye\n[uzinduzi wetu]", { left: tx, top: (s.wide ? H * 0.2 : H * 0.08) + 56 * u, width: tw, fontSize: 92 * u, fill: "#ffffff" }, H * (s.wide ? 0.4 : 0.22));
      items.push(t);
      items.push(fit(T("[Tarehe · Saa · Mahali]\n" + w.cta, { left: tx, top: t.top + t.height + 24 * u, width: tw, fontSize: 34 * u, fontWeight: 600, lineHeight: 1.4, fill: "#ccfbf1", name: "Details" }), H * 0.14, 14));
      return [items];
    }

    // ================================================================ YOUTUBE THUMBNAILS (work at other sizes too)
    function outline(o) { return Object.assign({ stroke: "#000000", strokeWidth: 0, paintFirst: "stroke" }, o); }
    async function ytBold() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 50 * u, items = [kit.makeBg("#ffd400")];
      var photo = await kit.photoAt(0, s.wide ? { x: W * 0.52, y: 0, w: W * 0.48, h: H } : { x: 0, y: H * 0.5, w: W, h: H * 0.5 }, 0); items.push(photo);
      items.push(s.wide ? poly([{ x: W * 0.44, y: 0 }, { x: W * 0.58, y: 0 }, { x: W * 0.5, y: H }, { x: W * 0.4, y: H }], { fill: "#ffd400", name: "Edge" })
        : rect({ left: 0, top: H * 0.48, width: W, height: 24 * u, fill: "#111111", name: "Edge" }));
      var t = head("[JINSI YA\nKUPATA\nWATEJA]", outline({ left: m, top: s.wide ? H * 0.1 : m, width: s.wide ? W * 0.46 : W - 2 * m, fontFamily: "Bebas Neue", fontWeight: 400,
        fontSize: 200 * u, lineHeight: 0.88, fill: "#111111" }), s.wide ? H * 0.78 : H * 0.42);
      items.push(t);
      return [items];
    }
    async function ytFace() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 50 * u, items = [kit.makeBg(kit.grad("#1d1d1f", "#000000", W, H))];
      var photo = await kit.photoAt(0, s.wide ? { x: 0, y: 0, w: W * 0.5, h: H } : { x: 0, y: 0, w: W, h: H * 0.5 }, 0); items.push(photo);
      var x = s.wide ? W * 0.53 : m, w = s.wide ? W * 0.44 : W - 2 * m, y = s.wide ? H * 0.12 : H * 0.55;
      items.push(rect({ left: x, top: y, width: 220 * u, height: 64 * u, rx: 10 * u, ry: 10 * u, fill: "#ff2d2d", name: "Label box" }));
      items.push(T("MPYA", { left: x + 30 * u, top: y + 8 * u, width: 180 * u, fontFamily: "Sora", fontWeight: 800, fontSize: 40 * u, fill: "#ffffff", name: "Label" }));
      items.push(head("[USIFANYE\nKOSA HILI!]", { left: x, top: y + 90 * u, width: w, fontFamily: "Bebas Neue", fontWeight: 400, fontSize: 170 * u, lineHeight: 0.9, fill: "#ffffff" }, H * (s.wide ? 0.62 : 0.32)));
      items.push(new fabric.Path("M0 30 L90 30 L90 0 L150 50 L90 100 L90 70 L0 70 Z", { left: s.wide ? W * 0.42 : W * 0.7, top: s.wide ? H * 0.68 : H * 0.36,
        fill: "#ffd400", angle: s.wide ? 200 : 110, scaleX: 1.4 * u, scaleY: 1.4 * u, shadow: kit.shadow(16, 8, 0.4), name: "Arrow" }));
      return [items];
    }
    async function ytNumber() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 50 * u, items = [kit.makeBg(diag("#0057ff", "#00c2ff", W, H))];
      items.push(T("5", { left: s.wide ? m : (W - 400 * u) / 2, top: s.wide ? -H * 0.08 : m, width: 420 * u, textAlign: "center", fontFamily: "Bebas Neue", fontSize: 820 * u,
        lineHeight: 0.9, fill: "#ffffff", shadow: kit.shadow(30, 16, 0.35), name: "Number" }));
      var x = s.wide ? W * 0.38 : m, w = s.wide ? W * 0.58 : W - 2 * m, y = s.wide ? H * 0.2 : H * 0.62;
      items.push(head("[MAMBO 5\nYA KUJUA\nKABLA YA...]", { left: x, top: y, width: w, fontFamily: "Bebas Neue", fontWeight: 400, fontSize: 150 * u, lineHeight: 0.9, fill: "#0b1730" }, H * (s.wide ? 0.62 : 0.34)));
      return [items];
    }
    async function ytVlog() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 60 * u, items = [kit.makeBg("#222222")];
      items.push(await kit.photoAt(0, { x: 0, y: 0, w: W, h: H }, 0));
      items.push(rect({ left: 0, top: 0, width: W, height: H, fill: new fabric.Gradient({ type: "linear", coords: { x1: 0, y1: H * 0.3, x2: 0, y2: H },
        colorStops: [{ offset: 0, color: "rgba(0,0,0,0)" }, { offset: 1, color: "rgba(0,0,0,0.75)" }] }), name: "Shade" }));
      items.push(T("Vlog", { left: m, top: H - 330 * u, width: W - 2 * m, fontFamily: "Pacifico", fontSize: 150 * u, fill: "#ffd23f", shadow: kit.shadow(20, 6, 0.5), name: "Script" }));
      items.push(head("[SIKU MOJA DAR ES SALAAM]", { left: m, top: H - 150 * u, width: W - 2 * m, fontFamily: "Sora", fontWeight: 800, fontSize: 70 * u, fill: "#ffffff" }, 110 * u));
      return [items];
    }
    async function ytTutorial() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 60 * u, items = [kit.makeBg("#0b1020")];
      for (var x = 0; x < W; x += 60 * u) items.push(line(x, 0, x, H, "#1c2a4a", 1, { name: "Grid" }));
      for (var y = 0; y < H; y += 60 * u) items.push(line(0, y, W, y, "#1c2a4a", 1, { name: "Grid" }));
      items.push(glow(W * 0.8, H * 0.5, W * 0.35, "#22d3ee", 0.35));
      var pw = s.wide ? W * 0.36 : W * 0.6, px = s.wide ? W - pw - m : (W - pw) / 2, py = s.wide ? (H - pw) / 2 : H * 0.48;
      var photo = await kit.photoAt(0, { x: px, y: py, w: pw, h: pw }, 0, true); photo.stroke = "#22d3ee"; photo.strokeWidth = 8; items.push(photo);
      items.push(rect({ left: m, top: s.wide ? H * 0.16 : m, width: 250 * u, height: 70 * u, rx: 35 * u, ry: 35 * u, fill: "#22d3ee", name: "Label box" }));
      items.push(T("SOMO [1]", { left: m + 40 * u, top: (s.wide ? H * 0.16 : m) + 12 * u, width: 200 * u, fontFamily: "Sora", fontWeight: 800, fontSize: 38 * u, fill: "#0b1020", name: "Label" }));
      items.push(head("[JIFUNZE\nEXCEL KWA\nDAKIKA 10]", { left: m, top: (s.wide ? H * 0.16 : m) + 100 * u, width: s.wide ? W * 0.5 : W - 2 * m, fontFamily: "Sora", fontWeight: 800,
        fontSize: 110 * u, lineHeight: 1.0, fill: "#ffffff" }, H * (s.wide ? 0.6 : 0.3)));
      return [items];
    }
    async function ytNews() {
      var s = S(), W = s.W, H = s.H, u = s.u, m = 50 * u, items = [kit.makeBg("#ffffff")];
      items.push(await kit.photoAt(0, { x: 0, y: 0, w: W, h: H * 0.72 }, 0));
      items.push(rect({ left: 0, top: H * 0.66, width: W, height: H * 0.34, fill: "#c8102e", name: "Red band" }));
      items.push(rect({ left: m, top: H * 0.6, width: 300 * u, height: 80 * u, fill: "#111111", name: "Label box" }));
      items.push(T("HABARI", { left: m + 30 * u, top: H * 0.6 + 12 * u, width: 260 * u, fontFamily: "Bebas Neue", fontSize: 64 * u, fill: "#ffffff", name: "Label" }));
      items.push(head("[HABARI KUBWA LEO: ANDIKA KICHWA HAPA]", { left: m, top: H * 0.72, width: W - 2 * m, fontFamily: "Oswald", fontWeight: 700, fontSize: 84 * u, lineHeight: 1.0, fill: "#ffffff" }, H * 0.24));
      return [items];
    }

    var POSTER = [
      { id: "promo-burst", label: "Ofa maalum", group: "offers", build: async function () { return promoBurst(); } },
      { id: "promo-split", label: "Punguzo", group: "offers", build: async function () { return promoSplit(); } },
      { id: "promo-arrival", label: "Mzigo mpya", group: "offers", build: async function () { return promoArrival(); } },
      { id: "promo-price", label: "Bei ya bidhaa", group: "offers", build: async function () { return promoPrice(); } },
      { id: "promo-neon", label: "Usiku wa burudani", group: "offers", build: async function () { return promoNeon(); } },
      { id: "launch", label: "Uzinduzi", group: "offers", build: async function () { return launch(); } },
      { id: "hiring", label: "Tunaajiri", group: "offers", build: async function () { return promoHiring(); } },
      { id: "notice", label: "Tangazo", group: "offers", build: async function () { return notice(); } }
    ].concat(GREET.map(function (g) {
      return { id: g.id, label: g.label, group: /christmas|newyear|eid|easter|uhuru/.test(g.id) ? "holidays" : (g.id === "jumaa" ? "faith" : "greetings"), build: g.build };
    })).concat(QUOTES.map(function (q) { return { id: q.id, label: q.label, group: q.id === "verse" ? "faith" : "greetings", build: q.build }; })).concat([
      { id: "prayer", label: "Maombi", group: "faith", build: async function () { return prayer(); } },
      { id: "yt-bold", label: "YouTube: jinsi ya", group: "youtube", build: async function () { return ytBold(); } },
      { id: "yt-face", label: "YouTube: mshangao", group: "youtube", build: async function () { return ytFace(); } },
      { id: "yt-number", label: "YouTube: mambo 5", group: "youtube", build: async function () { return ytNumber(); } },
      { id: "yt-vlog", label: "YouTube: vlog", group: "youtube", build: async function () { return ytVlog(); } },
      { id: "yt-tutorial", label: "YouTube: somo", group: "youtube", build: async function () { return ytTutorial(); } },
      { id: "yt-news", label: "YouTube: habari", group: "youtube", build: async function () { return ytNews(); } }
    ]);

    // ================================================================ FLYERS (A5, A4 and any size)
    function FS() { var W = kit.W(), H = kit.H(); return { W: W, H: H, u: W / 1080, m: 70 * W / 1080 }; }
    function offers(info, fallback) { var l = lines(info.offers).slice(0, 6); return l.length ? l : fallback; }
    function priceRows(info) {
      var o = lines(info.offers), p = lines(info.prices);
      if (!o.length) return [["[Chakula 1]", "[TSh 8,000]"], ["[Chakula 2]", "[TSh 10,000]"], ["[Kinywaji]", "[TSh 2,000]"], ["[Kitindamlo]", "[TSh 4,000]"]];
      return o.slice(0, 8).map(function (x, i) { return [x, p[i] || ""]; });
    }
    function footer(info, f, fill, ink) {
      var hh = 120 * f.u, items = [rect({ left: 0, top: f.H - hh, width: f.W, height: hh, fill: fill, name: "Contact bar" })];
      var t = T([info.phone || "[0700 000 000]", info.address].filter(Boolean).join("   ·   "), { left: f.m, width: f.W - 2 * f.m, fontFamily: "Sora", fontWeight: 700,
        fontSize: 34 * f.u, fill: ink, textAlign: "center", name: "Contact" });
      fit(t, hh - 20 * f.u, 14); t.set({ top: f.H - hh + (hh - t.height) / 2 }); items.push(t);
      return items;
    }
    async function school(info) {
      var f = FS(), u = f.u, m = f.m, items = [kit.makeBg("#ffffff")];
      items.push(rect({ left: 0, top: 0, width: f.W, height: f.H * 0.42, fill: kit.grad("#123a7a", "#0a2245", f.W, f.H * 0.42), name: "Top colour" }));
      items.push(circle({ left: f.W * 0.62, top: -f.W * 0.2, radius: f.W * 0.4, fill: "#ffd23f", opacity: 0.9, name: "Circle" }));
      items.push(T(info.headline || "[Jina la shule]", { left: m, top: m, width: f.W * 0.6, fontFamily: "Sora", fontWeight: 700, fontSize: 34 * u, fill: "#ffffff", name: "School name" }));
      items.push(head("NAFASI ZA\nMASOMO " + year(), { left: m, top: m + 90 * u, width: f.W * 0.66, fontFamily: "Oswald", fontWeight: 700, fontSize: 120 * u, lineHeight: 0.98, fill: "#ffffff" }, f.H * 0.22));
      var photo = await kit.photoAt(0, { x: f.W * 0.5, y: f.H * 0.28, w: f.W * 0.42, h: f.W * 0.42 }, 0, true);
      photo.stroke = "#ffffff"; photo.strokeWidth = 12; items.push(photo);
      items.push(fit(T(info.tagline || "[Elimu bora kwa mtoto wako, walimu wenye uzoefu na mazingira salama.]", { left: m, top: f.H * 0.46, width: f.W * 0.42, fontSize: 32 * u,
        lineHeight: 1.4, fill: "#34405a", name: "Short line" }), f.H * 0.14, 14));
      items.push(T("Madarasa:", { left: m, top: f.H * 0.62, width: f.W - 2 * m, fontFamily: "Sora", fontWeight: 800, fontSize: 40 * u, fill: "#0a2245", name: "List heading" }));
      items = items.concat(rows(offers(info, ["[Awali (Nursery)]", "[Darasa la 1 - 7]", "[Kidato cha 1 - 4]"]), m, f.H * 0.62 + 66 * u, f.W - 2 * m, 36 * u, "#0a2245", "tick", "#e5a500"));
      return [items.concat(footer(info, f, "#ffd23f", "#0a2245"))];
    }
    async function kids(info) {
      var f = FS(), u = f.u, m = f.m, items = [kit.makeBg("#fff7e6")];
      [[0.05, 0.05, 0.16, "#ff8fab"], [0.85, 0.02, 0.2, "#7bdff2"], [0.92, 0.55, 0.12, "#b2f7a5"], [0.0, 0.62, 0.14, "#ffd166"], [0.7, 0.88, 0.16, "#cdb4ff"]].forEach(function (b) {
        items.push(circle({ left: f.W * b[0] - f.W * b[2] / 2, top: f.H * b[1], radius: f.W * b[2], fill: b[3], opacity: 0.85, name: "Bubble" }));
      });
      items = items.concat(confetti(18, ["#ff8fab", "#7bdff2", "#ffd166"], { x: 0, y: 0, w: f.W, h: f.H * 0.3 }, 17, { size: 14 * u, stars: true }));
      items.push(centre(T("Karibu!", { top: f.H * 0.1, width: f.W - 2 * m, textAlign: "center", fontFamily: "Pacifico", fontSize: 140 * u, fill: "#ef476f", name: "Title" }), f.W));
      items.push(centre(head(info.headline || "[Shule ya Awali Nyota]", { top: f.H * 0.24, width: f.W - 2 * m, textAlign: "center", fontFamily: "Poppins", fontWeight: 800, fontSize: 70 * u, fill: "#073b4c" }, f.H * 0.1), f.W));
      var photo = await kit.photoAt(0, { x: f.W * 0.2, y: f.H * 0.36, w: f.W * 0.6, h: f.W * 0.45 }, 60 * u);
      photo.stroke = "#ffffff"; photo.strokeWidth = 14; items.push(photo);
      var y = f.H * 0.36 + f.W * 0.45 + 40 * u;
      items = items.concat(rows(offers(info, ["[Kucheza na kujifunza]", "[Chakula bora]", "[Usafiri salama]"]), f.W * 0.18, y, f.W * 0.7, 38 * u, "#073b4c", "tick", "#06d6a0"));
      return [items.concat(footer(info, f, "#ef476f", "#ffffff"))];
    }
    async function tuition(info) {
      var f = FS(), u = f.u, m = f.m, items = [kit.makeBg("#1f3d2b")];
      items.push(rect({ left: 30 * u, top: 30 * u, width: f.W - 60 * u, height: f.H - 60 * u, fill: "", stroke: "#a8743c", strokeWidth: 26 * u, name: "Board frame" }));
      items.push(centre(T("MASOMO YA ZIADA", { top: f.H * 0.08, width: f.W - 2 * m, textAlign: "center", fontFamily: "Montserrat", fontWeight: 800, fontSize: 36 * u, charSpacing: 300, fill: "#ffe08a", name: "Kicker" }), f.W));
      items.push(centre(head("Tuition\n" + year(), { top: f.H * 0.13, width: f.W - 2 * m, textAlign: "center", fontFamily: "Pacifico", fontWeight: 400, fontSize: 140 * u, lineHeight: 1.1, fill: "#ffffff" }, f.H * 0.24), f.W));
      items.push(T("Masomo:", { left: m * 1.4, top: f.H * 0.42, width: f.W, fontFamily: "Sora", fontWeight: 800, fontSize: 42 * u, fill: "#ffe08a", name: "List heading" }));
      items = items.concat(rows(offers(info, ["[Hisabati]", "[Kiingereza]", "[Sayansi]", "[Kemia na Fizikia]"]), m * 1.4, f.H * 0.42 + 70 * u, f.W - 3 * m, 38 * u, "#ffffff", "dot", "#ffe08a"));
      items.push(centre(T(info.headline || "[Jina la kituo]", { top: f.H * 0.78, width: f.W - 2 * m, textAlign: "center", fontFamily: "Sora", fontWeight: 700, fontSize: 40 * u, fill: "#ffffff", name: "Name" }), f.W));
      items.push(centre(T(info.phone || "[0700 000 000]", { top: f.H * 0.84, width: f.W - 2 * m, textAlign: "center", fontFamily: "Sora", fontWeight: 800, fontSize: 52 * u, fill: "#ffe08a", name: "Phone" }), f.W));
      return [items];
    }
    async function churchEvent(info) {
      var f = FS(), u = f.u, m = f.m, items = [kit.makeBg(kit.grad("#2a0f5c", "#0c0420", f.W, f.H))];
      items = items.concat(rays(f.W / 2, f.H * 0.42, 24, f.H * 0.8, "#ffd98a", 0.06, Math.PI * 2, 0));
      items.push(glow(f.W / 2, f.H * 0.38, f.W * 0.5, "#ffd98a", 0.4));
      items.push(centre(T(info.headline || "[Jina la kanisa]", { top: m, width: f.W - 2 * m, textAlign: "center", fontFamily: "Sora", fontWeight: 700, fontSize: 32 * u, fill: "#ffd98a", name: "Church name" }), f.W));
      items.push(centre(head("KONGAMANO\nLA INJILI", { top: f.H * 0.12, width: f.W - 2 * m, textAlign: "center", fontFamily: "Oswald", fontWeight: 700, fontSize: 150 * u, lineHeight: 0.95, fill: "#ffffff" }, f.H * 0.26), f.W));
      items.push(centre(T(info.tagline || "[Mada: Nuru ya Ulimwengu]", { top: f.H * 0.42, width: f.W - 2 * m, textAlign: "center", fontFamily: "Cormorant Garamond", fontStyle: "italic", fontWeight: 600,
        fontSize: 54 * u, fill: "#eadcff", name: "Theme" }), f.W));
      var photo = await kit.photoAt(0, { x: f.W * 0.3, y: f.H * 0.5, w: f.W * 0.4, h: f.W * 0.4 }, 0, true); photo.stroke = "#ffd98a"; photo.strokeWidth = 8; items.push(photo);
      items.push(centre(T("[Tarehe 10 - 12 Januari]\n[Saa 9:00 alasiri kila siku]", { top: f.H * 0.5 + f.W * 0.44, width: f.W - 2 * m, textAlign: "center", fontFamily: "Sora", fontWeight: 700,
        fontSize: 40 * u, lineHeight: 1.4, fill: "#ffffff", name: "Details" }), f.W));
      return [items.concat(footer(info, f, "#ffd98a", "#2a0f5c"))];
    }
    async function churchService(info) {
      var f = FS(), u = f.u, m = f.m, items = [kit.makeBg("#f7f4ff")];
      items.push(await archPhoto(0, f.W * 0.18, f.H * 0.06, f.W * 0.64, f.H * 0.4));
      items.push(centre(T("KARIBU KWENYE", { top: f.H * 0.5, width: f.W - 2 * m, textAlign: "center", fontFamily: "Montserrat", fontWeight: 800, fontSize: 30 * u, charSpacing: 400, fill: "#6b3fa0", name: "Kicker" }), f.W));
      items.push(centre(head("Ibada ya\nJumapili", { top: f.H * 0.54, width: f.W - 2 * m, textAlign: "center", fontFamily: "Playfair Display", fontWeight: 900, fontSize: 120 * u, lineHeight: 1.02, fill: "#2e1a4f" }, f.H * 0.2), f.W));
      items.push(centre(T("[Ibada ya kwanza: 1:00 asubuhi]\n[Ibada ya pili: 4:00 asubuhi]", { top: f.H * 0.76, width: f.W - 2 * m, textAlign: "center", fontSize: 36 * u, fontWeight: 600,
        lineHeight: 1.5, fill: "#4a3970", name: "Times" }), f.W));
      return [items.concat(footer(info, f, "#6b3fa0", "#ffffff"))];
    }
    async function mosque(info) {
      var f = FS(), u = f.u, m = f.m, items = [kit.makeBg(kit.grad("#0d5c45", "#06291f", f.W, f.H))];
      for (var i = 0; i < 5; i++) for (var j = 0; j < 7; j++) items.push(star(f.W * (i + 0.5) / 5, f.H * (j + 0.5) / 7, 46 * u, 32 * u, 8, { fill: "", stroke: "#e7c46a", strokeWidth: 1.2 * u, opacity: 0.18, name: "Pattern" }));
      items = items.concat(crescent(f.W / 2, f.H * 0.12, 64 * u, "#e7c46a", "#0c5640"));
      items.push(centre(T("MWALIKO WA", { top: f.H * 0.22, width: f.W - 2 * m, textAlign: "center", fontFamily: "Montserrat", fontWeight: 800, fontSize: 32 * u, charSpacing: 400, fill: "#e7c46a", name: "Kicker" }), f.W));
      items.push(centre(head("MAWAIDHA\nYA [IJUMAA]", { top: f.H * 0.27, width: f.W - 2 * m, textAlign: "center", fontFamily: "Playfair Display", fontWeight: 900, fontSize: 120 * u, lineHeight: 1.02, fill: "#ffffff" }, f.H * 0.22), f.W));
      items.push(centre(T(info.tagline || "[Mada: Subira na shukrani]", { top: f.H * 0.52, width: f.W - 2 * m, textAlign: "center", fontFamily: "Cormorant Garamond", fontStyle: "italic", fontWeight: 600,
        fontSize: 52 * u, fill: "#e9dcc0", name: "Theme" }), f.W));
      var bw = f.W - 3 * m;
      items.push(rect({ left: (f.W - bw) / 2, top: f.H * 0.62, width: bw, height: f.H * 0.18, rx: 20 * u, ry: 20 * u, fill: "rgba(255,255,255,0.07)", stroke: "#e7c46a", strokeWidth: 1.5 * u, name: "Details box" }));
      items.push(centre(T("[Baada ya swala ya Ijumaa]\n" + (info.headline || "[Msikiti wa ...]"), { top: f.H * 0.65, width: bw - 60 * u, textAlign: "center", fontFamily: "Sora", fontWeight: 700,
        fontSize: 38 * u, lineHeight: 1.5, fill: "#ffffff", name: "Details" }), f.W));
      return [items.concat(footer(info, f, "#e7c46a", "#06291f"))];
    }
    async function course(info) {
      var f = FS(), u = f.u, m = f.m, items = [kit.makeBg(diag("#4338ca", "#7c3aed", f.W, f.H))];
      items.push(circle({ left: -f.W * 0.2, top: f.H * 0.62, radius: f.W * 0.5, fill: "rgba(255,255,255,0.08)", name: "Circle" }));
      items.push(T("KOZI YA MTANDAONI", { left: m, top: m, width: f.W - 2 * m, fontFamily: "Montserrat", fontWeight: 800, fontSize: 30 * u, charSpacing: 360, fill: "#c7d2fe", name: "Kicker" }));
      items.push(head("Jifunze\n[Ujuzi Mpya]\nNyumbani", { left: m, top: m + 60 * u, width: f.W - 2 * m, fontFamily: "Sora", fontWeight: 800, fontSize: 110 * u, fill: "#ffffff" }, f.H * 0.28));
      var sw = f.W - 2 * m, sh = f.H * 0.26, sy = f.H * 0.38;
      items.push(rect({ left: m, top: sy, width: sw, height: sh, rx: 26 * u, ry: 26 * u, fill: "#111827", name: "Laptop screen" }));
      var photo = await kit.photoAt(0, { x: m + 18 * u, y: sy + 18 * u, w: sw - 36 * u, h: sh - 36 * u }, 14 * u); items.push(photo);
      items.push(rect({ left: m - 30 * u, top: sy + sh, width: sw + 60 * u, height: 26 * u, rx: 13 * u, ry: 13 * u, fill: "#c7d2fe", name: "Laptop base" }));
      items = items.concat(rows(offers(info, ["[Masomo kwa video]", "[Cheti ukimaliza]", "[Msaada wa WhatsApp]"]), m, f.H * 0.7, f.W - 2 * m, 38 * u, "#ffffff", "tick", "#a3e635"));
      return [items.concat(footer(info, f, "#a3e635", "#1e1b4b"))];
    }
    async function coaching(info) {
      var f = FS(), u = f.u, m = f.m, items = [kit.makeBg("#f5f1ea")];
      items.push(rect({ left: f.W * 0.52, top: 0, width: f.W * 0.48, height: f.H, fill: "#14213d", name: "Side panel" }));
      var photo = await kit.photoAt(0, { x: f.W * 0.34, y: f.H * 0.12, w: f.W * 0.56, h: f.H * 0.48 }, 0); items.push(photo);
      items.push(T("COACHING", { left: m, top: f.H * 0.14, width: f.W * 0.3, fontFamily: "Montserrat", fontWeight: 800, fontSize: 26 * u, charSpacing: 360, fill: "#fca311", angle: 0, name: "Kicker" }));
      items.push(head("Kuza\nbiashara\nyako", { left: m, top: f.H * 0.62, width: f.W * 0.44, fontFamily: "Playfair Display", fontWeight: 900, fontSize: 96 * u, lineHeight: 1.0, fill: "#14213d" }, f.H * 0.25));
      items.push(fit(T(info.tagline || "[Vikao vya ana kwa ana na mtandaoni kwa wajasiriamali.]", { left: f.W * 0.56, top: f.H * 0.64, width: f.W * 0.38, fontSize: 30 * u, lineHeight: 1.4,
        fill: "#e5e5e5", name: "Short line" }), f.H * 0.16, 14));
      items.push(T(info.phone || "[0700 000 000]", { left: f.W * 0.56, top: f.H * 0.86, width: f.W * 0.38, fontFamily: "Sora", fontWeight: 800, fontSize: 40 * u, fill: "#fca311", name: "Phone" }));
      return [items];
    }
    async function jobs(info) {
      var f = FS(), u = f.u, m = f.m, items = [kit.makeBg("#ffffff")];
      items.push(rect({ left: 0, top: 0, width: f.W, height: f.H * 0.3, fill: "#111111", name: "Top band" }));
      items.push(T(info.headline || "[Jina la kampuni]", { left: m, top: m, width: f.W - 2 * m, fontFamily: "Sora", fontWeight: 700, fontSize: 32 * u, fill: "#ffd23f", name: "Company" }));
      items.push(head("NAFASI\nZA KAZI", { left: m, top: m + 60 * u, width: f.W - 2 * m, fontFamily: "Bebas Neue", fontWeight: 400, fontSize: 200 * u, lineHeight: 0.86, fill: "#ffffff" }, f.H * 0.22));
      items.push(T("Tunatafuta:", { left: m, top: f.H * 0.34, width: f.W - 2 * m, fontFamily: "Sora", fontWeight: 800, fontSize: 44 * u, fill: "#111111", name: "List heading" }));
      var r1 = rows(offers(info, ["[Afisa mauzo (2)]", "[Mhasibu (1)]", "[Mlinzi (2)]"]), m, f.H * 0.34 + 74 * u, f.W - 2 * m, 40 * u, "#111111", "tick", "#e5a500");
      items = items.concat(r1);
      items.push(T("Sifa:", { left: m, top: r1.bottom + 20 * u, width: f.W - 2 * m, fontFamily: "Sora", fontWeight: 800, fontSize: 40 * u, fill: "#111111", name: "List heading" }));
      items = items.concat(rows(["[Elimu ya kidato cha nne au zaidi]", "[Uzoefu wa mwaka 1]", "[Mwaminifu na mchapakazi]"], m, r1.bottom + 86 * u, f.W - 2 * m, 32 * u, "#34405a", "dot", "#e5a500"));
      items.push(rect({ left: m, top: f.H * 0.8, width: f.W - 2 * m, height: 4 * u, fill: "#ffd23f", name: "Line" }));
      items.push(T("Tuma maombi kabla ya [tarehe] · " + (info.phone || "[0700 000 000]"), { left: m, top: f.H * 0.83, width: f.W - 2 * m, fontFamily: "Sora", fontWeight: 700, fontSize: 34 * u,
        fill: "#111111", lineHeight: 1.35, name: "How to apply" }));
      return [items];
    }
    function menuList(info, f, x, y, w, ink, dots, priceInk) {
      var out = [], fs = 40 * f.u;
      priceRows(info).forEach(function (r) {
        var name = T(r[0], { left: x, top: y, width: w * 0.66, fontFamily: "Sora", fontWeight: 700, fontSize: fs, fill: ink, name: "Dish" });
        out.push(name);
        if (r[1]) out.push(T(r[1], { left: x + w * 0.62, top: y, width: w * 0.38, textAlign: "right", fontFamily: "Sora", fontWeight: 800, fontSize: fs, fill: priceInk, name: "Price" }));
        out.push(line(x, y + name.height + 14 * f.u, x + w, y + name.height + 14 * f.u, dots, 1.2, { strokeDashArray: [4, 6], name: "Dots" }));
        y += name.height + 40 * f.u;
      });
      return out;
    }
    async function menuDark(info) {
      var f = FS(), u = f.u, m = f.m, items = [kit.makeBg(kit.grad("#1c1410", "#0c0907", f.W, f.H))];
      var photo = await kit.photoAt(0, { x: f.W * 0.56, y: -f.W * 0.1, w: f.W * 0.6, h: f.W * 0.6 }, 0, true); items.push(photo);
      items.push(T(info.headline || "[Jina la mgahawa]", { left: m, top: m, width: f.W * 0.5, fontFamily: "Sora", fontWeight: 700, fontSize: 32 * u, fill: "#d9a35b", name: "Restaurant" }));
      items.push(head("MENYU", { left: m, top: m + 60 * u, width: f.W * 0.5, fontFamily: "Playfair Display", fontWeight: 900, fontSize: 170 * u, fill: "#ffffff" }, f.H * 0.16));
      items.push(T("Ladha ya nyumbani", { left: m, top: m + 260 * u, width: f.W * 0.5, fontFamily: "Great Vibes", fontSize: 64 * u, fill: "#d9a35b", name: "Script" }));
      items = items.concat(menuList(info, f, m, f.H * 0.4, f.W - 2 * m, "#f4e9dc", "#6b5443", "#d9a35b"));
      return [items.concat(footer(info, f, "#d9a35b", "#1c1410"))];
    }
    async function menuFresh(info) {
      var f = FS(), u = f.u, m = f.m, items = [kit.makeBg("#f1faee")];
      items.push(rect({ left: 0, top: 0, width: f.W, height: f.H * 0.3, fill: "#2a9d8f", name: "Top colour" }));
      var photo = await kit.photoAt(0, { x: m, y: f.H * 0.12, w: f.W - 2 * m, h: f.H * 0.26 }, 30 * u); photo.shadow = kit.shadow(30, 16, 0.25); items.push(photo);
      items.push(T(info.headline || "[Jina la mgahawa]", { left: m, top: m * 0.6, width: f.W - 2 * m, fontFamily: "Poppins", fontWeight: 800, fontSize: 52 * u, fill: "#ffffff", name: "Restaurant" }));
      items.push(T("Menyu ya leo", { left: m, top: f.H * 0.42, width: f.W - 2 * m, fontFamily: "Pacifico", fontSize: 70 * u, fill: "#e76f51", name: "Script" }));
      items = items.concat(menuList(info, f, m, f.H * 0.42 + 120 * u, f.W - 2 * m, "#264653", "#9fbfb9", "#2a9d8f"));
      return [items.concat(footer(info, f, "#264653", "#ffffff"))];
    }
    async function salon(info) {
      var f = FS(), u = f.u, m = f.m, items = [kit.makeBg(kit.grad("#fdf0f3", "#f6dbe2", f.W, f.H))];
      items.push(arch(f.W * 0.14, f.H * 0.06, f.W * 0.72, f.H * 0.5, { fill: "", stroke: "#c08a6b", strokeWidth: 3 * u, name: "Arch line" }));
      items.push(await archPhoto(0, f.W * 0.17, f.H * 0.08, f.W * 0.66, f.H * 0.47));
      items.push(centre(T(info.headline || "[Jina la saluni]", { top: f.H * 0.6, width: f.W - 2 * m, textAlign: "center", fontFamily: "Great Vibes", fontSize: 110 * u, fill: "#9c4a5e", name: "Salon name" }), f.W));
      items.push(centre(T("SALUNI · UREMBO · SPA", { top: f.H * 0.7, width: f.W - 2 * m, textAlign: "center", fontFamily: "Montserrat", fontWeight: 800, fontSize: 28 * u, charSpacing: 400, fill: "#c08a6b", name: "Kicker" }), f.W));
      var list = offers(info, ["[Kusuka]", "[Kucha]", "[Make-up]", "[Massage]"]);
      items.push(centre(fit(T(list.join("  ·  "), { top: f.H * 0.76, width: f.W - 2 * m, textAlign: "center", fontFamily: "Cormorant Garamond", fontWeight: 600, fontSize: 46 * u, fill: "#5a2a36", name: "Services" }), f.H * 0.1, 16), f.W));
      return [items.concat(footer(info, f, "#9c4a5e", "#ffffff"))];
    }
    async function property(info) {
      var f = FS(), u = f.u, m = f.m, items = [kit.makeBg("#ffffff")];
      items.push(await kit.photoAt(0, { x: 0, y: 0, w: f.W, h: f.H * 0.48 }, 0));
      items.push(rect({ left: m, top: f.H * 0.42, width: f.W * 0.62, height: 120 * u, fill: "#0f3d3e", name: "Label box" }));
      items.push(T("INAPANGISHWA", { left: m + 34 * u, top: f.H * 0.42 + 26 * u, width: f.W * 0.56, fontFamily: "Bebas Neue", fontSize: 84 * u, fill: "#ffffff", name: "Label" }));
      items.push(head(info.tagline || "[Nyumba ya vyumba 3, Mbezi Beach]", { left: m, top: f.H * 0.56, width: f.W - 2 * m, fontFamily: "Sora", fontWeight: 800, fontSize: 64 * u, fill: "#0f3d3e" }, f.H * 0.12));
      items = items.concat(rows(offers(info, ["[Vyumba 3 vya kulala]", "[Maji na umeme wakati wote]", "[Parking ya magari 2]", "[Ulinzi saa 24]"]), m, f.H * 0.7, f.W * 0.6, 34 * u, "#1f2937", "tick", "#0f766e"));
      items.push(rect({ left: f.W * 0.66, top: f.H * 0.7, width: f.W * 0.28, height: 170 * u, rx: 20 * u, ry: 20 * u, fill: "#f2c94c", name: "Price box" }));
      items.push(T(lines(info.prices)[0] || "[TSh 800,000 / mwezi]", { left: f.W * 0.68, top: f.H * 0.7 + 30 * u, width: f.W * 0.24, textAlign: "center", fontFamily: "Sora", fontWeight: 800,
        fontSize: 36 * u, fill: "#0f3d3e", name: "Price" }));
      return [items.concat(footer(info, f, "#0f3d3e", "#ffffff"))];
    }
    async function party(info) {
      var f = FS(), u = f.u, m = f.m, items = [kit.makeBg("#090418")];
      items.push(glow(f.W * 0.2, f.H * 0.25, f.W * 0.6, "#ff2fd1", 0.5), glow(f.W * 0.85, f.H * 0.6, f.W * 0.6, "#00e0ff", 0.45));
      var photo = await kit.photoAt(0, { x: f.W * 0.15, y: f.H * 0.1, w: f.W * 0.7, h: f.W * 0.7 }, 0, true); photo.opacity = 0.9; items.push(photo);
      items.push(centre(head("[PARTY]\nYA MWAKA", { top: f.H * 0.56, width: f.W - 2 * m, textAlign: "center", fontFamily: "Bebas Neue", fontWeight: 400, fontSize: 200 * u, lineHeight: 0.86, fill: "#ffffff",
        shadow: new fabric.Shadow({ color: "#ff2fd1", blur: 40 * u, offsetX: 0, offsetY: 0 }) }, f.H * 0.24), f.W));
      items.push(centre(T("[DJ · Vinywaji · Zawadi]\n[Jumamosi, saa 2 usiku]", { top: f.H * 0.8, width: f.W - 2 * m, textAlign: "center", fontFamily: "Sora", fontWeight: 700, fontSize: 38 * u,
        lineHeight: 1.4, fill: "#e8dcff", name: "Details" }), f.W));
      return [items.concat(footer(info, f, "#ff2fd1", "#ffffff"))];
    }
    var FLYER = [
      { id: "school", label: "Nafasi za masomo", group: "school", build: school },
      { id: "kids", label: "Shule ya awali", group: "school", build: kids },
      { id: "tuition", label: "Tuition", group: "school", build: tuition },
      { id: "church-event", label: "Kongamano", group: "faith", build: churchEvent },
      { id: "church-service", label: "Ibada ya Jumapili", group: "faith", build: churchService },
      { id: "mosque", label: "Mawaidha", group: "faith", build: mosque },
      { id: "course", label: "Kozi ya mtandaoni", group: "work", build: course },
      { id: "coaching", label: "Coaching", group: "work", build: coaching },
      { id: "jobs", label: "Nafasi za kazi", group: "work", build: jobs },
      { id: "menu-dark", label: "Menyu nyeusi", group: "business", build: menuDark },
      { id: "menu-fresh", label: "Menyu ya kijani", group: "business", build: menuFresh },
      { id: "salon", label: "Saluni", group: "business", build: salon },
      { id: "property", label: "Nyumba", group: "business", build: property },
      { id: "party", label: "Party", group: "business", build: party }
    ];

    // ================================================================ EVENT CARDS (uses the shared event words)
    function ek() { return Math.min(1, kit.H() / 1494) * (kit.W() / 1080) * (kit.H() < kit.W() * 1.2 ? 0.72 : 1); }
    var EVENT = [
      { id: "arch", label: "Tao (save the date)", build: async function (info) {
        var W = kit.W(), H = kit.H(), s = kit.safe(), items = [kit.makeBg("#f6efe7")];
        items.push(arch(W * 0.12, H * 0.08, W * 0.76, H * 0.84, { fill: "#fffaf4", stroke: "#b08968", strokeWidth: 2.5, name: "Arch" }));
        items.push(arch(W * 0.15, H * 0.1, W * 0.7, H * 0.8, { fill: "", stroke: "#d6c1a8", strokeWidth: 1.2, name: "Arch line" }));
        var k = ek();
        return [items.concat(h.fillBody(info, { accent: "#9c6b45", ink: "#4a3426", names: "#7f5539", muted: "#8a7060" },
          { x: W * 0.2, w: W * 0.6, y: H * 0.3, k: k, max: k * 1.3 }, H * 0.32, H * 0.88))];
      } },
      { id: "photo-date", label: "Picha na tarehe", build: async function (info) {
        var W = kit.W(), H = kit.H(), items = [kit.makeBg("#ffffff")], ph = H * 0.46;
        items.push(await kit.photoAt(0, { x: 0, y: 0, w: W, h: ph }, 0));
        items.push(rect({ left: 0, top: ph - 6, width: W, height: 12, fill: "#c9a227", name: "Gold line" }));
        var k = ek() * 0.82;
        return [items.concat(h.fillBody(info, { accent: "#a07d16", ink: "#2b2b2b", names: "#1f2937", muted: "#6b7280", script: "Great Vibes" },
          { x: kit.safe() + 40, w: W - 2 * kit.safe() - 80, y: ph + 40, k: k, max: k * 1.25 }, ph + 30, H - kit.safe() - 20))];
      } },
      { id: "balloons", label: "Puto za watoto", build: async function (info) {
        var W = kit.W(), H = kit.H(), u = W / 1080, items = [kit.makeBg(kit.grad("#e0f7ff", "#fff4e0"))];
        items = items.concat(balloon(W * 0.16, H * 0.14, 70 * u, "#ff6b9a"), balloon(W * 0.3, H * 0.09, 56 * u, "#ffd23f"), balloon(W * 0.74, H * 0.1, 64 * u, "#4cc9f0"),
          balloon(W * 0.86, H * 0.17, 54 * u, "#7bd389"));
        items = items.concat(confetti(30, ["#ff6b9a", "#ffd23f", "#4cc9f0", "#7bd389"], { x: 0, y: H * 0.8, w: W, h: H * 0.18 }, 31, { size: 14 * u }));
        var k = ek();
        return [items.concat(h.fillBody(info, { accent: "#ef476f", ink: "#073b4c", names: "#ef476f", muted: "#3d5a80", script: "Pacifico" },
          { x: W * 0.12, w: W * 0.76, y: H * 0.36, k: k, max: k * 1.3 }, H * 0.38, H * 0.82))];
      } },
      { id: "glam", label: "Nyeusi na dhahabu", build: async function (info) {
        var W = kit.W(), H = kit.H(), u = W / 1080, items = [kit.makeBg(kit.grad("#1b1b1b", "#050505"))];
        items = items.concat(confetti(46, ["#e7c46a", "#fff1c1", "#b8892b"], { x: 0, y: 0, w: W, h: H }, 41, { size: 10 * u, stars: true }));
        items = items.concat(balloon(W * 0.15, H * 0.12, 60 * u, "#c9a227"), balloon(W * 0.85, H * 0.12, 60 * u, "#1f1f1f"));
        var k = ek();
        return [items.concat(h.fillBody(info, { accent: "#e7c46a", ink: "#f2e6c8", names: "#e7c46a", muted: "#c9b991" },
          { x: W * 0.12, w: W * 0.76, y: H * 0.3, k: k, max: k * 1.35 }, H * 0.3, H * 0.88))];
      } },
      { id: "boho", label: "Boho", build: async function (info) {
        var W = kit.W(), H = kit.H(), items = [kit.makeBg("#f4e3d3")];
        items.push(circle({ left: W * 0.5 - W * 0.2, top: H * 0.9 - W * 0.12, radius: W * 0.2, fill: "#d98b5f", name: "Sun" }));
        items.push(arch(-W * 0.12, H * 0.88, W * 0.42, H * 0.3, { fill: "#c0673f", name: "Arch" }), arch(W * 0.7, H * 0.9, W * 0.42, H * 0.3, { fill: "#a44a2a", name: "Arch" }));
        items.push(arch(W * 0.06, H * 0.05, W * 0.88, H * 0.82, { fill: "", stroke: "#a44a2a", strokeWidth: 2, name: "Arch line" }));
        var k = ek();
        return [items.concat(h.fillBody(info, { accent: "#a44a2a", ink: "#4a2a1a", names: "#a44a2a", muted: "#7a5a46" },
          { x: W * 0.14, w: W * 0.72, y: H * 0.26, k: k, max: k * 1.3 }, H * 0.22, H * 0.8))];
      } },
      { id: "deco", label: "Art deco", build: async function (info) {
        var W = kit.W(), H = kit.H(), s = kit.safe() + 30, gold = "#c9a227", items = [kit.makeBg("#0d0d0d")];
        items.push(poly([{ x: W / 2, y: s }, { x: W - s, y: s + 120 }, { x: W - s, y: H - s - 120 }, { x: W / 2, y: H - s }, { x: s, y: H - s - 120 }, { x: s, y: s + 120 }],
          { fill: "", stroke: gold, strokeWidth: 2.5, name: "Frame" }));
        items.push(poly([{ x: W / 2, y: s + 22 }, { x: W - s - 20, y: s + 132 }, { x: W - s - 20, y: H - s - 132 }, { x: W / 2, y: H - s - 22 }, { x: s + 20, y: H - s - 132 }, { x: s + 20, y: s + 132 }],
          { fill: "", stroke: gold, strokeWidth: 1, opacity: 0.7, name: "Frame" }));
        var k = ek();
        return [items.concat(h.fillBody(info, { accent: gold, ink: "#efe6cf", names: gold, muted: "#bfb39a" },
          { x: s + 80, w: W - 2 * s - 160, y: s + 160, k: k, max: k * 1.35 }, s + 170, H - s - 170))];
      } },
      { id: "garden", label: "Bustani", build: async function (info) {
        var W = kit.W(), H = kit.H(), items = [kit.makeBg("#fbfdf8")];
        var leaf = "M0 60 C 60 0 140 0 200 60 C 140 40 60 40 0 60 Z";
        [[0.0, 0.02, -30], [0.12, -0.02, 20], [0.78, 0.03, 160], [0.62, -0.01, 200], [0.02, 0.86, -60], [0.8, 0.88, 120], [0.66, 0.92, 170]].forEach(function (p, i) {
          items.push(new fabric.Path(leaf, { left: W * p[0], top: H * p[1], fill: i % 2 ? "#5b8c5a" : "#8fb996", angle: p[2], scaleX: 1.2 * W / 1080, scaleY: 1.2 * W / 1080, opacity: 0.9, name: "Leaf" }));
        });
        items.push(rect({ left: W * 0.1, top: H * 0.12, width: W * 0.8, height: H * 0.76, fill: "", stroke: "#5b8c5a", strokeWidth: 1.5, name: "Frame" }));
        var k = ek();
        return [items.concat(h.fillBody(info, { accent: "#4f7a4e", ink: "#2f3e2e", names: "#3f6b3e", muted: "#6b7d69" },
          { x: W * 0.16, w: W * 0.68, y: H * 0.2, k: k, max: k * 1.3 }, H * 0.18, H * 0.84))];
      } },
      { id: "monogram", label: "Herufi za mwanzo", build: async function (info) {
        var W = kit.W(), H = kit.H(), u = W / 1080, items = [kit.makeBg(kit.grad("#13294b", "#0a1628"))];
        var ew = h.eventWords(info), ini = (ew.names || "J & A").split(/\s*(?:&|na|and)\s*/i).map(function (x) { return (x.trim()[0] || "").toUpperCase(); }).filter(Boolean).join(" & ");
        items.push(circle({ left: W / 2 - 110 * u, top: H * 0.07, radius: 110 * u, fill: "", stroke: "#d9c08a", strokeWidth: 2.5, name: "Monogram ring" }));
        items.push(centre(T(ini || "J & A", { top: H * 0.07 + 62 * u, width: 300 * u, textAlign: "center", fontFamily: "Cormorant Garamond", fontWeight: 600, fontSize: 84 * u, fill: "#d9c08a", name: "Monogram" }), W));
        var k = ek();
        return [items.concat(h.fillBody(info, { accent: "#d9c08a", ink: "#eef2f8", names: "#d9c08a", muted: "#aab6c8" },
          { x: W * 0.12, w: W * 0.76, y: H * 0.3, k: k, max: k * 1.3 }, H * 0.26, H * 0.92))];
      } }
    ];

    // ================================================================ CERTIFICATES (A4 landscape and any size)
    var CERT_WORDS = {
      sw: { title: "CHETI CHA KUHITIMU", given: "Cheti hiki kinatolewa kwa", sign: "Sahihi", date: "Tarehe" },
      en: { title: "CERTIFICATE OF COMPLETION", given: "This certificate is presented to", sign: "Signature", date: "Date" }
    };
    function certWords(info) {
      var L = CERT_WORDS[info.lang === "en" ? "en" : "sw"];
      return { title: info.title || L.title, given: L.given, person: info.person || "[Jina la mpokeaji]",
        reason: info.reason || (info.lang === "en" ? "[for successfully completing the course in ...]" : "[kwa kuhitimu kwa mafanikio mafunzo ya ...]"),
        org: info.org || bizName(), date: info.date || "[Tarehe]", L: L,
        signs: [[info.signer1 || "[Jina]", info.role1 || "[Mkurugenzi]"], [info.signer2 || "[Jina]", info.role2 || "[Mkufunzi]"]] };
    }
    function seal(cx, cy, r, fill, ink, label) {
      return [star(cx, cy, r, r * 0.88, 24, { fill: fill, name: "Seal" }), circle({ left: cx - r * 0.72, top: cy - r * 0.72, radius: r * 0.72, fill: "", stroke: ink, strokeWidth: 2, name: "Seal ring" }),
        text(label || "★", { left: cx - r * 0.6, top: cy - r * 0.24, width: r * 1.2, textAlign: "center", fontFamily: "Sora", fontWeight: 800, fontSize: r * 0.4, fill: ink, name: "Seal text" })];
    }
    // The words of a certificate, centred between left and right, starting at top.
    function certBody(cw, st, x, w, top, bottom, u) {
      var out = [], y = top;
      var t = fit(text(cw.title, { left: x, top: y, width: w, textAlign: "center", fontFamily: st.titleFont || "Cormorant Garamond", fontWeight: st.titleWeight || 600,
        fontSize: (st.titleSize || 76) * u, charSpacing: st.titleSpacing == null ? 200 : st.titleSpacing, fill: st.accent, lineHeight: 1.05, name: "Title" }), 170 * u, 22);
      out.push(t); y += t.height + 30 * u;
      out.push(text(cw.given, { left: x, top: y, width: w, textAlign: "center", fontSize: 30 * u, fontStyle: "italic", fontFamily: "Cormorant Garamond", fontWeight: 600, fill: st.muted, name: "Given to" }));
      y += 70 * u;
      var p = fit(text(cw.person, { left: x, top: y, width: w, textAlign: "center", fontFamily: st.nameFont || "Great Vibes", fontWeight: st.nameWeight || 400, fontSize: (st.nameSize || 130) * u,
        fill: st.name, lineHeight: 1.05, name: "Person" }), 170 * u, 30);
      out.push(p); y += p.height + 10 * u;
      out.push(rect({ left: x + w * 0.22, top: y, width: w * 0.56, height: 2 * u, fill: st.accent, name: "Line" })); y += 30 * u;
      var r = fit(text(cw.reason, { left: x + w * 0.08, top: y, width: w * 0.84, textAlign: "center", fontSize: 32 * u, lineHeight: 1.4, fill: st.ink, name: "Reason" }), 120 * u, 14);
      out.push(r);
      var sy = bottom - 110 * u, sw = w * 0.3;
      cw.signs.forEach(function (sg, i) {
        var sx = i ? x + w - sw : x;
        out.push(rect({ left: sx, top: sy, width: sw, height: 2 * u, fill: st.ink, name: "Signature line" }));
        out.push(text(sg[0] + "\n" + sg[1], { left: sx, top: sy + 12 * u, width: sw, textAlign: "center", fontSize: 24 * u, lineHeight: 1.3, fill: st.muted, name: "Signer" }));
      });
      out.push(text(cw.L.date + ": " + cw.date + "\n" + cw.org, { left: x + w * 0.35, top: sy + 12 * u, width: w * 0.3, textAlign: "center", fontSize: 24 * u, lineHeight: 1.3, fontWeight: 600,
        fill: st.ink, name: "Date and issuer" }));
      return out;
    }
    function CS() { var W = kit.W(), H = kit.H(); return { W: W, H: H, u: Math.min(W / 1527, H / 1080) }; }
    var CERTIFICATE = [
      { id: "classic", label: "Dhahabu ya kale", build: async function (info) {
        var c = CS(), W = c.W, H = c.H, u = c.u, gold = "#b8892b", items = [kit.makeBg(kit.grad("#fffaf0", "#f4ead2"))];
        items.push(rect({ left: 40 * u, top: 40 * u, width: W - 80 * u, height: H - 80 * u, fill: "", stroke: gold, strokeWidth: 10 * u, name: "Frame" }));
        items.push(rect({ left: 66 * u, top: 66 * u, width: W - 132 * u, height: H - 132 * u, fill: "", stroke: gold, strokeWidth: 2 * u, name: "Frame" }));
        [[90, 90, false, false], [W / u - 90, 90, true, false], [90, H / u - 90, false, true], [W / u - 90, H / u - 90, true, true]].forEach(function (p) {
          items.push(h.flourish(p[0] * u, p[1] * u, 120 * u, gold, p[2], p[3]));
        });
        items = items.concat(seal(W / 2, H - 300 * u, 70 * u, "#c8102e", "#ffe7a8"));
        return [items.concat(certBody(certWords(info), { accent: gold, ink: "#3b2e1e", muted: "#7a6a58", name: "#8a5a12" }, 200 * u, W - 400 * u, 150 * u, H - 120 * u, u))];
      } },
      { id: "navy", label: "Bluu ya kisasa", build: async function (info) {
        var c = CS(), W = c.W, H = c.H, u = c.u, items = [kit.makeBg("#ffffff")];
        items.push(rect({ left: 0, top: 0, width: 300 * u, height: H, fill: kit.grad("#123a7a", "#0a2245", 300 * u, H), name: "Side band" }));
        items.push(poly([{ x: 300 * u, y: 0 }, { x: 380 * u, y: 0 }, { x: 300 * u, y: 160 * u }], { fill: "#f5a623", name: "Corner" }));
        items = items.concat(seal(150 * u, H / 2, 100 * u, "#f5a623", "#0a2245"));
        return [items.concat(certBody(certWords(info), { accent: "#0a2245", ink: "#1f2937", muted: "#5a667e", name: "#123a7a", titleFont: "Sora", titleWeight: 800, titleSize: 62, titleSpacing: 120,
          nameFont: "Playfair Display", nameWeight: 900, nameSize: 96 }, 400 * u, W - 500 * u, 120 * u, H - 110 * u, u))];
      } },
      { id: "green", label: "Utepe wa kijani", build: async function (info) {
        var c = CS(), W = c.W, H = c.H, u = c.u, items = [kit.makeBg("#fbfdf9")];
        items.push(poly([{ x: 0, y: 0 }, { x: 420 * u, y: 0 }, { x: 0, y: 300 * u }], { fill: "#1b6f4f", name: "Corner" }));
        items.push(poly([{ x: 0, y: 0 }, { x: 300 * u, y: 0 }, { x: 0, y: 210 * u }], { fill: "#d9b46a", name: "Corner" }));
        items.push(poly([{ x: W, y: H }, { x: W - 420 * u, y: H }, { x: W, y: H - 300 * u }], { fill: "#1b6f4f", name: "Corner" }));
        items.push(poly([{ x: W, y: H }, { x: W - 300 * u, y: H }, { x: W, y: H - 210 * u }], { fill: "#d9b46a", name: "Corner" }));
        return [items.concat(certBody(certWords(info), { accent: "#1b6f4f", ink: "#24352d", muted: "#5f7468", name: "#1b6f4f" }, 220 * u, W - 440 * u, 140 * u, H - 110 * u, u))];
      } },
      { id: "kids", label: "Nyota za watoto", build: async function (info) {
        var c = CS(), W = c.W, H = c.H, u = c.u, items = [kit.makeBg("#fffaf0")];
        items.push(rect({ left: 30 * u, top: 30 * u, width: W - 60 * u, height: H - 60 * u, rx: 40 * u, ry: 40 * u, fill: "", stroke: "#4cc9f0", strokeWidth: 16 * u, strokeDashArray: [40 * u, 20 * u], name: "Frame" }));
        items = items.concat(confetti(26, ["#ff6b9a", "#ffd23f", "#4cc9f0", "#7bd389"], { x: 80 * u, y: 66 * u, w: W - 160 * u, h: 50 * u }, 51, { size: 20 * u, stars: true }));
        return [items.concat(certBody(certWords(info), { accent: "#ef476f", ink: "#073b4c", muted: "#3d5a80", name: "#118ab2", titleFont: "Pacifico", titleWeight: 400, titleSize: 80, titleSpacing: 0,
          nameFont: "Poppins", nameWeight: 800, nameSize: 100 }, 180 * u, W - 360 * u, 190 * u, H - 100 * u, u))];
      } },
      { id: "award", label: "Tuzo", build: async function (info) {
        var c = CS(), W = c.W, H = c.H, u = c.u, gold = "#e7c46a", items = [kit.makeBg(kit.grad("#1a1a1a", "#000000"))];
        items.push(rect({ left: 50 * u, top: 50 * u, width: W - 100 * u, height: H - 100 * u, fill: "", stroke: gold, strokeWidth: 3 * u, name: "Frame" }));
        items = items.concat(rays(W / 2, -60 * u, 18, H * 0.7, gold, 0.05, Math.PI, 0));
        items = items.concat(seal(W / 2, 170 * u, 80 * u, gold, "#1a1a1a", "TUZO"));
        var cw = certWords(info); if (!info.title) cw.title = info.lang === "en" ? "CERTIFICATE OF AWARD" : "CHETI CHA TUZO";
        return [items.concat(certBody(cw, { accent: gold, ink: "#f2e6c8", muted: "#c9b991", name: gold }, 200 * u, W - 400 * u, 290 * u, H - 110 * u, u))];
      } },
      { id: "completion", label: "Kisasa safi", build: async function (info) {
        var c = CS(), W = c.W, H = c.H, u = c.u, items = [kit.makeBg("#f8fafc")];
        items.push(rect({ left: 0, top: H - 60 * u, width: W, height: 60 * u, fill: "#0f172a", name: "Bottom bar" }));
        items.push(rect({ left: 0, top: H - 60 * u, width: W * 0.4, height: 60 * u, fill: "#14b8a6", name: "Bottom bar accent" }));
        items.push(rect({ left: W / 2 - 60 * u, top: 90 * u, width: 120 * u, height: 10 * u, rx: 5 * u, ry: 5 * u, fill: "#14b8a6", name: "Accent" }));
        return [items.concat(certBody(certWords(info), { accent: "#0f172a", ink: "#334155", muted: "#64748b", name: "#0f766e", titleFont: "Montserrat", titleWeight: 800, titleSize: 58, titleSpacing: 260,
          nameFont: "Sora", nameWeight: 800, nameSize: 92 }, 160 * u, W - 320 * u, 140 * u, H - 150 * u, u))];
      } },
      { id: "appreciation", label: "Shukrani", build: async function (info) {
        var c = CS(), W = c.W, H = c.H, u = c.u, gold = "#d9b46a", items = [kit.makeBg(kit.grad("#5a1426", "#2a0812"))];
        items.push(rect({ left: 46 * u, top: 46 * u, width: W - 92 * u, height: H - 92 * u, fill: "", stroke: gold, strokeWidth: 2.5 * u, name: "Frame" }));
        items = items.concat(h.ornament(W / 2, 110 * u, 400 * u, gold));
        var cw = certWords(info); if (!info.title) cw.title = info.lang === "en" ? "CERTIFICATE OF APPRECIATION" : "CHETI CHA SHUKRANI";
        return [items.concat(certBody(cw, { accent: gold, ink: "#f6e9d4", muted: "#d9c4a5", name: gold }, 200 * u, W - 400 * u, 160 * u, H - 110 * u, u))];
      } },
      { id: "geometric", label: "Pembetatu", build: async function (info) {
        var c = CS(), W = c.W, H = c.H, u = c.u, items = [kit.makeBg("#ffffff")];
        var r = seeded(61);
        for (var i = 0; i < 9; i++) {
          var x = i * 70 * u, y = 0, s2 = (60 + r() * 60) * u;
          items.push(poly([{ x: x, y: y }, { x: x + s2, y: y }, { x: x + s2 / 2, y: y + s2 }], { fill: i % 2 ? "#0e7490" : "#22d3ee", opacity: 0.85, name: "Triangle" }));
          items.push(poly([{ x: W - x, y: H }, { x: W - x - s2, y: H }, { x: W - x - s2 / 2, y: H - s2 }], { fill: i % 2 ? "#0e7490" : "#f59e0b", opacity: 0.85, name: "Triangle" }));
        }
        var cw = certWords(info); if (!info.title) cw.title = info.lang === "en" ? "CERTIFICATE OF PARTICIPATION" : "CHETI CHA USHIRIKI";
        return [items.concat(certBody(cw, { accent: "#0e7490", ink: "#1f2937", muted: "#6b7280", name: "#0e7490", titleFont: "Sora", titleWeight: 800, titleSize: 60, titleSpacing: 140 },
          180 * u, W - 360 * u, 190 * u, H - 160 * u, u))];
      } }
    ];
    var CERT_FIELDS = [["lang", "Language", "lang"], ["title", "Title (e.g. CHETI CHA KUHITIMU)"], ["person", "Name of the person"],
      ["reason", "What it is for", "area"], ["org", "Given by (school, company)"], ["date", "Date"],
      ["signer1", "First signature: name"], ["role1", "First signature: title"], ["signer2", "Second signature: name"], ["role2", "Second signature: title"]];
    function certDefaults() {
      return { lang: "sw", title: "", person: "", reason: "", org: bizName(), date: "", signer1: "", role1: "", signer2: "", role2: "" };
    }

    return { poster: POSTER, flyer: FLYER, event: EVENT, certificate: CERTIFICATE, certFields: CERT_FIELDS, certDefaults: certDefaults };
  };
})();
