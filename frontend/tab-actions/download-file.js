// Saves something as a file in the user's Downloads folder (nothing is sent anywhere).
//
// Called by: tab-actions/tab-actions.js

export function downloadText(text, fileName) {
  downloadBlob(new Blob([text], { type: "text/plain;charset=utf-8" }), fileName);
}

// blob can also be the original File the user chose (the Raw tab saves it unchanged).
export function downloadBlob(blob, fileName) {
  const address = URL.createObjectURL(blob);
  const link = document.createElement("a");
  link.href = address;
  link.download = fileName;
  document.body.append(link);
  link.click();
  link.remove();
  setTimeout(() => URL.revokeObjectURL(address), 1000);
}
