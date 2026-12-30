/* Public home page (DEC-046): the first hero photo loads with the page; the other photos are asked for only after
   the page has loaded, so a visitor on a slow phone sees the page first. */
(function () {
  function ready() {
    var hero = document.querySelector(".lp-hero");
    if (hero) hero.classList.add("is-loaded");
  }
  if (document.readyState === "complete") setTimeout(ready, 400);
  else window.addEventListener("load", function () { setTimeout(ready, 400); });
})();
