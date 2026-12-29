/* Templates for flyers, business cards, the business profile and event cards (DEC-038).
   design-studio.js calls window.dsKinds(kit) once Fabric and the fonts are ready. Every template returns a list of
   pages, and each page is a list of Fabric objects. Texts come only from the business's own facts (kit.D.biz) or from
   what the owner types in the Details tab (info); anything else is a placeholder in [brackets] for them to change. */
(function () {
  "use strict";

  window.dsKinds = function (kit) {
    var fabric = kit.fabric, C = kit.colors, mix = kit.mix;
    var text = kit.text, button = kit.button, pill = kit.pill;

    // ---------------------------------------------------------------- small helpers
    function rect(o) { return new fabric.Rect(Object.assign({ left: 0, top: 0, width: 100, height: 100, fill: C.BRAND }, o)); }
    function circle(o) { return new fabric.Circle(Object.assign({ left: 0, top: 0, radius: 50, fill: C.GOLD }, o)); }
    function line(x1, y1, x2, y2, color, width, o) {
      return new fabric.Line([x1, y1, x2, y2], Object.assign({ stroke: color, strokeWidth: width || 2, name: "Line" }, o || {}));
    }
    // Shrink a text box until it fits a height.
    function fit(tb, maxH, minSize) {
      for (var i = 0; i < 30 && tb.height > maxH && tb.fontSize > (minSize || 14); i++) {
        tb.set("fontSize", tb.fontSize * 0.93);
        tb.initDimensions();
      }
      return tb;
    }
    function lines(value) {
      return String(value || "").split(/\n+/).map(function (s) { return s.trim(); }).filter(Boolean);
    }
    function clip(value, n) { value = String(value || "").trim(); return value.length > n ? value.slice(0, n - 1).replace(/\s+\S*$/, "") + "…" : value; }
    function sentences(value, n) {
      var parts = String(value || "").replace(/\s+/g, " ").trim().split(/(?<=[.!?])\s+/), out = "";
      for (var i = 0; i < parts.length; i++) { if ((out + " " + parts[i]).trim().length > n) break; out = (out + " " + parts[i]).trim(); }
      return out || clip(value, n);
    }
    // Join items with dots while they fit, never cutting one in half.
    function shortList(items, n) {
      var out = "";
      (items || []).some(function (x) { var next = out ? out + " · " + x : x; if (next.length > n) return true; out = next; return false; });
      return out;
    }
    function initials(name) { return kit.initials(name); }
    function onDark(color) { return kit.lum(color) < 0.35; }

    // A diamond with two lines, used on event cards.
    function ornament(cx, cy, w, color) {
      var d = 18;
      return [
        line(cx - w / 2, cy, cx - d * 1.6, cy, color, 2, { name: "Ornament" }),
        line(cx + d * 1.6, cy, cx + w / 2, cy, color, 2, { name: "Ornament" }),
        new fabric.Rect({ left: cx, top: cy, width: d, height: d, angle: 45, originX: "center", originY: "center", fill: "rgba(0,0,0,0)",
          stroke: color, strokeWidth: 2, name: "Ornament" }),
        circle({ left: cx, top: cy, radius: 4, originX: "center", originY: "center", fill: color, name: "Ornament" })
      ];
    }
    // A leafy corner made of curves, for event cards.
    function flourish(x, y, size, color, flipX, flipY) {
      var p = "M0 0 C 40 10 70 40 80 90 M0 0 C 10 40 40 70 90 80 M30 12 C 38 22 40 30 36 40 M12 30 C 22 38 30 40 40 36 " +
        "M58 40 C 70 44 78 54 78 66 M40 58 C 44 70 54 78 66 78";
      return new fabric.Path(p, { left: x, top: y, fill: "", stroke: color, strokeWidth: 2.2, strokeLineCap: "round",
        scaleX: (flipX ? -1 : 1) * size / 90, scaleY: (flipY ? -1 : 1) * size / 90, originX: flipX ? "right" : "left",
        originY: flipY ? "bottom" : "top", name: "Flourish" });
    }
    function check(x, y, s, color) {
      return new fabric.Path("M2 11 L8 17 L20 4", { left: x, top: y, fill: "", stroke: color, strokeWidth: 3.2,
        strokeLineCap: "round", strokeLineJoin: "round", scaleX: s / 22, scaleY: s / 22, name: "Tick" });
    }
    function dot(x, y, r, color) { return circle({ left: x, top: y, radius: r, fill: color, name: "Dot" }); }

    function phoneDigits(p) {
      var d = String(p || "").replace(/[^\d]/g, "");
      if (d.length === 10 && d[0] === "0") d = "255" + d.slice(1);
      return d;
    }
    function qrTarget(info) {
      if (info.qr) return info.qr;
      if (info.website) return /^https?:\/\//i.test(info.website) ? info.website : "https://" + info.website;
      var d = phoneDigits(info.phone);
      return d.length >= 9 ? "https://wa.me/" + d : "";
    }

    // ---------------------------------------------------------------- words in two languages
    var WORDS = {
      sw: { about: "Kuhusu Sisi", services: "Huduma Zetu", why: "Kwa Nini Sisi", contact: "Wasiliana Nasi", profile: "WASIFU WA KAMPUNI",
        vision: "Dira Yetu", mission: "Dhamira Yetu", visionText: "[Andika dira ya kampuni yako hapa: unataka kufika wapi.]",
        missionText: "[Andika dhamira yako hapa: unachofanya kila siku kwa wateja wako.]",
        point: ["[Sababu ya kwanza wateja wakuchague]", "[Sababu ya pili, kwa mfano uzoefu wako]", "[Sababu ya tatu, kwa mfano bei au ubora]"],
        serviceText: "[Maelezo mafupi ya huduma hii]", aboutText: "[Eleza biashara yako kwa sentensi mbili au tatu: unachofanya, kwa ajili ya nani na tangu lini.]",
        offerHead: "Huduma zetu", priceHead: "Huduma na Bei", call: "Piga simu", visit: "Tutembelee", thanks: "Asante kwa kutuchagua",
        cta: "Wasiliana nasi leo", gallery: "Kazi zetu", special: "OFA MAALUM", hours: "Muda wa kazi", price: "[Bei]" },
      en: { about: "About Us", services: "Our Services", why: "Why Choose Us", contact: "Contact Us", profile: "COMPANY PROFILE",
        vision: "Our Vision", mission: "Our Mission", visionText: "[Write your company's vision here: where you want to go.]",
        missionText: "[Write your mission here: what you do every day for your customers.]",
        point: ["[First reason customers choose you]", "[Second reason, for example your experience]", "[Third reason, for example price or quality]"],
        serviceText: "[A short description of this service]", aboutText: "[Describe your business in two or three sentences: what you do, for whom and since when.]",
        offerHead: "Our services", priceHead: "Services and Prices", call: "Call", visit: "Visit us", thanks: "Thank you for choosing us",
        cta: "Contact us today", gallery: "Our work", special: "SPECIAL OFFER", hours: "Opening hours", price: "[Price]" }
    };
    function W_(lang) { return WORDS[lang] || WORDS.sw; }

    var EVENTS = {
      wedding: { sw: ["MWALIKO WA HARUSI", "wanayo furaha kukualika kwenye sherehe ya harusi ya watoto wao", "Unakaribishwa kwenye sherehe ya harusi ya"],
        en: ["WEDDING INVITATION", "request the pleasure of your company at the wedding of", "You are invited to the wedding of"] },
      sendoff: { sw: ["MWALIKO WA SEND-OFF", "wanayo furaha kukualika kwenye sherehe ya kumuaga binti yao", "Unakaribishwa kwenye sherehe ya send-off ya"],
        en: ["SEND-OFF INVITATION", "invite you to the send-off party of their daughter", "You are invited to the send-off party of"] },
      kitchen: { sw: ["KITCHEN PARTY", "wanakukaribisha kwenye kitchen party ya", "Unakaribishwa kwenye kitchen party ya"],
        en: ["KITCHEN PARTY", "invite you to the kitchen party of", "You are invited to the kitchen party of"] },
      pledge: { sw: ["KADI YA MCHANGO", "wanakuomba kuchangia kufanikisha sherehe ya", "Unaombwa kuchangia kufanikisha sherehe ya"],
        en: ["PLEDGE CARD", "kindly ask for your contribution towards the celebration of", "You are kindly asked to contribute towards the celebration of"] },
      birthday: { sw: ["SIKU YA KUZALIWA", "wanakukaribisha kusherehekea siku ya kuzaliwa ya", "Unakaribishwa kusherehekea siku ya kuzaliwa ya"],
        en: ["BIRTHDAY PARTY", "invite you to celebrate the birthday of", "You are invited to celebrate the birthday of"] },
      graduation: { sw: ["MAHAFALI", "wanakukaribisha kwenye sherehe ya mahafali ya", "Unakaribishwa kwenye sherehe ya mahafali ya"],
        en: ["GRADUATION PARTY", "invite you to the graduation party of", "You are invited to the graduation party of"] },
      savedate: { sw: ["SAVE THE DATE", "wanakuomba utunze tarehe ya sherehe ya", "Tunza tarehe ya sherehe ya"],
        en: ["SAVE THE DATE", "ask you to save the date for the celebration of", "Save the date for the celebration of"] },
      other: { sw: ["MWALIKO", "wanakukaribisha kwenye sherehe ya", "Unakaribishwa kwenye sherehe ya"],
        en: ["INVITATION", "invite you to the celebration of", "You are invited to the celebration of"] }
    };
    var EVENT_LABELS = { sw: { date: "Tarehe", time: "Muda", venue: "Mahali", rsvp: "Thibitisha", pledge: "Michango kwa" },
      en: { date: "Date", time: "Time", venue: "Venue", rsvp: "RSVP", pledge: "Send to" } };
    function eventWords(info) {
      var lang = info.lang === "en" ? "en" : "sw", ev = (EVENTS[info.type] || EVENTS.wedding)[lang], L = EVENT_LABELS[lang];
      var host = (info.host || "").trim();
      return {
        kicker: ev[0], intro: host ? host + " " + ev[1] : ev[2], names: info.names || "Juma & Asha",
        rows: [[L.date, info.date], [L.time, info.time], [L.venue, info.venue]].filter(function (r) { return (r[1] || "").trim(); }),
        rsvp: info.rsvp ? (info.type === "pledge" ? L.pledge : L.rsvp) + ": " + info.rsvp : "",
        note: info.note || ""
      };
    }

    // ---------------------------------------------------------------- defaults for the Details tab
    function defaults(kind) {
      var b = kit.D.biz || {}, phone = (b.phones || [])[0] || "";
      if (kind === "event") {
        return { type: (kit.D.start && kit.D.start.event) || "wedding", lang: "sw", names: "", host: "", date: "", time: "", venue: "", rsvp: "", note: "" };
      }
      if (kind === "card") {
        return { person: "", title: "", company: b.name || kit.D.name || "", tagline: shortList(b.offerings, 46),
          phone: phone, phone2: (b.phones || [])[1] || "", email: b.email || "", website: b.website || "", address: b.address || "", qr: "" };
      }
      return { lang: "sw", headline: b.name || kit.D.name || "", tagline: sentences(b.description, 150),
        offers: (b.offerings || []).join("\n"), prices: (b.prices || []).join("\n"), phone: (b.phones || []).join(" · "),
        email: b.email || "", website: b.website || "", address: b.address || "", hours: b.hours || "", year: String(new Date().getFullYear()) };
    }
    var FIELDS = {
      flyer: [["lang", "Language", "lang"], ["headline", "Headline"], ["tagline", "Short line", "area"],
        ["offers", "Services (one per line)", "area"], ["prices", "Prices (same order, one per line)", "area"],
        ["phone", "Phone"], ["address", "Address"], ["website", "Website"]],
      card: [["person", "Your name"], ["title", "Job title"], ["company", "Business name"], ["tagline", "Short line"], ["phone", "Phone"],
        ["phone2", "Second phone"], ["email", "Email"], ["website", "Website"], ["address", "Address"],
        ["qr", "QR code link (empty: website or WhatsApp)"]],
      profile: [["lang", "Language", "lang"], ["headline", "Business name"], ["tagline", "Short line", "area"],
        ["offers", "Services (one per line)", "area"], ["phone", "Phone"], ["email", "Email"], ["website", "Website"],
        ["address", "Address"], ["hours", "Opening hours"], ["year", "Year on the cover"]],
      event: [["type", "Event", "event"], ["lang", "Language", "lang"], ["names", "Names (e.g. Juma & Asha)"],
        ["host", "Hosts (e.g. Familia ya Bw. na Bi. Mussa)"], ["date", "Date"], ["time", "Time"], ["venue", "Venue", "area"],
        ["rsvp", "Phone for replies or contributions"], ["note", "Extra line (e.g. Kadi hii ni kwa watu 2)"]]
    };
    var CHOICES = {
      lang: [["sw", "Kiswahili"], ["en", "English"]],
      event: [["wedding", "Harusi (wedding)"], ["sendoff", "Send-off"], ["kitchen", "Kitchen party"], ["pledge", "Kadi ya mchango (pledge)"],
        ["birthday", "Siku ya kuzaliwa (birthday)"], ["graduation", "Mahafali (graduation)"], ["savedate", "Save the date"], ["other", "Other celebration"]]
    };

    // ---------------------------------------------------------------- shared blocks
    function contactRows(items, x, y, width, o) {
      o = o || {};
      var out = [], fs = o.fontSize || 30, gap = o.gap || 18, color = o.color || C.INK, dotColor = o.dot || C.GOLD;
      items.forEach(function (row) {
        if (!row[1]) return;
        var t = text(row[1], { left: x + fs * 1.1, top: y, width: width - fs * 1.1, fontSize: fs, fill: color, lineHeight: 1.2,
          fontWeight: o.weight || 400, name: row[0] });
        out.push(dot(x, y + fs * 0.32, fs * 0.22, dotColor));
        out.push(t);
        y += t.height + gap;
      });
      out.bottom = y;
      return out;
    }

    // ================================================================ FLYERS (A5 / A4)
    function flyerContact(info, y, h, dark) {
      var W = kit.W(), m = 64, items = [rect({ left: 0, top: y, width: W, height: h, fill: dark, name: "Contact bar" })];
      var main = info.phone || "[0700 000 000]";
      var t = text(main, { left: m, width: W * 0.55, fontFamily: "Sora", fontWeight: 800, fontSize: 46, fill: C.WHITE, name: "Phone" });
      t.set({ top: y + (h - t.height) / 2 });
      fit(t, h - 20, 22);
      items.push(t);
      var side = [info.address, info.website].filter(Boolean).join("\n");
      if (side) {
        var s = text(side, { left: W * 0.55, width: W * 0.45 - m, fontSize: 24, fill: mix(C.WHITE, dark, 0.2), lineHeight: 1.3, textAlign: "right", name: "Address" });
        fit(s, h - 24, 14);
        s.set({ top: y + (h - s.height) / 2 });
        items.push(s);
      }
      return items;
    }
    var FLYER = [
      { id: "offer", label: "Offer", build: async function (info) {
        var W = kit.W(), H = kit.H(), m = 64, w = W_(info.lang), items = [kit.makeBg(C.PAPER)];
        items.push(rect({ left: 0, top: 0, width: W, height: H * 0.5, fill: kit.grad(mix(C.DEEP, C.BRAND, 0.5), C.DEEP, W, H * 0.5), name: "Top colour" }));
        items.push(kit.chip({ left: m, top: m, height: 70 }));
        var head = fit(text(info.headline || "[Your headline]", { left: m, top: m + 110, width: W - 2 * m, fontFamily: "Sora", fontWeight: 800,
          fontSize: 92, lineHeight: 1.04, fill: C.WHITE, name: "Headline" }), H * 0.17, 40);
        items.push(head);
        var y = head.top + head.height + 20;
        if (info.tagline) {
          var tg = fit(text(info.tagline, { left: m, top: y, width: W - 2 * m, fontSize: 32, fill: mix(C.WHITE, C.BRAND, 0.2), lineHeight: 1.35, name: "Short line" }), H * 0.09, 18);
          items.push(tg); y += tg.height;
        }
        var py = Math.max(y + 36, H * 0.33), ph = H * 0.29;
        var photo = await kit.photoAt(0, { x: m, y: py, w: W - 2 * m, h: ph }, 34);
        photo.shadow = kit.shadow(40, 22, 0.35);
        items.push(photo);
        var list = lines(info.offers).slice(0, 5);
        if (!list.length) list = ["[Service one]", "[Service two]", "[Service three]"];
        var ly = py + ph + 44, bar = H * 0.1, room = H - bar - 120 - ly;
        var btn = button(w.cta, { fontSize: 36 }), listW = W - 2 * m - btn.width - 40;
        items.push(text(w.offerHead, { left: m, top: ly, width: W - 2 * m, fontFamily: "Sora", fontWeight: 800, fontSize: 40, fill: C.INK, name: "List heading" }));
        ly += 64;
        var fs = Math.min(36, room / list.length / 1.6);
        list.forEach(function (o) {
          items.push(check(m, ly + fs * 0.12, fs * 0.9, C.BRAND));
          var t = text(o, { left: m + fs * 1.5, top: ly, width: listW - fs * 1.5, fontSize: fs, fontWeight: 600, fill: C.INK, name: "Service" });
          items.push(t); ly += Math.max(t.height, fs) + fs * 0.55;
        });
        btn.set({ left: W - m - btn.width, top: H - bar - btn.height - 40 });
        items.push(btn);
        return [items.concat(flyerContact(info, H - bar, bar, C.DEEP))];
      } },
      { id: "prices", label: "Price list", build: async function (info) {
        var W = kit.W(), H = kit.H(), m = 72, w = W_(info.lang), items = [kit.makeBg(C.WHITE)];
        var top = H * 0.27;
        items.push(rect({ left: 0, top: 0, width: W, height: top, fill: C.DEEP, name: "Header" }));
        items.push(await kit.photoAt(0, { x: W * 0.58, y: 0, w: W * 0.42, h: top }, 0));
        items.push(rect({ left: W * 0.58, top: 0, width: W * 0.42, height: top, name: "Fade",
          fill: new fabric.Gradient({ type: "linear", coords: { x1: 0, y1: 0, x2: W * 0.42, y2: 0 },
            colorStops: [{ offset: 0, color: C.DEEP }, { offset: 1, color: "rgba(0,0,0,0)" }] }) }));
        items.push(kit.chip({ left: m, top: m, height: 64 }));
        var head = fit(text(w.priceHead, { left: m, top: m + 96, width: W * 0.6, fontFamily: "Sora", fontWeight: 800, fontSize: 80, lineHeight: 1.02,
          fill: C.WHITE, name: "Headline" }), top - m - 120, 36);
        items.push(head);
        var list = lines(info.offers).slice(0, 10), prices = lines(info.prices);
        if (!list.length) list = ["[Service one]", "[Service two]", "[Service three]", "[Service four]"];
        var bar = H * 0.1, y = top + 60, rowH = Math.min(118, (H - bar - 140 - y) / list.length);
        list.forEach(function (o, i) {
          if (i % 2 === 0) items.push(rect({ left: m - 24, top: y - rowH * 0.18, width: W - 2 * m + 48, height: rowH * 0.92, rx: 18, ry: 18,
            fill: mix(C.BRAND, C.WHITE, 0.92), name: "Row" }));
          var fs = Math.min(38, rowH * 0.38);
          var name = text(o, { left: m, top: y, width: W * 0.58, fontSize: fs, fontWeight: 600, fill: C.INK, name: "Service" });
          fit(name, rowH * 0.62, 16);
          var price = text(prices[i] || w.price, { left: W * 0.6, top: y, width: W * 0.4 - m, fontFamily: "Sora", fontWeight: 800,
            fontSize: fs, fill: C.BRAND, textAlign: "right", name: "Price" });
          fit(price, rowH * 0.62, 16);
          items.push(name, price);
          y += rowH;
        });
        if (info.tagline) {
          var tg = fit(text(info.tagline, { left: m, top: y + 16, width: W - 2 * m, fontSize: 28, fill: C.MUTED, lineHeight: 1.35, name: "Short line" }),
            Math.max(40, H - bar - 40 - y - 16), 14);
          items.push(tg);
        }
        return [items.concat(flyerContact(info, H - bar, bar, C.DEEP))];
      } },
      { id: "promo", label: "Bold promo", build: async function (info) {
        var W = kit.W(), H = kit.H(), m = 72, w = W_(info.lang), items = [kit.makeBg(kit.grad("#ffb627", "#ff7a3d"))];
        items.push(new fabric.Polygon([{ x: 0, y: H * 0.62 }, { x: W, y: H * 0.5 }, { x: W, y: H }, { x: 0, y: H }],
          { left: 0, top: H * 0.5, fill: C.INK, name: "Dark shape" }));
        items.push(kit.chip({ left: m, top: m, height: 66, dark: true }));
        items.push(pill(w.special, { left: m, top: m + 104, fill: C.INK, color: C.WHITE, stroke: C.INK, fontSize: 28 }));
        var head = fit(text((info.headline || "[Your offer]").toUpperCase(), { left: m, top: m + 190, width: W - 2 * m, fontFamily: "Bebas Neue",
          fontSize: 190, lineHeight: 0.9, fill: C.INK, name: "Headline", dsUpper: true }), H * 0.2, 60);
        items.push(head);
        var y = head.top + head.height + 18;
        if (info.tagline) {
          var tg = fit(text(info.tagline, { left: m, top: y, width: W * 0.42, fontSize: 30, fontWeight: 600, fill: C.INK, lineHeight: 1.3, name: "Short line" }),
            Math.max(60, H * 0.46 - y), 14);
          items.push(tg);
        }
        var d = W * 0.46, cx = W - m - d / 2, cy = H * 0.52;
        items.push(circle({ left: cx - d / 2 - 14, top: cy - d / 2 - 14, radius: d / 2 + 14, fill: C.WHITE, shadow: kit.shadow(40, 20, 0.35), name: "Photo ring" }));
        items.push(await kit.photoAt(0, { x: cx - d / 2, y: cy - d / 2, w: d, h: d }, 0, true));
        var list = lines(info.offers).slice(0, 4), ly = H * 0.72;
        list.forEach(function (o) {
          items.push(check(m, ly + 6, 30, C.GOLD));
          var t = text(o, { left: m + 50, top: ly, width: W * 0.55, fontSize: 32, fontWeight: 600, fill: C.WHITE, name: "Service" });
          fit(t, 80, 16); items.push(t); ly += t.height + 16;
        });
        var phone = text(info.phone || "[0700 000 000]", { left: m, top: 0, width: W - 2 * m, fontFamily: "Sora", fontWeight: 800, fontSize: 58,
          fill: C.GOLD, name: "Phone" });
        fit(phone, 140, 24);
        phone.set({ top: H - m - phone.height - (info.address ? 46 : 0) });
        items.push(phone);
        if (info.address) items.push(text(info.address, { left: m, top: H - m - 36, width: W - 2 * m, fontSize: 26, fill: mix(C.WHITE, C.INK, 0.25), name: "Address" }));
        return [items];
      } },
      { id: "clean", label: "Clean", build: async function (info) {
        var W = kit.W(), H = kit.H(), m = 72, w = W_(info.lang), items = [kit.makeBg(C.WHITE)];
        var ph = H * 0.4;
        items.push(await kit.photoAt(0, { x: 0, y: 0, w: W, h: ph }, 0));
        var card = { x: m, y: ph - 90, w: W - 2 * m };
        var head = fit(text(info.headline || "[Your headline]", { left: card.x + 48, top: card.y + 48, width: card.w - 96, fontFamily: "Playfair Display",
          fontWeight: 900, fontSize: 78, fill: C.INK, lineHeight: 1.05, name: "Headline" }), H * 0.14, 36);
        var tg = info.tagline ? fit(text(info.tagline, { left: card.x + 48, top: head.top + head.height + 18, width: card.w - 96, fontSize: 30,
          fill: C.MUTED, lineHeight: 1.4, name: "Short line" }), H * 0.12, 16) : null;
        var ch = 96 + head.height + (tg ? 18 + tg.height : 0);
        items.push(rect({ left: card.x, top: card.y, width: card.w, height: ch, rx: 28, ry: 28, fill: C.WHITE, shadow: kit.shadow(40, 18, 0.18), name: "Card" }));
        items.push(rect({ left: card.x + 48, top: card.y + 22, width: 70, height: 8, rx: 4, ry: 4, fill: C.GOLD, name: "Accent" }));
        items.push(head); if (tg) items.push(tg);
        var list = lines(info.offers).slice(0, 6);
        if (!list.length) list = ["[Service one]", "[Service two]", "[Service three]"];
        var cols = list.length > 3 ? 2 : 1, y0 = card.y + ch + 50, colW = (W - 2 * m - (cols - 1) * 40) / cols, bottom = H - 190;
        var per = Math.ceil(list.length / cols), rowH = Math.min(90, (bottom - y0) / per);
        list.forEach(function (o, i) {
          var col = Math.floor(i / per), row = i % per, x = m + col * (colW + 40), y = y0 + row * rowH;
          items.push(text(("0" + (i + 1)).slice(-2), { left: x, top: y, width: 60, fontFamily: "Sora", fontWeight: 800, fontSize: 30, fill: C.GOLD, name: "Number" }));
          items.push(fit(text(o, { left: x + 64, top: y, width: colW - 64, fontSize: 30, fontWeight: 600, fill: C.INK, name: "Service" }), rowH - 10, 14));
        });
        items.push(line(m, H - 160, W - m, H - 160, mix(C.BRAND, C.WHITE, 0.7), 2));
        var ct = contactRows([["Phone", info.phone || "[0700 000 000]"], ["Website", info.website]], m, H - 130, W / 2 - m, { fontSize: 28, gap: 10, dot: C.BRAND });
        items = items.concat(ct);
        if (info.address) items.push(fit(text(info.address, { left: W / 2, top: H - 130, width: W / 2 - m, fontSize: 26, fill: C.MUTED,
          textAlign: "right", name: "Address" }), 90, 14));
        return [items];
      } },
      { id: "gradient", label: "Gradient", build: async function (info) {
        var W = kit.W(), H = kit.H(), m = 72, w = W_(info.lang);
        var items = [kit.makeBg(new fabric.Gradient({ type: "linear", coords: { x1: 0, y1: 0, x2: W, y2: H },
          colorStops: [{ offset: 0, color: C.DEEP }, { offset: 0.55, color: C.BRAND }, { offset: 1, color: "#ff7a3d" }] }))];
        items.push(circle({ left: -W * 0.25, top: H * 0.55, radius: W * 0.45, fill: "rgba(255,255,255,0.07)", name: "Soft shape" }));
        items.push(circle({ left: W * 0.55, top: -W * 0.2, radius: W * 0.4, fill: "rgba(255,255,255,0.08)", name: "Soft shape" }));
        items.push(kit.chip({ left: m, top: m, height: 66 }));
        var head = fit(text(info.headline || "[Your headline]", { left: m, top: m + 120, width: W - 2 * m, textAlign: "center", fontFamily: "Montserrat",
          fontWeight: 800, fontSize: 96, lineHeight: 1.02, fill: C.WHITE, name: "Headline" }), H * 0.16, 40);
        items.push(head);
        var y = head.top + head.height + 20;
        if (info.tagline) {
          var tg = fit(text(info.tagline, { left: m + 40, top: y, width: W - 2 * m - 80, textAlign: "center", fontSize: 30, fill: "rgba(255,255,255,0.86)",
            lineHeight: 1.4, name: "Short line" }), H * 0.1, 15);
          items.push(tg); y += tg.height;
        }
        var ph = H * 0.3, pw = W * 0.72, py = y + 50;
        var photo = await kit.photoAt(0, { x: (W - pw) / 2, y: py, w: pw, h: ph }, 40);
        photo.set({ angle: -3, shadow: kit.shadow(50, 26, 0.45) });
        items.push(photo);
        var list = lines(info.offers).slice(0, 6), ly = py + ph + 60, px = m, row = 0;
        list.forEach(function (o) {
          var p = pill(o, { fill: "rgba(255,255,255,0.16)", color: C.WHITE, stroke: "rgba(255,255,255,0.4)", fontSize: 28 });
          if (px + p.width > W - m) { px = m; ly += p.height + 16; row++; }
          if (row > 2) return;
          p.set({ left: px, top: ly }); items.push(p); px += p.width + 14;
        });
        var cta = button(info.phone || "[0700 000 000]", { fontSize: 44 });
        cta.set({ left: (W - cta.width) / 2, top: H - m - cta.height - (info.address ? 50 : 0) });
        items.push(cta);
        if (info.address) items.push(text(info.address, { left: m, top: H - m - 36, width: W - 2 * m, textAlign: "center", fontSize: 26,
          fill: "rgba(255,255,255,0.85)", name: "Address" }));
        return [items];
      } }
    ];

    // ================================================================ BUSINESS CARDS (front and back, with bleed)
    function cardLogo(x, y, size, dark) {
      var logo = kit.D.logos && kit.D.logos[0];
      if (logo) return kit.logoAt(logo.url, { x: x, y: y, w: size, h: size });
      return Promise.resolve(new fabric.Group([
        circle({ left: 0, top: 0, radius: size / 2, fill: C.GOLD }),
        new fabric.FabricText(initials(kit.D.name), { fontFamily: "Sora", fontWeight: 800, fontSize: size * 0.4, fill: C.INK,
          originX: "center", originY: "center", left: size / 2, top: size / 2 })
      ], { left: x, top: y, name: "Logo", dsRole: "chip" }));
    }
    function cardBack(info, o) {
      var W = kit.W(), H = kit.H(), s = kit.safe(), items = [kit.makeBg(o.bg)];
      var qr = qrTarget(info), qrSize = qr ? H * 0.44 : 0;
      var tw = W - 2 * s - (qr ? qrSize + 50 : 0);
      var person = fit(text(info.person || "[Your name]", { left: s, top: s + 6, width: tw, fontFamily: o.head || "Sora", fontWeight: 800, fontSize: 64,
        fill: o.ink, lineHeight: 1.05, name: "Your name" }), 140, 28);
      items.push(person);
      var y = person.top + person.height + 6;
      var title = text(info.title || "[Job title]", { left: s, top: y, width: tw, fontSize: 30, fontWeight: 600, fill: o.accent, name: "Job title" });
      items.push(title); y += title.height + 26;
      items.push(rect({ left: s, top: y, width: 80, height: 6, rx: 3, ry: 3, fill: o.accent, name: "Accent" }));
      y += 34;
      var rows = contactRows([["Phone", [info.phone, info.phone2].filter(Boolean).join("  ·  ") || "[0700 000 000]"], ["Email", info.email],
        ["Website", info.website], ["Address", info.address]], s, y, tw, { fontSize: 28, gap: 12, color: o.ink, dot: o.accent });
      items = items.concat(rows);
      if (qr) {
        var q = kit.qr(qr, qrSize, o.qrInk || C.INK, o.qrBg || C.WHITE);
        q.set({ left: W - s - qrSize, top: (H - qrSize) / 2 });
        items.push(q);
      }
      if (o.band) items.push(rect({ left: 0, top: H - kit.bleed() - 22, width: W, height: kit.bleed() + 22, fill: o.band, name: "Bottom band" }));
      return items;
    }
    var CARD = [
      { id: "navy", label: "Navy", build: async function (info) {
        var W = kit.W(), H = kit.H(), front = [kit.makeBg(kit.grad(mix(C.DEEP, C.BRAND, 0.45), C.DEEP))];
        front.push(circle({ left: W * 0.62, top: -H * 0.4, radius: H * 0.75, fill: "rgba(255,255,255,0.05)", name: "Soft shape" }));
        var lg = await cardLogo(W / 2 - 75, H * 0.2, 150, true);
        front.push(lg);
        var name = fit(text(info.company || "[Business name]", { left: kit.safe(), top: H * 0.2 + 180, width: W - 2 * kit.safe(), textAlign: "center",
          fontFamily: "Sora", fontWeight: 800, fontSize: 66, fill: C.WHITE, lineHeight: 1.05, name: "Business name" }), 160, 28);
        front.push(name);
        if (info.tagline) front.push(fit(text(info.tagline, { left: kit.safe(), top: name.top + name.height + 14, width: W - 2 * kit.safe(), textAlign: "center",
          fontSize: 28, fill: C.GOLD, fontWeight: 600, name: "Short line" }), 80, 14));
        return [front, cardBack(info, { bg: C.WHITE, ink: C.INK, accent: C.BRAND, band: C.GOLD })];
      } },
      { id: "gold", label: "Gold edge", build: async function (info) {
        var W = kit.W(), H = kit.H(), s = kit.safe(), front = [kit.makeBg(C.WHITE)];
        var band = W * 0.3;
        front.push(rect({ left: 0, top: 0, width: band, height: H, fill: kit.grad("#ffc246", "#f08a24", band, H), name: "Gold band" }));
        front.push(await cardLogo(band / 2 - 70 + kit.bleed() / 2, H / 2 - 70, 140));
        var name = fit(text(info.company || "[Business name]", { left: band + 60, top: 0, width: W - band - 60 - s, fontFamily: "Sora", fontWeight: 800,
          fontSize: 62, fill: C.INK, lineHeight: 1.05, name: "Business name" }), 170, 26);
        var tg = info.tagline ? fit(text(info.tagline, { left: band + 60, top: 0, width: W - band - 60 - s, fontSize: 28, fill: C.MUTED, name: "Short line" }), 90, 14) : null;
        var blockH = name.height + (tg ? 24 + tg.height : 0), y = (H - blockH) / 2;
        name.set({ top: y }); front.push(name);
        if (tg) { tg.set({ top: y + name.height + 24 }); front.push(tg); }
        return [front, cardBack(info, { bg: C.DEEP, ink: C.WHITE, accent: C.GOLD, qrInk: C.INK, qrBg: C.WHITE })];
      } },
      { id: "photo", label: "Photo", build: async function (info) {
        var W = kit.W(), H = kit.H(), front = [kit.makeBg(C.BRAND)];
        front.push(await kit.photoAt(0, { x: 0, y: 0, w: W * 0.5, h: H }, 0));
        front.push(rect({ left: W * 0.5, top: 0, width: W * 0.5, height: H, fill: kit.grad(C.BRAND, C.DEEP, W * 0.5, H), name: "Colour side" }));
        var x = W * 0.5 + 56, tw = W * 0.5 - 56 - kit.safe();
        var name = fit(text(info.company || "[Business name]", { left: x, top: 0, width: tw, fontFamily: "Sora", fontWeight: 800, fontSize: 56,
          fill: C.WHITE, lineHeight: 1.05, name: "Business name" }), 200, 24);
        var tg = info.tagline ? fit(text(info.tagline, { left: x, top: 0, width: tw, fontSize: 26, fill: mix(C.WHITE, C.BRAND, 0.25), name: "Short line" }), 100, 14) : null;
        var y = (H - name.height - (tg ? tg.height + 20 : 0)) / 2;
        front.push(rect({ left: x, top: y - 30, width: 70, height: 8, rx: 4, ry: 4, fill: C.GOLD, name: "Accent" }));
        name.set({ top: y }); front.push(name);
        if (tg) { tg.set({ top: y + name.height + 20 }); front.push(tg); }
        return [front, cardBack(info, { bg: C.PAPER, ink: C.INK, accent: C.BRAND, band: C.BRAND })];
      } },
      { id: "minimal", label: "Minimal", build: async function (info) {
        var W = kit.W(), H = kit.H(), s = kit.safe(), front = [kit.makeBg(C.WHITE)];
        var name = fit(text(info.company || "[Business name]", { left: s, top: 0, width: W - 2 * s, textAlign: "center", fontFamily: "Playfair Display",
          fontWeight: 900, fontSize: 70, fill: C.INK, lineHeight: 1.05, name: "Business name" }), 180, 28);
        name.set({ top: H / 2 - name.height / 2 - 20 }); front.push(name);
        front.push(rect({ left: W / 2 - 50, top: name.top + name.height + 26, width: 100, height: 4, fill: C.GOLD, name: "Accent" }));
        if (info.tagline) front.push(fit(text(info.tagline, { left: s, top: name.top + name.height + 50, width: W - 2 * s, textAlign: "center",
          fontSize: 26, fill: C.MUTED, charSpacing: 60, name: "Short line" }), 70, 14));
        return [front, cardBack(info, { bg: C.WHITE, ink: C.INK, accent: C.GOLD, head: "Playfair Display" })];
      } },
      { id: "bold", label: "Bold", build: async function (info) {
        var W = kit.W(), H = kit.H(), s = kit.safe(), front = [kit.makeBg(kit.grad("#ffc246", "#ff8a3d"))];
        front.push(text(initials(info.company || kit.D.name), { left: W - s - 420, top: H * 0.08, width: 460, textAlign: "right", fontFamily: "Bebas Neue",
          fontSize: 520, lineHeight: 0.9, fill: "rgba(11,23,48,0.10)", name: "Big letters" }));
        var name = fit(text((info.company || "[Business name]").toUpperCase(), { left: s, top: 0, width: W * 0.7, fontFamily: "Bebas Neue",
          fontSize: 130, lineHeight: 0.92, fill: C.INK, name: "Business name", dsUpper: true }), 300, 40);
        name.set({ top: H - s - name.height - (info.tagline ? 60 : 0) }); front.push(name);
        if (info.tagline) front.push(fit(text(info.tagline, { left: s, top: H - s - 40, width: W - 2 * s, fontSize: 28, fontWeight: 600, fill: C.INK, name: "Short line" }), 60, 14));
        front.push(rect({ left: s, top: s, width: 90, height: 12, fill: C.INK, name: "Accent" }));
        return [front, cardBack(info, { bg: C.INK, ink: C.WHITE, accent: "#ffb627", qrInk: C.INK, qrBg: "#ffc246", head: "Montserrat" })];
      } }
    ];

    // ================================================================ BUSINESS PROFILE (A4 pages)
    function pageHead(st, info, n, title) {
      var W = kit.W(), H = kit.H(), m = 80, items = [kit.makeBg(st.paper)];
      items.push(rect({ left: 0, top: 0, width: W, height: 14, fill: st.accent, name: "Top line" }));
      items.push(text(info.headline || kit.D.name || "", { left: m, top: 46, width: W * 0.6, fontSize: 22, fontWeight: 600, fill: st.muted, name: "Header" }));
      items.push(text(String(n).padStart(2, "0"), { left: W - m - 80, top: 40, width: 80, textAlign: "right", fontFamily: "Sora", fontWeight: 800,
        fontSize: 30, fill: st.accent, name: "Page number" }));
      var t = text(title, { left: m, top: 130, width: W - 2 * m, fontFamily: st.head, fontWeight: st.headWeight, fontSize: 78, fill: st.ink,
        lineHeight: 1.05, name: "Page title" });
      items.push(t);
      items.push(rect({ left: m, top: t.top + t.height + 22, width: 90, height: 9, rx: 4, ry: 4, fill: st.accent, name: "Accent" }));
      items.push(line(m, H - 70, W - m, H - 70, mix(st.ink, st.paper, 0.85), 2));
      items.push(text(info.website || "", { left: m, top: H - 56, width: W - 2 * m, fontSize: 20, fill: st.muted, name: "Footer" }));
      items.y = t.top + t.height + 70;
      return items;
    }
    function profileBuild(st) {
      return async function (info) {
        var W = kit.W(), H = kit.H(), m = 80, w = W_(info.lang), pages = [];
        var offers = lines(info.offers); if (!offers.length) offers = ["[Service one]", "[Service two]", "[Service three]", "[Service four]"];
        // 1. Cover
        var cover = [kit.makeBg(st.coverBg)];
        cover.push(await kit.photoAt(0, { x: 0, y: 0, w: W, h: H * 0.6 }, 0));
        cover.push(rect({ left: 0, top: H * 0.3, width: W, height: H * 0.31, name: "Fade",
          fill: new fabric.Gradient({ type: "linear", coords: { x1: 0, y1: 0, x2: 0, y2: H * 0.31 },
            colorStops: [{ offset: 0, color: "rgba(0,0,0,0)" }, { offset: 1, color: st.coverBg }] }) }));
        cover.push(kit.chip({ left: m, top: m, height: 76 }));
        cover.push(text(w.profile, { left: m, top: H * 0.6, width: W - 2 * m, fontSize: 28, fontWeight: 600, charSpacing: 280, fill: st.coverAccent, name: "Kicker" }));
        var cn = fit(text(info.headline || "[Business name]", { left: m, top: H * 0.6 + 56, width: W - 2 * m, fontFamily: st.head, fontWeight: st.headWeight,
          fontSize: 120, lineHeight: 1.0, fill: C.WHITE, name: "Business name" }), H * 0.17, 50);
        cover.push(cn);
        if (info.tagline) cover.push(fit(text(info.tagline, { left: m, top: cn.top + cn.height + 30, width: W * 0.8, fontSize: 32,
          fill: mix(C.WHITE, st.coverBg, 0.2), lineHeight: 1.4, name: "Short line" }), H * 0.1, 16));
        cover.push(rect({ left: m, top: H - 150, width: W - 2 * m, height: 2, fill: "rgba(255,255,255,0.3)", name: "Line" }));
        cover.push(text(info.year || "", { left: m, top: H - 120, width: 300, fontFamily: "Sora", fontWeight: 800, fontSize: 40, fill: st.coverAccent, name: "Year" }));
        cover.push(text(info.website || info.phone || "", { left: W / 2, top: H - 112, width: W / 2 - m, textAlign: "right", fontSize: 26,
          fill: mix(C.WHITE, st.coverBg, 0.25), name: "Contact" }));
        pages.push(cover);
        // 2. About
        var about = pageHead(st, info, 2, w.about), y = about.y;
        var desc = fit(text(info.tagline && kit.D.biz && kit.D.biz.description ? kit.D.biz.description : (info.tagline || w.aboutText),
          { left: m, top: y, width: W * 0.52, fontSize: 32, fill: st.ink, lineHeight: 1.55, name: "About text" }), H * 0.36, 16);
        about.push(desc);
        about.push(await kit.photoAt(1, { x: W * 0.62, y: y, w: W * 0.38 - m, h: H * 0.36 }, 24));
        var by = Math.max(y + desc.height, y + H * 0.36) + 70, bw = (W - 2 * m - 40) / 2, bh = H - 120 - by - 40;
        [[w.vision, w.visionText], [w.mission, w.missionText]].forEach(function (b, i) {
          var x = m + i * (bw + 40);
          about.push(rect({ left: x, top: by, width: bw, height: bh, rx: 24, ry: 24, fill: i ? st.box2 : st.box, name: "Box" }));
          about.push(text(b[0], { left: x + 40, top: by + 40, width: bw - 80, fontFamily: "Sora", fontWeight: 800, fontSize: 38,
            fill: i ? st.box2Ink : st.boxInk, name: "Box title" }));
          about.push(fit(text(b[1], { left: x + 40, top: by + 110, width: bw - 80, fontSize: 28, lineHeight: 1.5,
            fill: i ? st.box2Ink : st.boxInk, name: "Box text" }), bh - 150, 14));
        });
        pages.push(about);
        // 3. Services
        var serv = pageHead(st, info, 3, w.services), list = offers.slice(0, 8), cols = 2;
        var gy = serv.y, gw = (W - 2 * m - 40) / cols, rowsN = Math.ceil(list.length / cols), gh = Math.min(300, (H - 120 - gy - (rowsN - 1) * 36) / rowsN);
        list.forEach(function (o, i) {
          var x = m + (i % cols) * (gw + 40), yy = gy + Math.floor(i / cols) * (gh + 36);
          serv.push(rect({ left: x, top: yy, width: gw, height: gh, rx: 24, ry: 24, fill: C.WHITE, stroke: mix(st.ink, C.WHITE, 0.86), strokeWidth: 2,
            shadow: kit.shadow(24, 10, 0.08), name: "Service card" }));
          serv.push(text(("0" + (i + 1)).slice(-2), { left: x + 36, top: yy + 32, width: 100, fontFamily: "Sora", fontWeight: 800, fontSize: 44, fill: st.accent, name: "Number" }));
          serv.push(fit(text(o, { left: x + 36, top: yy + 100, width: gw - 72, fontFamily: "Sora", fontWeight: 700, fontSize: 34, fill: st.ink, lineHeight: 1.15,
            name: "Service" }), gh * 0.36, 16));
          serv.push(fit(text(w.serviceText, { left: x + 36, top: yy + 100 + gh * 0.38, width: gw - 72, fontSize: 24, fill: st.muted, lineHeight: 1.4,
            name: "Service text" }), gh * 0.4, 12));
        });
        pages.push(serv);
        // 4. Why us and pictures
        var why = pageHead(st, info, 4, w.why), wy = why.y;
        w.point.forEach(function (p, i) {
          why.push(circle({ left: m, top: wy, radius: 30, fill: st.accent, name: "Point dot" }));
          why.push(text(String(i + 1), { left: m, top: wy + 10, width: 60, textAlign: "center", fontFamily: "Sora", fontWeight: 800, fontSize: 32, fill: st.dotInk, name: "Point number" }));
          var t = text(p, { left: m + 90, top: wy + 8, width: W - 2 * m - 90, fontSize: 32, fontWeight: 600, fill: st.ink, lineHeight: 1.3, name: "Point" });
          why.push(t); wy += Math.max(t.height, 60) + 40;
        });
        wy += 20;
        why.push(text(w.gallery, { left: m, top: wy, width: W - 2 * m, fontFamily: "Sora", fontWeight: 800, fontSize: 40, fill: st.ink, name: "Gallery title" }));
        wy += 76;
        var gw2 = (W - 2 * m - 30) / 2, gh2 = Math.max(140, (H - 120 - wy - 30) / 2);
        for (var g = 0; g < 4; g++) {
          why.push(await kit.photoAt(g + 1, { x: m + (g % 2) * (gw2 + 30), y: wy + Math.floor(g / 2) * (gh2 + 30), w: gw2, h: gh2 }, 20));
        }
        pages.push(why);
        // 5. Contact
        var con = [kit.makeBg(st.coverBg)], cy = 200;
        con.push(text(w.contact, { left: m, top: cy, width: W - 2 * m, fontFamily: st.head, fontWeight: st.headWeight, fontSize: 96, fill: C.WHITE, name: "Page title" }));
        con.push(rect({ left: m, top: cy + 130, width: 90, height: 9, rx: 4, ry: 4, fill: st.coverAccent, name: "Accent" }));
        var rows = contactRows([["Phone", info.phone || "[0700 000 000]"], ["Email", info.email], ["Website", info.website], ["Address", info.address],
          [w.hours, info.hours]], m, cy + 210, W * 0.6, { fontSize: 36, gap: 30, color: C.WHITE, dot: st.coverAccent });
        con = con.concat(rows);
        var target = qrTarget({ website: info.website, phone: (info.phone || "").split("·")[0] });
        if (target) { var q = kit.qr(target, 300, C.INK, C.WHITE); q.set({ left: W - m - 300, top: cy + 210 }); con.push(q); }
        con.push(text(w.thanks, { left: m, top: H - 220, width: W - 2 * m, fontFamily: "Cormorant Garamond", fontStyle: "italic", fontWeight: 600,
          fontSize: 60, fill: st.coverAccent, name: "Thanks" }));
        con.push(kit.chip({ left: m, top: H - 130, height: 64 }));
        pages.push(con);
        return pages;
      };
    }
    var PROFILE = [
      { id: "corporate", label: "Corporate", build: profileBuild({ paper: C.WHITE, ink: C.INK, muted: C.MUTED, accent: C.GOLD, head: "Sora", headWeight: 800,
        coverBg: C.DEEP, coverAccent: C.GOLD, box: C.DEEP, boxInk: C.WHITE, box2: mix(C.BRAND, C.WHITE, 0.9), box2Ink: C.INK, dotInk: C.INK }) },
      { id: "modern", label: "Modern", build: profileBuild({ paper: C.PAPER, ink: C.INK, muted: C.MUTED, accent: C.BRAND, head: "Montserrat", headWeight: 800,
        coverBg: C.BRAND, coverAccent: "#ffd27a", box: C.BRAND, boxInk: C.WHITE, box2: C.WHITE, box2Ink: C.INK, dotInk: C.WHITE }) },
      { id: "classic", label: "Classic", build: profileBuild({ paper: "#fbf8f2", ink: "#2b2118", muted: "#7a6a58", accent: "#b8892b", head: "Playfair Display",
        headWeight: 900, coverBg: "#2b2118", coverAccent: "#d8b26a", box: "#2b2118", boxInk: "#fbf8f2", box2: "#efe6d6", box2Ink: "#2b2118", dotInk: C.WHITE }) }
    ];

    // ================================================================ EVENT CARDS
    function eventBody(info, st, box) {
      var ew = eventWords(info), items = [], x = box.x, w = box.w, y = box.y;
      var k = text(ew.kicker, { left: x, top: y, width: w, textAlign: "center", fontFamily: "Cormorant Garamond", fontWeight: 600, fontSize: 40 * box.k,
        charSpacing: 300, fill: st.accent, name: "Kicker" });
      items.push(k); y += k.height + 26 * box.k;
      items = items.concat(ornament(x + w / 2, y, w * 0.5, st.accent)); y += 40 * box.k;
      var intro = fit(text(ew.intro, { left: x + w * 0.06, top: y, width: w * 0.88, textAlign: "center", fontFamily: "Cormorant Garamond", fontStyle: "italic",
        fontWeight: 600, fontSize: 40 * box.k, lineHeight: 1.3, fill: st.ink, name: "Invitation text" }), 210 * box.k, 18);
      items.push(intro); y += intro.height + 30 * box.k;
      var names = fit(text(ew.names, { left: x, top: y, width: w, textAlign: "center", fontFamily: st.script || "Great Vibes", fontSize: 150 * box.k,
        lineHeight: 1.05, fill: st.names, name: "Names" }), 330 * box.k, 40);
      items.push(names); y += names.height + 30 * box.k;
      items = items.concat(ornament(x + w / 2, y, w * 0.35, st.accent)); y += 46 * box.k;
      ew.rows.forEach(function (r) {
        var lab = text(r[0].toUpperCase(), { left: x, top: y, width: w, textAlign: "center", fontSize: 22 * box.k, fontWeight: 600, charSpacing: 220,
          fill: st.accent, name: r[0] + " label" });
        items.push(lab); y += lab.height + 4;
        var val = fit(text(r[1], { left: x + w * 0.05, top: y, width: w * 0.9, textAlign: "center", fontFamily: "Cormorant Garamond", fontWeight: 600,
          fontSize: 42 * box.k, lineHeight: 1.2, fill: st.ink, name: r[0] }), 130 * box.k, 16);
        items.push(val); y += val.height + 22 * box.k;
      });
      if (!ew.rows.length) {
        var hint = text("[Tarehe · Muda · Mahali]", { left: x, top: y, width: w, textAlign: "center", fontSize: 34 * box.k, fill: st.muted || st.ink, name: "Details" });
        items.push(hint); y += hint.height + 22;
      }
      if (ew.note) { var nt = fit(text(ew.note, { left: x, top: y + 6, width: w, textAlign: "center", fontSize: 26 * box.k, fill: st.muted || st.ink, fontStyle: "italic", name: "Extra line" }), 90, 12); items.push(nt); y += nt.height + 18; }
      if (ew.rsvp) { var rv = text(ew.rsvp, { left: x, top: y + 10, width: w, textAlign: "center", fontFamily: "Sora", fontWeight: 700, fontSize: 30 * box.k, fill: st.names, name: "RSVP" }); items.push(rv); y += rv.height + 10; }
      items.bottom = y;
      return items;
    }
    // Lay the event text into the space, then move it so it sits in the middle.
    function centred(items, top, bottom) {
      var h = items.bottom - (items[0] ? items[0].top : top), shift = Math.max(0, (bottom - top - h) / 2);
      items.forEach(function (o) { o.set({ top: o.top + shift }); o.setCoords && o.setCoords(); });
      return items;
    }
    // Lay out the words, then grow them (up to 40%) until they fill most of the space between top and bottom.
    function fillBody(info, st, box, top, bottom) {
      box = Object.assign({}, box, { y: top });
      var body = eventBody(info, st, box), room = bottom - top;
      for (var i = 0; i < 8; i++) {
        var h = body.bottom - top, k = box.k;
        if (h > room) k = box.k * Math.max(0.75, room / h * 0.97);
        else if (h < room * 0.78 && box.k < box.max) k = Math.min(box.max, box.k * Math.min(1.15, room * 0.85 / h));
        else break;
        if (k < 0.4) break;
        box = Object.assign({}, box, { k: k });
        body = eventBody(info, st, box);
      }
      return centred(body, top, bottom);
    }
    function eventScale() { return Math.min(1, kit.H() / 1494 * 1.0) * (kit.W() / 1080); }
    var EVENT = [
      { id: "classic", label: "Classic gold", build: async function (info) {
        var W = kit.W(), H = kit.H(), s = kit.safe() + 30, gold = "#b8892b", items = [kit.makeBg(kit.grad("#fffaf1", "#f6ecd9"))];
        items.push(rect({ left: s, top: s, width: W - 2 * s, height: H - 2 * s, fill: "", stroke: gold, strokeWidth: 3, name: "Frame" }));
        items.push(rect({ left: s + 16, top: s + 16, width: W - 2 * s - 32, height: H - 2 * s - 32, fill: "", stroke: gold, strokeWidth: 1.2, name: "Frame" }));
        var f = Math.min(W, H) * 0.16;
        items.push(flourish(s + 30, s + 30, f, gold), flourish(W - s - 30, s + 30, f, gold, true), flourish(s + 30, H - s - 30, f, gold, false, true),
          flourish(W - s - 30, H - s - 30, f, gold, true, true));
        var k = eventScale() * (H < W * 1.2 ? 0.72 : 1);
        return [items.concat(fillBody(info, { accent: gold, ink: "#3b2e1e", names: "#8a5a12", muted: "#7a6a58" },
          { x: s + 70, w: W - 2 * s - 140, y: s + 90 * k, k: k, max: k * 1.4 }, s + f * 0.95, H - s - f * 0.95))];
      } },
      { id: "royal", label: "Royal", build: async function (info) {
        var W = kit.W(), H = kit.H(), s = kit.safe() + 30, gold = "#d8b26a", items = [kit.makeBg(kit.grad("#5a1426", "#2a0812"))];
        items.push(rect({ left: s, top: s, width: W - 2 * s, height: H - 2 * s, rx: 30, ry: 30, fill: "", stroke: gold, strokeWidth: 2.5, name: "Frame" }));
        items.push(circle({ left: W / 2 - W * 0.45, top: -W * 0.55, radius: W * 0.45, fill: "rgba(216,178,106,0.08)", name: "Glow" }));
        var k = eventScale() * (H < W * 1.2 ? 0.72 : 1);
        return [items.concat(fillBody(info, { accent: gold, ink: "#f6e9d4", names: gold, muted: "#d9c4a5" },
          { x: s + 60, w: W - 2 * s - 120, y: s + 80 * k, k: k, max: k * 1.4 }, s + 50, H - s - 50))];
      } },
      { id: "photo", label: "Photo", build: async function (info) {
        var W = kit.W(), H = kit.H(), items = [kit.makeBg("#fffaf3")], ph = H * 0.4;
        var photo = await kit.photoAt(0, { x: 0, y: 0, w: W, h: ph }, 0);
        items.push(photo);
        items.push(new fabric.Path("M0 0 Q " + W / 2 + " 140 " + W + " 0 L " + W + " 160 L 0 160 Z", { left: 0, top: ph - 90, fill: "#fffaf3", name: "Curve" }));
        var k = eventScale() * 0.82 * (H < W * 1.2 ? 0.7 : 1);
        return [items.concat(fillBody(info, { accent: "#c07a5a", ink: "#3a2a24", names: "#9c4a36", muted: "#806a5e" },
          { x: kit.safe() + 30, w: W - 2 * kit.safe() - 60, y: ph + 40, k: k, max: k * 1.3 }, ph + 20, H - kit.safe() - 20))];
      } },
      { id: "modern", label: "Modern", build: async function (info) {
        var W = kit.W(), H = kit.H(), s = kit.safe(), ew = eventWords(info), items = [kit.makeBg(C.WHITE)];
        items.push(rect({ left: 0, top: 0, width: W * 0.08 + kit.bleed(), height: H, fill: C.BRAND, name: "Side band" }));
        var x = W * 0.08 + kit.bleed() + 70, w = W - x - s, y = s + 40, k = (H < W * 1.2 ? 0.7 : 1);
        items.push(text(ew.kicker, { left: x, top: y, width: w, fontSize: 30 * k, fontWeight: 600, charSpacing: 260, fill: C.BRAND, name: "Kicker" }));
        y += 80 * k;
        var names = fit(text(ew.names, { left: x, top: y, width: w, fontFamily: "Sora", fontWeight: 800, fontSize: 130 * k, lineHeight: 1.0, fill: C.INK, name: "Names" }), 360 * k, 36);
        items.push(names); y += names.height + 30 * k;
        items.push(rect({ left: x, top: y, width: 100, height: 10, rx: 5, ry: 5, fill: C.GOLD, name: "Accent" })); y += 50 * k;
        var intro = fit(text(ew.intro, { left: x, top: y, width: w, fontSize: 34 * k, lineHeight: 1.4, fill: C.MUTED, name: "Invitation text" }), 200 * k, 16);
        items.push(intro); y += intro.height + 50 * k;
        (ew.rows.length ? ew.rows : [["Tarehe", "[Tarehe]"], ["Mahali", "[Mahali]"]]).forEach(function (r) {
          items.push(text(r[0].toUpperCase(), { left: x, top: y, width: w, fontSize: 22 * k, fontWeight: 600, charSpacing: 200, fill: C.BRAND, name: r[0] + " label" }));
          y += 34 * k;
          var v = fit(text(r[1], { left: x, top: y, width: w, fontFamily: "Sora", fontWeight: 700, fontSize: 40 * k, fill: C.INK, lineHeight: 1.2, name: r[0] }), 120 * k, 16);
          items.push(v); y += v.height + 30 * k;
        });
        if (ew.note) { var nt = text(ew.note, { left: x, top: y, width: w, fontSize: 26 * k, fill: C.MUTED, name: "Extra line" }); items.push(nt); y += nt.height + 20; }
        if (ew.rsvp) items.push(text(ew.rsvp, { left: x, top: Math.max(y + 10, H - s - 60), width: w, fontFamily: "Sora", fontWeight: 700, fontSize: 32 * k, fill: C.BRAND, name: "RSVP" }));
        return [items];
      } },
      { id: "floral", label: "Soft floral", build: async function (info) {
        var W = kit.W(), H = kit.H(), s = kit.safe(), items = [kit.makeBg(kit.grad("#fff7f5", "#fbe9e7"))];
        // Petals: soft overlapping circles in two corners.
        [[0.02, 0.02, 0.2, "#f3c6c8"], [0.13, -0.03, 0.14, "#eeb4b8"], [-0.04, 0.12, 0.13, "#f7d9d4"], [0.2, 0.08, 0.07, "#e9a3a9"],
         [0.82, 0.86, 0.2, "#f3c6c8"], [0.74, 0.92, 0.13, "#eeb4b8"], [0.9, 0.76, 0.12, "#f7d9d4"], [0.7, 0.82, 0.07, "#e9a3a9"]].forEach(function (p) {
          items.push(circle({ left: W * p[0] - W * p[2], top: H * p[1] - W * p[2] * 0.6, radius: W * p[2], fill: p[3], opacity: 0.7, name: "Petal" }));
        });
        items.push(new fabric.Path("M0 60 C 60 0 140 0 200 60 C 140 40 60 40 0 60 Z", { left: W * 0.2, top: H * 0.17, fill: "#8fb39a", opacity: 0.8,
          scaleX: 0.9, scaleY: 0.9, angle: -20, name: "Leaf" }));
        items.push(new fabric.Path("M0 60 C 60 0 140 0 200 60 C 140 40 60 40 0 60 Z", { left: W * 0.62, top: H * 0.8, fill: "#8fb39a", opacity: 0.8,
          scaleX: 0.9, scaleY: 0.9, angle: 160, name: "Leaf" }));
        var k = eventScale() * (H < W * 1.2 ? 0.7 : 1);
        return [items.concat(fillBody(info, { accent: "#b8737a", ink: "#4a3436", names: "#a4545e", muted: "#8a6f71" },
          { x: s + 70, w: W - 2 * s - 140, y: s + 120, k: k, max: k * 1.35 }, H * 0.2, H * 0.8))];
      } },
      { id: "emerald", label: "Emerald", build: async function (info) {
        var W = kit.W(), H = kit.H(), s = kit.safe() + 26, gold = "#d9b46a", items = [kit.makeBg(kit.grad("#11493a", "#062219"))];
        items.push(rect({ left: s, top: s, width: W - 2 * s, height: H - 2 * s, fill: "", stroke: gold, strokeWidth: 2.5, name: "Frame" }));
        items.push(rect({ left: s + 18, top: s + 18, width: W - 2 * s - 36, height: H - 2 * s - 36, fill: "", stroke: gold, strokeWidth: 1, opacity: 0.7, name: "Frame" }));
        // Art-deco fans at top and bottom.
        for (var i = -3; i <= 3; i++) {
          items.push(line(W / 2, s + 18, W / 2 + i * 46, s + 120, gold, 1.4, { opacity: 0.8, name: "Fan" }));
          items.push(line(W / 2, H - s - 18, W / 2 + i * 46, H - s - 120, gold, 1.4, { opacity: 0.8, name: "Fan" }));
        }
        var k = eventScale() * (H < W * 1.2 ? 0.7 : 1);
        return [items.concat(fillBody(info, { accent: gold, ink: "#eef5ef", names: gold, muted: "#b9cfc1" },
          { x: s + 60, w: W - 2 * s - 120, y: s + 150, k: k, max: k * 1.4 }, s + 150, H - s - 150))];
      } }
    ];

    // The phase 1 library (design-themes.js) adds its templates to these lists (DEC-041).
    var X = window.dsThemes ? window.dsThemes(kit, { rect: rect, circle: circle, line: line, fit: fit, lines: lines, check: check, dot: dot,
      flourish: flourish, ornament: ornament, fillBody: fillBody, eventWords: eventWords }) : {};
    if (X.certFields) FIELDS.certificate = X.certFields;
    function allDefaults(kind) { return kind === "certificate" && X.certDefaults ? X.certDefaults() : defaults(kind); }
    return {
      templates: { poster: X.poster || [], flyer: FLYER.concat(X.flyer || []), card: CARD, profile: PROFILE, event: EVENT.concat(X.event || []),
        certificate: X.certificate || [] },
      defaults: allDefaults,
      fields: FIELDS,
      choices: CHOICES,
      pageNames: { card: ["Front", "Back"] }
    };
  };
})();
