// Shows a short message on a button for a moment ("Copied ✓"), then puts its own label back.
// The button's label is its element with data-i18n (the text from language/texts.js).
//
// Called by: tab-actions/tab-actions.js, result/link-copy-buttons.js
import { setTranslatedText } from "../language/translate.js";

export function showButtonDone(button, key) {
  const label = button.querySelector("[data-i18n]");
  button.dataset.labelKey ??= label.dataset.i18n;
  setTranslatedText(label, key);
  button.classList.add("is-done");
  clearTimeout(button.doneTimer);
  button.doneTimer = setTimeout(() => {
    setTranslatedText(label, button.dataset.labelKey);
    button.classList.remove("is-done");
  }, 1500);
}
