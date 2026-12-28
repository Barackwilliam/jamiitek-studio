// Copy buttons for the content pack's captions (no inline scripts: CSP).
document.addEventListener("click", function (event) {
  var button = event.target.closest("[data-copy]");
  if (!button) return;
  var source = document.getElementById(button.getAttribute("data-copy"));
  if (!source || !navigator.clipboard) return;
  navigator.clipboard.writeText(source.innerText.trim()).then(function () {
    var label = button.textContent;
    button.textContent = button.getAttribute("data-done") || "Copied";
    setTimeout(function () { button.textContent = label; }, 1800);
  });
});
