// The "Upload file" / "Paste text" tabs: shows one panel at a time
// and remembers which one is open.

let activeTab = "upload";

export function setupTabs() {
  document.querySelectorAll('[role="tab"]').forEach((tab) => {
    tab.addEventListener("click", () => openTab(tab.dataset.tab));
  });
}

// Returns "upload" or "paste".
export function getActiveTab() {
  return activeTab;
}

function openTab(name) {
  activeTab = name;
  document.querySelectorAll('[role="tab"]').forEach((tab) => {
    const isOpen = tab.dataset.tab === name;
    tab.setAttribute("aria-selected", String(isOpen));
    document.getElementById(tab.getAttribute("aria-controls")).hidden = !isOpen;
  });
}
