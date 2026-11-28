/* SUB-TABS inside a chapter: <div class="subtabs"> with <button data-sub="x"> and <section class="subpanel"
   data-sub="x">. Shows one panel at a time; the address remembers it (#x), so a link can open a sub-tab directly.
   A button marked hidden is left out (a part kept for later): its panel stays hidden, even from the address.
   Called by: chapters/01-first-steps.html, chapters/03-file-structure.html, chapters/aws-monitoring.html,
              chapters/phishing-detection.html (<script> at the end of <body>)
   Uses:      journey.css (.subtabs, .subpanel) */

(function () {
  function show(buttons, panels, name, updateAddress) {
    buttons.forEach(function (button) {
      button.setAttribute("aria-selected", button.dataset.sub === name ? "true" : "false");
    });
    panels.forEach(function (panel) { panel.hidden = panel.dataset.sub !== name; });
    if (updateAddress) history.replaceState(null, "", "#" + name);
  }

  document.addEventListener("DOMContentLoaded", function () {
    var buttons = Array.prototype.slice.call(document.querySelectorAll(".subtabs button[data-sub]:not([hidden])"));
    var panels = Array.prototype.slice.call(document.querySelectorAll(".subpanel[data-sub]"));
    if (!buttons.length) return;
    buttons.forEach(function (button) {
      button.setAttribute("role", "tab");
      button.type = "button";
      button.addEventListener("click", function () { show(buttons, panels, button.dataset.sub, true); });
    });
    var fromAddress = location.hash.slice(1);
    var known = buttons.some(function (button) { return button.dataset.sub === fromAddress; });
    show(buttons, panels, known ? fromAddress : buttons[0].dataset.sub, false);
  });
})();
