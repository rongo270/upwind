// Choosing an email file: with the "Choose file" button or by dropping it on the box.
// Only .txt and .eml files are accepted.
import { setTranslatedText } from "../language/translate.js";

const ALLOWED_EXTENSIONS = [".txt", ".eml"];

let chosenFile = null;

export function setupFilePicker() {
  const dropZone = document.getElementById("drop-zone");
  const fileInput = document.getElementById("file-input");
  const chooseButton = document.getElementById("choose-file-button");

  // "Choose file" button → opens the Mac/Windows file window.
  chooseButton.addEventListener("click", () => fileInput.click());
  fileInput.addEventListener("change", () => {
    useFile(fileInput.files[0]);
    fileInput.value = ""; // lets you choose the same file again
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
    useFile(event.dataTransfer.files[0]);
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
  const status = document.getElementById("file-status");
  setTranslatedText(status, "noFileChosen");
  status.classList.remove("is-error");
}

function useFile(file) {
  if (!file) return;
  const status = document.getElementById("file-status");

  if (isAllowedFile(file)) {
    chosenFile = file;
    setTranslatedText(status, "chosenFile", { name: file.name });
    status.classList.remove("is-error");
  } else {
    chosenFile = null;
    setTranslatedText(status, "errorWrongType");
    status.classList.add("is-error");
  }
}

function isAllowedFile(file) {
  const name = file.name.toLowerCase();
  return ALLOWED_EXTENSIONS.some((extension) => name.endsWith(extension));
}
