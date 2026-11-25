// A check's box: "Sender  [High risk]" or "Wording  [Medium risk]", then the reasons, strongest first.
// Used for two checks that the server sends in the same shape:
//   email.sender  (backend/sender_risk/)  — the box at the top of the Headers tab
//   email.wording (backend/content_risk/) — the box at the top of the Content tab
//   = { level: "low" | "medium" | "high", reasons: [{ code, strength, values }] }  — or null (box hidden)
// The page has, for a box with id="X":  #X-level, #X-reasons, #X-no-warnings.
//
// Called by: result/show-result.js
// Uses:      result/risk-display.js (makeLevelBadge, makeReasonItems — the same look as the links)
import { makeLevelBadge, makeReasonItems } from "./risk-display.js";

export function showCheckBox(id, check) {
  const box = document.getElementById(id);
  box.hidden = !check;
  if (!check) return;

  document.getElementById(`${id}-level`).replaceChildren(makeLevelBadge(check.level));
  const reasons = makeReasonItems(check.reasons);
  reasons.id = `${id}-reasons`;
  document.getElementById(`${id}-reasons`).replaceWith(reasons);

  // Only notes (weak), or nothing at all → also say that no warning signs were found.
  const hasWarnings = check.reasons.some((reason) => reason.strength !== "weak");
  document.getElementById(`${id}-no-warnings`).hidden = hasWarnings;
}
