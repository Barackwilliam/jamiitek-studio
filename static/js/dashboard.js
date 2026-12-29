/* Studio dashboard (DEC-039): search and filter the tiles, the template gallery and the designs, switch business. */
(function () {
  "use strict";
  var $ = function (id) { return document.getElementById(id); };
  function chips(attr, onPick) {
    document.querySelectorAll("[" + attr + "]").forEach(function (b) {
      b.addEventListener("click", function () {
        document.querySelectorAll("[" + attr + "]").forEach(function (o) { o.classList.toggle("is-on", o === b); o.setAttribute("aria-pressed", String(o === b)); });
        onPick(b.getAttribute(attr));
      });
    });
  }
  var group = "all", query = "";
  function filterTiles() {
    var shown = 0;
    document.querySelectorAll("#db-tiles .db-tile").forEach(function (li) {
      var ok = (group === "all" || li.dataset.group === group) && (!query || li.dataset.search.indexOf(query) !== -1);
      li.hidden = !ok; if (ok) shown++;
    });
    var none = $("db-no-match"); if (none) none.hidden = shown > 0;
    // Search also opens every template row and hides rows with nothing that matches.
    document.querySelectorAll("#db-gallery .db-row").forEach(function (row) {
      var any = false;
      row.querySelectorAll("li").forEach(function (li) { li.hidden = !!query && (li.dataset.search || "").indexOf(query) === -1; if (!li.hidden) any = true; });
      row.hidden = !any;
      row.classList.toggle("is-open", !!query);
    });
  }
  chips("data-group", function (g) { group = g; filterTiles(); });
  // "See all" turns a sideways row into a full grid.
  document.querySelectorAll("[data-all]").forEach(function (b) {
    b.addEventListener("click", function () {
      var row = b.closest(".db-row"), open = !row.classList.contains("is-open");
      row.classList.toggle("is-open", open);
      b.setAttribute("aria-expanded", String(open));
      b.textContent = open ? b.dataset.less : b.dataset.more;
    });
  });
  var kindNow = "all";
  function filterDesigns() {
    document.querySelectorAll(".db-designs li").forEach(function (li) { li.hidden = kindNow !== "all" && li.dataset.kind !== kindNow; });
  }
  chips("data-kind", function (k) { kindNow = k; filterDesigns(); });

  // Designs kept on this device (DEC-042).
  var S = window.StudioStore, list = $("db-local"), cfg = $("db-device") ? JSON.parse($("db-device").textContent) : null;
  function ago(ms) {
    var m = Math.round((Date.now() - ms) / 60000);
    if (m < 1) return list.dataset.justNow;
    if (m < 60) return m + " min";
    if (m < 60 * 24) return Math.round(m / 60) + " h";
    return new Date(ms).toLocaleDateString();
  }
  function say(msg) { var p = $("db-device-msg"); p.textContent = msg; p.hidden = !msg; }
  async function showDevice() {
    if (!S || !list || !cfg || !(await S.available())) return;
    $("db-device-box").hidden = false;
    var designs = await S.listDesigns();
    list.textContent = "";
    designs.forEach(function (d) {
      var li = document.createElement("li"); li.dataset.kind = d.kind;
      var a = document.createElement("a");
      a.href = cfg.editor.replace("999999", encodeURIComponent(d.projectId)) + "?kind=" + encodeURIComponent(d.kind) + "&format=" + encodeURIComponent(d.format) + "&local=" + encodeURIComponent(d.id);
      var th = document.createElement("span"); th.className = "db-thumb";
      if (d.thumb && /^data:image\//.test(d.thumb)) { var img = document.createElement("img"); img.src = d.thumb; img.alt = ""; img.loading = "lazy"; th.appendChild(img); }
      var b = document.createElement("b"); b.textContent = (d.title || "").slice(0, 40);
      var s1 = document.createElement("small");
      s1.textContent = (cfg.kinds[d.kind] || d.kind) + " · " + (d.format === "custom" ? d.width + " × " + d.height : (cfg.formats[d.format] || d.format)) +
        (d.pages > 1 ? " · " + d.pages + " " + list.dataset.pages : "");
      var s2 = document.createElement("small"); s2.textContent = (d.projectName || "") + " · " + ago(d.updatedAt);
      a.append(th, b, s1, s2);
      var del = document.createElement("button"); del.type = "button"; del.className = "db-del"; del.textContent = list.dataset.delete;
      del.addEventListener("click", async function () {
        if (!window.confirm(list.dataset.confirm)) return;
        await S.deleteDesign(d.id); showDevice();
      });
      li.append(a, del);
      list.appendChild(li);
    });
    $("db-local-empty").hidden = designs.length > 0 || !!$("db-designs");
    filterDesigns();
  }
  // Server designs (DEC-043): ask before a delete form is sent.
  document.querySelectorAll("form[data-confirm]").forEach(function (f) {
    f.addEventListener("submit", function (e) { if (!window.confirm(f.dataset.confirm)) e.preventDefault(); });
  });
  if ($("db-backup")) $("db-backup").addEventListener("click", async function () {
    var blob = await S.backup(), a = document.createElement("a");
    a.href = URL.createObjectURL(blob);
    a.download = "jamiitek-studio-nakala-" + new Date().toISOString().slice(0, 10) + ".json";
    document.body.appendChild(a); a.click(); a.remove();
    setTimeout(function () { URL.revokeObjectURL(a.href); }, 4000);
    say(list.dataset.backedUp);
  });
  if ($("db-restore")) $("db-restore").addEventListener("change", async function () {
    var file = this.files[0]; this.value = "";
    if (!file) return;
    try {
      var got = await S.restore(file);
      say(list.dataset.restored.replace("%(designs)s", got.designs).replace("%(photos)s", got.photos));
      showDevice();
    } catch (e) { say(list.dataset.badFile); }
  });
  showDevice();
  var search = $("db-search");
  if (search) search.addEventListener("input", function () {
    query = this.value.trim().toLowerCase();
    filterTiles();
  });
  var biz = $("db-biz");
  if (biz) biz.addEventListener("change", function () { this.form.submit(); });
  // Highlight the menu item of the section in view.
  var links = Array.prototype.slice.call(document.querySelectorAll(".db-nav a"));
  if ("IntersectionObserver" in window) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (e) {
        if (!e.isIntersecting) return;
        links.forEach(function (a) { a.classList.toggle("is-on", a.getAttribute("href") === "#" + e.target.id); });
      });
    }, { rootMargin: "-40% 0px -55% 0px" });
    links.forEach(function (a) { var t = document.querySelector(a.getAttribute("href")); if (t) io.observe(t); });
  }
})();
