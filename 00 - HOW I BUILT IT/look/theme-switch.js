/* LIGHT / DARK: picks the colours before the page shows (the Mac's setting, or the reader's last choice)
   and runs the ☀ / ☾ button in the top bar.
   Called by: OPEN ME.html and every page in chapters/ (<script> in <head>, so the page never flashes white)
   Uses:      journey.css (its [data-theme="dark"] colours) */

(function () {
  var SAVED_KEY = "how-i-built-it-theme";
  var systemDark = window.matchMedia("(prefers-color-scheme: dark)");

  function getSavedTheme() {
    try { return localStorage.getItem(SAVED_KEY); } catch (error) { return null; }
  }

  function saveTheme(theme) {
    try { localStorage.setItem(SAVED_KEY, theme); } catch (error) { /* a locked-down browser: just don't remember */ }
  }

  function applyTheme(theme) {
    document.documentElement.setAttribute("data-theme", theme);
    var button = document.querySelector(".theme-switch");
    if (button) {
      button.textContent = theme === "dark" ? "☀ בהיר" : "☾ כהה";
      button.setAttribute("aria-label", theme === "dark" ? "עבור לתצוגה בהירה" : "עבור לתצוגה כהה");
    }
  }

  function startingTheme() {
    return getSavedTheme() || (systemDark.matches ? "dark" : "light");
  }

  applyTheme(startingTheme());

  systemDark.addEventListener("change", function () {
    if (!getSavedTheme()) applyTheme(startingTheme());
  });

  document.addEventListener("DOMContentLoaded", function () {
    applyTheme(startingTheme());
    var button = document.querySelector(".theme-switch");
    if (!button) return;
    button.addEventListener("click", function () {
      var next = document.documentElement.getAttribute("data-theme") === "dark" ? "light" : "dark";
      saveTheme(next);
      applyTheme(next);
    });
  });
})();
