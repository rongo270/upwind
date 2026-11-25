// Puts a text into an element with some of its words MARKED (yellow / orange) — the wording check's finds.
// marks = [{ start, end, strength, code }] from the server (backend/content_risk/), in text order,
// never overlapping, counted the way JavaScript counts (so emoji don't shift them).
// Safe: the email's text only ever goes in as plain text nodes — never as HTML.
//
// Called by: result/content-tab.js
// Uses:      nothing of ours
export function fillWithMarks(element, text, marks = []) {
  const pieces = [];
  let at = 0;
  for (const mark of marks) {
    if (mark.start < at || mark.end > text.length || mark.end <= mark.start) continue;   // never trust blindly
    pieces.push(document.createTextNode(text.slice(at, mark.start)));
    const marked = document.createElement("mark");
    marked.className = `text-mark strength-${mark.strength}`;
    marked.dataset.code = mark.code;
    marked.textContent = text.slice(mark.start, mark.end);
    pieces.push(marked);
    at = mark.end;
  }
  pieces.push(document.createTextNode(text.slice(at)));
  element.replaceChildren(...pieces);
}
