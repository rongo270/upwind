// The "Try an example" button (under the upload box) and its window: a list of example emails
// (example-emails.js). A click on one loads it like a chosen file - the visitor then presses Scan.
// X, Escape or a click outside the window closes it.
//
// Called by: main.js (setupExamplesWindow)
// Uses:      examples/example-emails.js (the list), email-input/file-picker.js (chooseFile), tabs/tabs.js (openTab),
//            language/translate.js (setTranslatedText)
import { EXAMPLE_EMAILS } from "./example-emails.js";
import { chooseFile } from "../email-input/file-picker.js";
import { openTab } from "../tabs/tabs.js";
import { setTranslatedText } from "../language/translate.js";

const EMAILS_FOLDER = "examples/emails/";

export function setupExamplesWindow() {
  fillExamplesList();

  document.getElementById("examples-button").addEventListener("click", openExamplesWindow);
  document.getElementById("examples-close").addEventListener("click", closeExamplesWindow);
  document.getElementById("examples-window").addEventListener("click", (event) => {
    if (event.target.id === "examples-window") closeExamplesWindow();  // a click on the dark area outside
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !document.getElementById("examples-window").hidden) closeExamplesWindow();
  });
}

// One button per example: its title + small tags (language, "with a file").
function fillExamplesList() {
  const list = document.getElementById("examples-list");
  for (const example of EXAMPLE_EMAILS) {
    const button = document.createElement("button");
    button.type = "button";
    button.className = "example-item";
    button.addEventListener("click", () => loadExample(example));

    const title = document.createElement("span");
    title.className = "example-title";
    setTranslatedText(title, example.titleKey);
    button.append(title, makeTag(example.language === "he" ? "exampleHebrew" : "exampleEnglish"));
    if (example.hasFile) button.append(makeTag("exampleWithFile"));

    const item = document.createElement("li");
    item.append(button);
    list.append(item);
  }
}

function makeTag(key) {
  const tag = document.createElement("span");
  tag.className = "example-tag";
  setTranslatedText(tag, key);
  return tag;
}

// Fetches the example's file from the server and hands it to the file picker, as if it was chosen.
async function loadExample(example) {
  const error = document.getElementById("examples-error");
  error.hidden = true;
  try {
    const response = await fetch(EMAILS_FOLDER + example.file);
    if (!response.ok) throw new Error(`status ${response.status}`);
    const file = new File([await response.blob()], example.file, { type: "message/rfc822" });
    openTab("input-tabs", "upload");
    chooseFile(file);  // → email-input/file-picker.js (shows the chosen-file card)
    closeExamplesWindow();
    document.getElementById("scan-button").focus();
  } catch {
    setTranslatedText(error, "exampleLoadFailed");
    error.hidden = false;
  }
}

function openExamplesWindow() {
  document.getElementById("examples-error").hidden = true;
  document.getElementById("examples-window").hidden = false;
  document.body.classList.add("has-open-window");  // the page behind doesn't scroll
  document.getElementById("examples-close").focus();
}

function closeExamplesWindow() {
  document.getElementById("examples-window").hidden = true;
  document.body.classList.remove("has-open-window");
}
