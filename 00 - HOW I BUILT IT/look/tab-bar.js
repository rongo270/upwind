/* THE CHAPTER TABS: the list of the 10 chapters (ONE place), and from it the tab bar under the top bar on every
   page (home + 10), plus back / next at the bottom of a chapter. ready: false = not rebuilt yet, shown dimmed.
   Called by: OPEN ME.html (<body data-tab="home">) and every page in chapters/ (<body data-tab="N" data-root="../">)
   Uses:      journey.css (.tabs, .chapter-nav) */

(function () {
  var TABS = [
    { file: "01-first-steps.html", title: "צעדים ראשונים", ready: true },
    { file: "02-file-upload.html", title: "העלאת קובץ", ready: true },
    { file: "03-file-structure.html", title: "מבנה הקובץ", ready: true },
    { file: "04-file-parts.html", title: "חלקי הקובץ", ready: true },
    { file: "05-file-score.html", title: "ציון הקובץ", ready: true },
    { file: "06-history.html", title: "היסטוריית פעולות", ready: true },
    { file: "07-terraform-and-aws.html", title: "Terraform והקמת AWS", ready: true },
    { file: "08-load-balancer.html", title: "Load Balancer", ready: true },
    { file: "09-monitoring.html", title: "ניטור", ready: true },
    { file: "10-extra.html", title: "תוספות", ready: true }
  ];

  function chapterHref(root, tab) { return root + "chapters/" + tab.file; }

  function addTab(bar, href, number, title, isCurrent, isReady) {
    var item = document.createElement(isReady ? "a" : "span");
    if (isReady) item.href = href;
    else { item.className = "soon"; item.title = "בקרוב"; }
    if (isCurrent) { item.className = "current"; item.setAttribute("aria-current", "page"); }
    var badge = document.createElement("span");
    badge.className = "num";
    badge.textContent = number;
    var words = document.createElement("span");
    words.textContent = title;
    item.append(badge, words);
    bar.appendChild(item);
    return item;
  }

  function buildTabs(root, current) {
    var bar = document.getElementById("tabs");
    if (!bar) return;
    bar.setAttribute("aria-label", "הפרקים");
    addTab(bar, root + "OPEN%20ME.html", "⌂", "בית", current === "home", true);
    TABS.forEach(function (tab, index) {
      var item = addTab(bar, chapterHref(root, tab), index + 1, tab.title, current === String(index + 1), tab.ready);
      if (current === String(index + 1)) item.scrollIntoView({ block: "nearest", inline: "center" });
    });
  }

  function makeLink(href, className, small, big) {
    var link = document.createElement("a");
    link.href = href;
    link.className = className;
    var smallText = document.createElement("small");
    smallText.textContent = small;
    var bigText = document.createElement("b");
    bigText.textContent = big;
    link.append(smallText, bigText);
    return link;
  }

  function buildBackAndNext(root, current) {
    var nav = document.getElementById("chapter-nav");
    if (!nav) return;
    var index = Number(current) - 1;
    var previous = TABS.slice(0, index).reverse().find(function (tab) { return tab.ready; });
    var next = TABS.slice(index + 1).find(function (tab) { return tab.ready; });
    nav.appendChild(previous
      ? makeLink(chapterHref(root, previous), "previous", "→ הפרק הקודם", previous.title)
      : makeLink(root + "OPEN%20ME.html", "previous", "→ חזרה", "בית"));
    nav.appendChild(next
      ? makeLink(chapterHref(root, next), "next", "הפרק הבא ←", next.title)
      : makeLink(root + "OPEN%20ME.html", "next", "חזרה ←", "בית"));
  }

  document.addEventListener("DOMContentLoaded", function () {
    var root = document.body.dataset.root || "";
    var current = document.body.dataset.tab || "home";
    buildTabs(root, current);
    if (current !== "home") buildBackAndNext(root, current);
  });
})();
