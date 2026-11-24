// Reusable tabs: a row of buttons (role="tab") that shows one panel at a time.
// Used twice: the email input (Upload / Paste) and the result (Headers / Content / Files / Raw).
// Each tab button says which panel it opens with aria-controls="panel-id".

export function setupTabs(tabListId) {
  tabsOf(tabListId).forEach((tab) => {
    tab.addEventListener("click", () => openTab(tabListId, tab.dataset.tab));
  });
}

// Returns the data-tab name of the open tab, e.g. "upload" or "headers".
export function getActiveTab(tabListId) {
  return tabsOf(tabListId).find((tab) => tab.getAttribute("aria-selected") === "true").dataset.tab;
}

export function openTab(tabListId, name) {
  tabsOf(tabListId).forEach((tab) => {
    const isOpen = tab.dataset.tab === name;
    tab.setAttribute("aria-selected", String(isOpen));
    document.getElementById(tab.getAttribute("aria-controls")).hidden = !isOpen;
  });
}

function tabsOf(tabListId) {
  return [...document.getElementById(tabListId).querySelectorAll('[role="tab"]')];
}
