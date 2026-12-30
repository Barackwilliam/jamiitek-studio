/* Trying the studio without an account (DEC-047). design-studio.js tells this file about each change ("ds:change")
   and about save, download and upload ("ds:gate"). After a few changes, or on those, a small window asks the visitor
   to create a free account or log in. The forms are sent in the background, so the page never leaves the editor until
   the account is ready; then the design (already kept on this device) opens again inside the new account. */
(function () {
  "use strict";
  var root = document.getElementById("ds");
  if (!root) return;
  var $ = function (id) { return document.getElementById(id); };

  // After sign-up the editor opens again with the design moved into the account: say so once.
  root.addEventListener("ds:claimed", function () {
    var toast = $("gg-toast");
    if (!toast) return;
    toast.hidden = false;
    requestAnimationFrame(function () { toast.classList.add("is-in"); });
    setTimeout(function () { toast.classList.remove("is-in"); setTimeout(function () { toast.hidden = true; }, 400); }, 4200);
  });

  var dlg = $("gg");
  if (!dlg) return;
  var D = JSON.parse($("ds-data").textContent);
  var AFTER = parseInt(dlg.getAttribute("data-after"), 10) || 5;
  var HARD = dlg.getAttribute("data-hard") === "1";
  var KEY = "jt-guest-changes";
  var changes = 0, prompts = 0, locked = false, sending = false;
  try { changes = parseInt(sessionStorage.getItem(KEY), 10) || 0; } catch (e) { /* private mode */ }
  var reduce = window.matchMedia("(prefers-reduced-motion: reduce)").matches;

  // ------------------------------------------------------------------ open and close
  function title(reason) {
    var h = $("gg-title");
    h.textContent = h.getAttribute("data-" + reason) || h.getAttribute("data-continue");
  }
  async function preview() {
    var img = $("gg-thumb");
    try {
      var got = window.dsStudio && window.dsStudio.keep ? await window.dsStudio.keep() : null;
      var url = got ? got.thumb : (window.dsStudio && window.dsStudio.thumb ? await window.dsStudio.thumb() : "");
      if (url) { img.src = url; img.closest(".gg-preview").classList.add("has-img"); }
    } catch (e) { /* the window works without a preview */ }
  }
  function open(reason, must) {
    if (dlg.open) { title(reason); return; }
    locked = !!must;
    title(reason);
    $("gg-x").hidden = locked;
    $("gg-later").hidden = locked;
    $("gg-home").hidden = !locked;
    dlg.classList.remove("is-out");
    if (dlg.showModal) dlg.showModal(); else dlg.setAttribute("open", "");
    document.documentElement.classList.add("gg-lock");
    preview();
    setTimeout(function () {
      var first = dlg.querySelector(".gg-form:not([hidden]) input:not([type=hidden])");
      // On phones the keyboard would cover the window, so only the title takes focus there.
      if (first && !window.matchMedia("(pointer: coarse)").matches) first.focus({ preventScroll: true });
      else $("gg-title").focus({ preventScroll: true });
    }, reduce ? 0 : 260);
  }
  function close() {
    if (locked || sending || !dlg.open) return;
    dlg.classList.add("is-out");
    setTimeout(function () {
      dlg.classList.remove("is-out");
      if (dlg.close) dlg.close(); else dlg.removeAttribute("open");
      document.documentElement.classList.remove("gg-lock");
    }, reduce ? 0 : 220);
  }
  dlg.addEventListener("cancel", function (e) { e.preventDefault(); close(); });
  dlg.addEventListener("click", function (e) { if (e.target === dlg) close(); });
  $("gg-x").addEventListener("click", close);
  $("gg-later").addEventListener("click", close);
  document.addEventListener("click", function (e) {
    var b = e.target.closest("[data-gate-open]");
    if (b) open(b.getAttribute("data-gate-open"), false);
  });

  // The first window after a few changes may be closed (unless GUEST_GATE_HARD); the next one, after as many more
  // changes, has to be answered. Saving, downloading and adding photos always open it, and may be closed.
  root.addEventListener("ds:change", function () {
    changes += 1;
    try { sessionStorage.setItem(KEY, String(changes)); } catch (e) { /* private mode */ }
    if (changes >= AFTER * (prompts + 1) && !dlg.open) {
      prompts += 1;
      open("continue", HARD || prompts > 1);
    }
  });
  root.addEventListener("ds:gate", function (e) { open((e.detail && e.detail.reason) || "save", false); });
  if (changes >= AFTER) prompts = 1;

  // ------------------------------------------------------------------ tabs
  var tabs = [$("gg-tab-signup"), $("gg-tab-login")], forms = [$("gg-signup"), $("gg-login")];
  function tab(i) {
    tabs.forEach(function (t, j) {
      t.classList.toggle("is-on", i === j); t.setAttribute("aria-selected", i === j ? "true" : "false");
      t.tabIndex = i === j ? 0 : -1; forms[j].hidden = i !== j;
    });
    dlg.querySelector(".gg-tabs").classList.toggle("is-login", i === 1);
    var first = forms[i].querySelector("input:not([type=hidden])");
    if (first && !window.matchMedia("(pointer: coarse)").matches) first.focus({ preventScroll: true });
  }
  tabs.forEach(function (t, i) {
    t.addEventListener("click", function () { tab(i); });
    t.addEventListener("keydown", function (e) {
      if (e.key === "ArrowRight" || e.key === "ArrowLeft") { e.preventDefault(); tab(1 - i); tabs[1 - i].focus(); }
    });
  });
  dlg.addEventListener("click", function (e) {
    var eye = e.target.closest("[data-eye]");
    if (!eye) return;
    var input = eye.parentNode.querySelector("input");
    var show = input.type === "password";
    input.type = show ? "text" : "password";
    eye.setAttribute("aria-pressed", show ? "true" : "false");
  });

  // ------------------------------------------------------------------ sending the forms
  function clearErrors(form) {
    form.querySelectorAll(".gg-field").forEach(function (f) { f.classList.remove("has-error"); });
    form.querySelectorAll(".gg-field-error").forEach(function (p) { p.remove(); });
    var all = form.querySelector("[data-error-for='__all__']"); all.hidden = true; all.textContent = "";
  }
  function showErrors(form, errors) {
    var focus = null;
    Object.keys(errors || {}).forEach(function (name) {
      var input = form.querySelector("[name='" + name + "']");
      var text = (errors[name] || []).join(" ");
      if (input) {
        var field = input.closest(".gg-field");
        field.classList.add("has-error");
        var p = document.createElement("p"); p.className = "gg-field-error"; p.textContent = text;
        field.appendChild(p);
        if (!focus) focus = input;
      } else {
        var all = form.querySelector("[data-error-for='__all__']");
        all.textContent = text; all.hidden = false;
      }
    });
    if (focus) focus.focus();
    form.classList.remove("is-shake"); void form.offsetWidth; form.classList.add("is-shake");
  }
  function claimUrl(kept) {
    var q = new URLSearchParams({ kind: (kept && kept.kind) || D.kind, format: (kept && kept.format) || D.format });
    if (kept && kept.local) q.set("local", kept.local);
    else {
      if (D.start.event) q.set("event", D.start.event);
      if (D.start.template) q.set("template", D.start.template);
    }
    return D.urls.claim + "?" + q.toString();
  }
  async function done() {
    $("gg-panel").hidden = true;
    $("gg-done").hidden = false;
    dlg.classList.add("is-done");
    var kept = null;
    try { kept = window.dsStudio && window.dsStudio.keep ? await window.dsStudio.keep() : null; } catch (e) { /* open a fresh copy */ }
    try { sessionStorage.removeItem(KEY); } catch (e) { /* private mode */ }
    setTimeout(function () { window.location.assign(claimUrl(kept)); }, reduce ? 0 : 900);
  }
  forms.forEach(function (form) {
    form.addEventListener("submit", async function (e) {
      e.preventDefault();
      if (sending) return;
      clearErrors(form);
      var go = form.querySelector(".gg-go");
      sending = true; go.disabled = true; go.classList.add("is-busy");
      try {
        var res = await fetch(form.action, { method: "POST", body: new FormData(form), credentials: "same-origin",
          headers: { "X-Studio-Modal": "1", "Accept": "application/json" } });
        var body = null;
        try { body = await res.json(); } catch (err) { body = null; }
        // Already logged in (another tab) also counts as done: the log-in page then answers with a redirect.
        if ((body && body.ok) || (!body && res.ok)) { await done(); return; }
        showErrors(form, (body && body.errors) || { __all__: [dlg.getAttribute("data-failed")] });
      } catch (err) {
        showErrors(form, { __all__: [dlg.getAttribute("data-failed")] });
      }
      sending = false; go.disabled = false; go.classList.remove("is-busy");
    });
  });
})();
