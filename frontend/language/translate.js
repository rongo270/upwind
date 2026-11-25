// Puts the text in the current language into the page.
// Any element with data-i18n="key" gets that key's text from texts.js.
// data-i18n-placeholder and data-i18n-label do the same for placeholder and aria-label.
import { TEXTS } from "./texts.js";

let currentLanguage = "en";

export function getLanguage() {
  return currentLanguage;
}

// Switches the whole page to "en" or "he" (Hebrew also turns the page right-to-left).
export function setLanguage(language) {
  currentLanguage = language;
  document.documentElement.lang = language;
  document.documentElement.dir = language === "he" ? "rtl" : "ltr";
  document.title = translate("appName");
  fillPageTexts();
}

// Returns the text for a key, with blanks like {name} filled in — EVERY time a blank appears
// ("… isn't {brand}'s" can use {brand} twice).
export function translate(key, values = {}) {
  let text = TEXTS[currentLanguage][key] ?? key;
  for (const [name, value] of Object.entries(values)) {
    // ⁨ … ⁩ keep an English file name readable inside Hebrew text.
    text = text.replaceAll(`{${name}}`, `⁨${value}⁩`);
  }
  return text;
}

// Use this from code to put text into an element. It remembers the key,
// so the text changes language by itself when the user switches language.
export function setTranslatedText(element, key, values = {}) {
  element.dataset.i18n = key;
  element.dataset.i18nValues = JSON.stringify(values);
  element.textContent = translate(key, values);
}

function fillPageTexts() {
  document.querySelectorAll("[data-i18n]").forEach((element) => {
    const values = element.dataset.i18nValues ? JSON.parse(element.dataset.i18nValues) : {};
    element.textContent = translate(element.dataset.i18n, values);
  });
  document.querySelectorAll("[data-i18n-placeholder]").forEach((element) => {
    element.placeholder = translate(element.dataset.i18nPlaceholder);
  });
  document.querySelectorAll("[data-i18n-label]").forEach((element) => {
    element.setAttribute("aria-label", translate(element.dataset.i18nLabel));
  });
}
