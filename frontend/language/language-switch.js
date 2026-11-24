// The small EN | עב button: switches the language on click and remembers the choice.
import { getLanguage, setLanguage } from "./translate.js";

const STORAGE_KEY = "language";

export function setupLanguageSwitch() {
  const button = document.getElementById("language-switch");

  button.addEventListener("click", () => {
    const nextLanguage = getLanguage() === "he" ? "en" : "he";
    switchTo(nextLanguage, button);
  });

  switchTo(loadSavedLanguage(), button);
}

function switchTo(language, button) {
  setLanguage(language);
  button.dataset.current = language;
  saveLanguage(language);
}

// Saving can fail (e.g. private window) — then we just start in English.
function loadSavedLanguage() {
  try {
    return localStorage.getItem(STORAGE_KEY) === "he" ? "he" : "en";
  } catch {
    return "en";
  }
}

function saveLanguage(language) {
  try {
    localStorage.setItem(STORAGE_KEY, language);
  } catch {}
}
