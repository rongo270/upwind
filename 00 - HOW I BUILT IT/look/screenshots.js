/* SCREENSHOTS: turns every <figure class="shot" data-shot="7"> into the picture screenshots/07.png
   (or .jpg / .jpeg / .webp). While the file isn't there yet it shows a neat "צילום מסך 7" box instead.
   A click on a picture opens it big; a click or Escape closes it.
   Called by: OPEN ME.html and every page in chapters/ (<script> at the end of <body>; <body data-root="../">)
   Uses:      journey.css (.shot, .shot-missing, .lightbox), the files in ../screenshots/ */

(function () {
  var ENDINGS = ["png", "jpg", "jpeg", "webp"];

  function fileNameFor(number, ending) {
    return (number < 10 ? "0" : "") + number + "." + ending;
  }

  function showMissingBox(figure, number) {
    var box = document.createElement("div");
    box.className = "shot-missing";
    var icon = document.createElement("span");
    icon.className = "icon";
    icon.textContent = "📷";
    var title = document.createElement("b");
    title.textContent = "צילום מסך " + number;
    var path = document.createElement("code");
    path.textContent = "screenshots/" + fileNameFor(number, "png");
    box.append(icon, title, path);
    figure.prepend(box);
  }

  function tryEnding(figure, number, root, index) {
    if (index >= ENDINGS.length) { showMissingBox(figure, number); return; }
    var picture = new Image();
    picture.alt = "צילום מסך " + number + (figure.dataset.alt ? " - " + figure.dataset.alt : "");
    picture.onload = function () { figure.prepend(picture); };
    picture.onerror = function () { tryEnding(figure, number, root, index + 1); };
    picture.src = root + "screenshots/" + fileNameFor(number, ENDINGS[index]);
  }

  function addNumberToCaption(figure, number) {
    var caption = figure.querySelector("figcaption");
    if (!caption) {
      caption = document.createElement("figcaption");
      figure.appendChild(caption);
    }
    var badge = document.createElement("span");
    badge.className = "shot-number";
    badge.textContent = "[" + number + "]";
    caption.prepend(badge);
  }

  function openBig(picture) {
    var box = document.createElement("div");
    box.className = "lightbox";
    box.setAttribute("role", "dialog");
    box.setAttribute("aria-label", picture.alt);
    var big = document.createElement("img");
    big.src = picture.src;
    big.alt = picture.alt;
    var hint = document.createElement("p");
    hint.textContent = picture.alt + " · לחיצה או Esc לסגירה";
    var inner = document.createElement("div");
    inner.append(big, hint);
    box.appendChild(inner);
    function close() { box.remove(); document.removeEventListener("keydown", onKey); }
    function onKey(event) { if (event.key === "Escape") close(); }
    box.addEventListener("click", close);
    document.addEventListener("keydown", onKey);
    document.body.appendChild(box);
  }

  document.addEventListener("DOMContentLoaded", function () {
    var root = document.body.dataset.root || "";
    document.querySelectorAll("figure.shot[data-shot]").forEach(function (figure) {
      var number = Number(figure.dataset.shot);
      addNumberToCaption(figure, number);
      tryEnding(figure, number, root, 0);
    });
    document.addEventListener("click", function (event) {
      if (event.target.matches(".shot img")) openBig(event.target);
    });
  });
})();
