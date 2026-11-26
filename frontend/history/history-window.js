// The History window: the "History" button at the top of the page opens it, over the page.
// Two tabs: "My emails" (saved-emails-list.js) and "Activity" (activity/activity-list.js).
// Both lists come fresh from the server — when the window opens, and Activity again when its tab is clicked.
// X, Escape or a click outside the window closes it.
//
// Called by: main.js (setupHistoryWindow)
// Uses:      history/saved-emails-list.js, activity/activity-list.js, tabs/tabs.js
import { openTab, setupTabs } from "../tabs/tabs.js";
import { setupSavedEmailsList, showSavedEmails } from "./saved-emails-list.js";
import { showActivity } from "../activity/activity-list.js";

export function setupHistoryWindow() {
  setupTabs("history-tabs");
  setupSavedEmailsList({ onOpened: closeHistoryWindow });  // → saved-emails-list.js

  document.getElementById("history-button").addEventListener("click", openHistoryWindow);
  document.getElementById("history-close").addEventListener("click", closeHistoryWindow);
  document.getElementById("history-tab-activity").addEventListener("click", showActivity);
  document.getElementById("history-window").addEventListener("click", (event) => {
    if (event.target.id === "history-window") closeHistoryWindow();  // a click on the dark area outside
  });
  document.addEventListener("keydown", (event) => {
    if (event.key === "Escape" && !document.getElementById("history-window").hidden) closeHistoryWindow();
  });
}

function openHistoryWindow() {
  openTab("history-tabs", "emails");
  showSavedEmails();  // → saved-emails-list.js
  showActivity();     // → activity/activity-list.js

  document.getElementById("history-window").hidden = false;
  document.body.classList.add("has-open-window");  // the page behind doesn't scroll
  document.getElementById("history-close").focus();
}

function closeHistoryWindow() {
  document.getElementById("history-window").hidden = true;
  document.body.classList.remove("has-open-window");
  document.getElementById("history-button").focus();
}
