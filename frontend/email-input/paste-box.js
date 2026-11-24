// The text box where the user pastes a whole email.

export function getPastedText() {
  return document.getElementById("paste-box").value;
}

export function clearPastedText() {
  document.getElementById("paste-box").value = "";
}
