// Choosing an email file: with the "Choose file" button, by dropping it on the box, or from the
// "Try an example" window. Only .txt and .eml files are accepted. A chosen file shows as a clear card
// (chosen-file-card.js) with a ✕ to remove it.
//
// Called by: main.js (setupFilePicker), email-input/get-email-input.js (getChosenFile),
//            scan/scan-mode.js (clearChosenFile), examples/examples-window.js (chooseFile)
// Uses:      email-input/chosen-file-card.js, language/translate.js (setTranslatedText)
import { setTranslatedText } from "../language/translate.js";
import { showChosenFileCard, hideChosenFileCard } from "./chosen-file-card.js";

const ALLOWED_EXTENSIONS = [".txt", ".eml"];

let chosenFile = null;

export function setupFilePicker() {
  const dropZone = document.getElementById("drop-zone");
  const fileInput = document.getElementById("file-input");
  const chooseButton = document.getElementById("choose-file-button");

  // "Choose file" button → opens the Mac/Windows file window.
  chooseButton.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", () => {
    chooseFile(fileInput.files[0]);
    fileInput.value = ""; // lets you choose the same file again
  });

  // ✕ on the chosen-file card → back to "No file chosen".
  document.getElementById("remove-file-button").addEventListener("click", () => {
    clearChosenFile();
    chooseButton.focus();
  });

  // Drag a file over the box → highlight it; drop → use the file.
  dropZone.addEventListener("dragover", (event) => {
    event.preventDefault();
    dropZone.classList.add("is-dragging");
  });
  dropZone.addEventListener("dragleave", (event) => {
    if (!dropZone.contains(event.relatedTarget)) dropZone.classList.remove("is-dragging");
  });
  dropZone.addEventListener("drop", (event) => {
    event.preventDefault();
    dropZone.classList.remove("is-dragging");
    chooseFile(event.dataTransfer.files[0]);
  });

  // A file dropped outside the box would make the browser open it and leave our page - stop that.
  window.addEventListener("dragover", (event) => event.preventDefault());
  window.addEventListener("drop", (event) => event.preventDefault());
}

// Returns the chosen file, or null if there is none.
export function getChosenFile() {
  return chosenFile;
}

// Forgets the chosen file - back to "No file chosen".
export function clearChosenFile() {
  chosenFile = null;
  hideChosenFileCard();  // → chosen-file-card.js
  const status = document.getElementById("file-status");
  setTranslatedText(status, "noFileChosen");
  status.classList.remove("is-error");
}

// Uses a file as the chosen one (from the button, a drop, or an example) - or says it's the wrong kind.
export function chooseFile(file) {
  if (!file) return;
  const status = document.getElementById("file-status");

  if (isAllowedFile(file)) {
    chosenFile = file;
    showChosenFileCard(file);  // → chosen-file-card.js
    setTranslatedText(status, "noFileChosen");
    status.classList.remove("is-error");
  } else {
    chosenFile = null;
    hideChosenFileCard();
    setTranslatedText(status, "errorWrongType");
    status.classList.add("is-error");
  }
}

function isAllowedFile(file) {
  const name = file.name.toLowerCase();
  return ALLOWED_EXTENSIONS.some((extension) => name.endsWith(extension));
}
