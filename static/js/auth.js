// Log-in and sign-up helpers: show or hide the password, and live password
// checks. Kept in a file because the Content-Security-Policy allows no inline
// scripts. The server checks everything again; this only helps people type.
(function () {
  document.addEventListener("click", function (event) {
    var button = event.target.closest("[data-reveal]");
    if (!button) return;
    var input = document.getElementById(button.getAttribute("data-reveal"));
    if (!input) return;
    var show = input.type === "password";
    input.type = show ? "text" : "password";
    button.setAttribute("aria-pressed", show ? "true" : "false");
    button.setAttribute("aria-label", button.getAttribute(show ? "data-label-hide" : "data-label-show"));
    input.focus();
  });

  var box = document.querySelector("[data-strength-for]");
  if (!box) return;
  var password = document.getElementById(box.getAttribute("data-strength-for"));
  var name = document.getElementById(box.getAttribute("data-name-for"));
  var email = document.getElementById(box.getAttribute("data-email-for"));
  if (!password) return;
  password.setAttribute("aria-describedby", "pw-checks");
  box.querySelector(".pw-checks").id = "pw-checks";

  function personal(value) {
    var lower = value.toLowerCase();
    var words = [];
    if (name && name.value) words = words.concat(name.value.toLowerCase().split(/\s+/));
    if (email && email.value) words.push(email.value.toLowerCase().split("@")[0]);
    return words.some(function (word) { return word.length >= 3 && lower.indexOf(word) !== -1; });
  }

  function update() {
    var value = password.value;
    box.hidden = value.length === 0;
    var checks = {
      length: value.length >= 8,
      mixed: value.length > 0 && !/^\d+$/.test(value),
      personal: value.length > 0 && !personal(value)
    };
    var score = 0;
    Object.keys(checks).forEach(function (key) {
      var item = box.querySelector('[data-check="' + key + '"]');
      if (item) item.classList.toggle("ok", checks[key]);
      if (checks[key]) score += 1;
    });
    if (checks.length && value.length >= 12 && /[^A-Za-z0-9]/.test(value) && /[A-Z]/.test(value)) score += 1;
    box.setAttribute("data-score", String(value.length ? score : 0));
  }

  ["input", "change"].forEach(function (type) {
    password.addEventListener(type, update);
    if (name) name.addEventListener(type, update);
    if (email) email.addEventListener(type, update);
  });
  update();
})();
