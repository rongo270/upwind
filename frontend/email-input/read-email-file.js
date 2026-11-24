// Reads the text inside a chosen email file (.txt or .eml), exactly as it is.
// The browser does this by itself — the file is not sent anywhere.

export async function readEmailFile(file) {
  return file.text();
}
