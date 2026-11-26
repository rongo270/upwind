// The Headers tab: the sender checks (SPF / DKIM / DMARC), the main headers,
// and a button that opens the list of all headers.
// Values from the email are put in as plain text (textContent) - never as HTML.
import { setTranslatedText } from "../language/translate.js";

// Header name (from the server) → its label in language/texts.js
const MAIN_HEADER_LABELS = {
  "From": "hFrom",
  "Reply-To": "hReplyTo",
  "Return-Path": "hReturnPath",
  "Sender": "hSender",
  "To": "hTo",
  "Cc": "hCc",
  "Subject": "hSubject",
  "Date": "hDate",
};

const AUTH_METHODS = [["spf", "SPF"], ["dkim", "DKIM"], ["dmarc", "DMARC"]];
const FAIL_RESULTS = ["fail", "softfail", "permerror"];

let allHeadersCount = 0;

export function setupHeadersTab() {
  document.getElementById("toggle-all-headers").addEventListener("click", () => {
    const list = document.getElementById("all-headers");
    setAllHeadersOpen(list.hidden);
  });
}

export function showHeadersTab(headers) {
  showAuthResults(headers.auth);

  fillHeaderList("main-headers", headers.main.map((header) => ({
    labelKey: MAIN_HEADER_LABELS[header.name],
    value: header.value,
  })));
  document.getElementById("no-main-headers").hidden = headers.main.length > 0;

  fillHeaderList("all-headers", headers.all.map((header) => ({ name: header.name, value: header.value })));
  allHeadersCount = headers.all.length;
  document.getElementById("toggle-all-headers").hidden = allHeadersCount === 0;
  setAllHeadersOpen(false);
}

function showAuthResults(auth) {
  const row = document.getElementById("auth-results");
  row.querySelectorAll(".auth-badge").forEach((badge) => badge.remove());

  for (const [key, label] of AUTH_METHODS) {
    const result = auth[key];
    const badge = document.createElement("span");
    badge.className = "auth-badge " + (result === "pass" ? "is-pass" : FAIL_RESULTS.includes(result) ? "is-fail" : "is-unknown");

    const name = document.createElement("b");
    name.textContent = label;
    const value = document.createElement("span");
    if (result) value.textContent = result;
    else setTranslatedText(value, "authNotFound");

    badge.append(name, " ", value);
    row.append(badge);
  }
}

// rows: [{ labelKey, value }] (translated label) or [{ name, value }] (name shown as it is)
function fillHeaderList(listId, rows) {
  const list = document.getElementById(listId);
  list.replaceChildren();
  for (const row of rows) {
    const term = document.createElement("dt");
    if (row.labelKey) setTranslatedText(term, row.labelKey);
    else term.textContent = row.name;

    // <bdi> keeps a Hebrew value readable on the English page (and the other way round)
    const value = document.createElement("dd");
    const isolated = document.createElement("bdi");
    isolated.textContent = row.value;
    value.append(isolated);
    list.append(term, value);
  }
}

function setAllHeadersOpen(isOpen) {
  document.getElementById("all-headers").hidden = !isOpen;
  const button = document.getElementById("toggle-all-headers");
  if (isOpen) setTranslatedText(button, "hideAllHeaders");
  else setTranslatedText(button, "showAllHeaders", { count: allHeadersCount });
}
