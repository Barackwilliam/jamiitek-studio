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
  chips("data-kind", function (k) {
    document.querySelectorAll("#db-designs li").forEach(function (li) { li.hidden = k !== "all" && li.dataset.kind !== k; });
  });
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
