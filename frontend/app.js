// All the text on the page, in both languages.
const TEXTS = {
  en: {
    title: "Phishing Detector",
    hello: "Hello World",
    toggleLabel: "Switch to Hebrew",
  },
  he: {
    title: "גלאי פישינג",
    hello: "שלום עולם",
    toggleLabel: "החלפה לאנגלית",
  },
};

const toggle = document.getElementById("lang-toggle");

function setLanguage(lang) {
  const t = TEXTS[lang];

  // Hebrew reads right-to-left, English left-to-right.
  document.documentElement.lang = lang;
  document.documentElement.dir = lang === "he" ? "rtl" : "ltr";
  document.title = t.title;

  // Every element with data-i18n="key" gets the text for that key.
  document.querySelectorAll("[data-i18n]").forEach((el) => {
    el.textContent = t[el.dataset.i18n];
  });

  toggle.dataset.current = lang;
  toggle.setAttribute("aria-label", t.toggleLabel);

  // Remember the choice for next time (can fail in private windows — that's fine).
  try {
    localStorage.setItem("lang", lang);
  } catch (e) {}
}

function savedLanguage() {
  try {
    return localStorage.getItem("lang") === "he" ? "he" : "en";
  } catch (e) {
    return "en";
  }
}

toggle.addEventListener("click", () => {
  setLanguage(document.documentElement.lang === "he" ? "en" : "he");
});

setLanguage(savedLanguage());
