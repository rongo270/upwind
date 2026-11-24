// Every piece of text on the page, in English and Hebrew.
// To add text: add the same key to BOTH "en" and "he", then use it in index.html
// with data-i18n="key" (or from code with setTranslatedText in translate.js).
// {name}, {count}, {size} … are blanks that the code fills in.
// ‎ is an invisible mark that keeps ".txt" / ".eml" the right way round inside Hebrew.

export const TEXTS = {
  en: {
    appName: "Mail Detector", // the heading and the browser tab name
    switchLabel: "Switch to Hebrew",

    // Email input (email-input/)
    tabUpload: "Upload file",
    tabPaste: "Paste text",
    dropHint: "Drop a .txt or .eml file here",
    or: "or",
    chooseFile: "Choose file",
    noFileChosen: "No file chosen",
    chosenFile: "Chosen: {name}",
    pastePlaceholder: "Paste the full email here, including sender, recipient and subject…",
    errorWrongType: "Only .txt and .eml files can be used.",

    // Scan (scan/)
    scan: "Scan",

    // Result (result/)
    resultFile: "File: {name} · {size}",
    resultPasted: "Pasted email ({count} characters)",
    contentCut: "Big email — showing the first {shown} of {total}.",
    errorNoFile: "Choose a .txt or .eml file first.",
    errorEmptyPaste: "Paste an email first.",
    errorReadFile: "Couldn't read this file. Try choosing it again.",
  },

  he: {
    appName: "גלאי מיילים",
    switchLabel: "החלפה לאנגלית",

    // Email input (email-input/)
    tabUpload: "העלאת קובץ",
    tabPaste: "הדבקת טקסט",
    dropHint: "גררו לכאן קובץ ‎.txt או ‎.eml",
    or: "או",
    chooseFile: "בחירת קובץ",
    noFileChosen: "לא נבחר קובץ",
    chosenFile: "נבחר: {name}",
    pastePlaceholder: "הדביקו כאן את המייל המלא, כולל השולח, הנמען והנושא…",
    errorWrongType: "אפשר להשתמש רק בקבצי ‎.txt או ‎.eml.",

    // Scan (scan/)
    scan: "סריקה",

    // Result (result/)
    resultFile: "קובץ: {name} · {size}",
    resultPasted: "מייל מודבק ({count} תווים)",
    contentCut: "מייל גדול — מוצגים {shown} הראשונים מתוך {total}.",
    errorNoFile: "קודם בחרו קובץ ‎.txt או ‎.eml.",
    errorEmptyPaste: "קודם הדביקו מייל.",
    errorReadFile: "לא הצלחנו לקרוא את הקובץ. נסו לבחור אותו שוב.",
  },
};
