// Starts the page. Each line turns on one part of the page -
// the folder in the import path tells you where that part's code lives.
//
// Called by: index.html (<script type="module" src="main.js">)
import { setupLanguageSwitch } from "./language/language-switch.js";
import { setupTabs } from "./tabs/tabs.js";
import { setupFilePicker } from "./email-input/file-picker.js";
import { setupScanButton } from "./scan/scan-button.js";
import { setupScanMode } from "./scan/scan-mode.js";
import { setupHeadersTab } from "./result/headers-tab.js";
import { setupTabActions } from "./tab-actions/tab-actions.js";
import { setupReaderView } from "./reader-view/reader-view.js";
import { setupHistoryWindow } from "./history/history-window.js";
import { setupExamplesWindow } from "./examples/examples-window.js";

setupLanguageSwitch();
setupTabs("input-tabs");   // Upload file / Paste text
setupFilePicker();
setupScanButton();
setupScanMode();           // "Scan another email"
setupTabs("result-tabs");  // Headers / Content / Links / Files / Raw
setupHeadersTab();
setupTabActions();         // Copy / Download on every result tab
setupReaderView();         // "Show as the reader sees it" window
setupHistoryWindow();      // the History button + window: saved emails and the activity log
setupExamplesWindow();     // "Try an example" under the upload box: example emails to load
