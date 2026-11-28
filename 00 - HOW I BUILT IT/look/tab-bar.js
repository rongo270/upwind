/* THE CHAPTER TABS: the list of the 10 chapters (ONE place), and from it, inside the chapters:
   - the tab bar under the top bar: ONE compact row (the app 1-6, AWS 7-10); a narrow window scrolls it
     sideways, with the current chapter brought into view
   - on a phone instead: one "chapter" menu (a dropdown) - easier to tap than 11 small buttons
   - back / next at the bottom of a chapter.
   The home page has NO tab bar (Ron: it looked crowded) - its בקצרה cards lead into the chapters.
   Called by: OPEN ME.html (<body data-tab="home">: it has no #tabs, so nothing is built there) and every page in chapters/
              (<body data-tab="N" data-root="../">)
   Uses:      journey.css (.tabs, .tab-group, .tab-menu, .chapter-nav) */

(function () {
  var GROUPS = [
    { title: "האפליקציה", tabs: [
      { file: "01-first-steps.html", title: "צעדים ראשונים" },
      { file: "02-file-upload.html", title: "העלאת קובץ" },
      { file: "03-file-structure.html", title: "מבנה הקובץ" },
      { file: "04-file-parts.html", title: "חלקי הקובץ" },
      { file: "05-file-score.html", title: "ציון הקובץ" },
      { file: "06-history.html", title: "היסטוריית פעולות" }
    ] },
    { title: "AWS", tabs: [
      { file: "07-terraform-and-aws.html", title: "Terraform והקמת AWS" },
      { file: "08-load-balancer.html", title: "Load Balancer" },
      { file: "09-monitoring.html", title: "ניטור" },
      { file: "10-extra.html", title: "תוספות" }
    ] }
  ];
  var TABS = GROUPS.reduce(function (all, group) { return all.concat(group.tabs); }, []);

  function chapterHref(root, tab) { return root + "chapters/" + tab.file; }

  function makeTab(href, number, title, isCurrent) {
    var tab = document.createElement("a");
    tab.href = href;
    if (isCurrent) { tab.className = "current"; tab.setAttribute("aria-current", "page"); }
    var badge = document.createElement("span");
    badge.className = "num";
    badge.textContent = number;
    var words = document.createElement("span");
    words.textContent = title;
    tab.append(badge, words);
    return tab;
  }

  function buildButtons(bar, root, current) {
    var buttons = document.createElement("div");
    buttons.className = "tab-buttons";
    buttons.appendChild(makeTab(root + "OPEN%20ME.html", "⌂", "בית", current === "home"));
    var number = 0;
    GROUPS.forEach(function (group) {
      var box = document.createElement("div");
      box.className = "tab-group";
      var label = document.createElement("span");
      label.className = "tab-group-title";
      label.textContent = group.title;
      box.appendChild(label);
      group.tabs.forEach(function (tab) {
        number += 1;
        box.appendChild(makeTab(chapterHref(root, tab), number, tab.title, current === String(number)));
      });
      buttons.appendChild(box);
    });
    bar.appendChild(buttons);
  }

  function addOption(list, value, text, isCurrent) {
    var option = document.createElement("option");
    option.value = value;
    option.textContent = text;
    option.selected = isCurrent;
    list.appendChild(option);
  }

  function buildPhoneMenu(bar, root, current) {
    var menu = document.createElement("select");
    menu.className = "tab-menu";
    menu.setAttribute("aria-label", "מעבר לפרק");
    addOption(menu, root + "OPEN%20ME.html", "⌂ בית", current === "home");
    var number = 0;
    GROUPS.forEach(function (group) {
      var part = document.createElement("optgroup");
      part.label = group.title;
      group.tabs.forEach(function (tab) {
        number += 1;
        addOption(part, chapterHref(root, tab), number + ". " + tab.title, current === String(number));
      });
      menu.appendChild(part);
    });
    menu.addEventListener("change", function () { location.href = menu.value; });
    bar.appendChild(menu);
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
    var previous = TABS[index - 1];
    var next = TABS[index + 1];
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
    var bar = document.getElementById("tabs");
    if (bar) {
      bar.setAttribute("aria-label", "הפרקים");
      buildButtons(bar, root, current);
      buildPhoneMenu(bar, root, current);
      var currentTab = bar.querySelector("a.current");
      if (currentTab) currentTab.scrollIntoView({ block: "nearest", inline: "center" });  // a narrow window: still seen
    }
    if (current !== "home") buildBackAndNext(root, current);
  });
})();
