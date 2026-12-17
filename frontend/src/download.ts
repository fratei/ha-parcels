/**
 * Saving a file the page made: downloaded as Home Assistant's own frontend
 * does (file_download.ts), or shared where the browser can share files, as
 * the iPhone app (research-070-ai-stats-export.md, E).
 */

/** A file to save: its name, type and text. */
export interface SavedFile {
  filename: string;
  mime: string;
  content: string;
}

/** How long a download's address lives: revoking it at once can break the download. */
export const REVOKE_AFTER = 10_000;

/** Downloads text as a file, as Home Assistant's own frontend does (file_download.ts). */
export function downloadFile(file: SavedFile): void {
  const blob = new Blob([file.content], { type: `${file.mime};charset=utf-8` });
  const url = URL.createObjectURL(blob);
  const anchor = document.createElement("a");
  anchor.href = url;
  anchor.download = file.filename;
  anchor.style.display = "none";
  document.body.append(anchor);
  anchor.click();
  anchor.remove();
  setTimeout(() => URL.revokeObjectURL(url), REVOKE_AFTER);
}

/**
 * Whether the browser lets the page copy text: only in a secure context, as
 * https is, in a browser or the companion apps; not on plain http, such as
 * homeassistant.local:8123, the companion apps' web views included.
 */
export function canCopy(): boolean {
  return (
    globalThis.isSecureContext !== false &&
    typeof navigator !== "undefined" &&
    typeof navigator.clipboard?.writeText === "function"
  );
}

/** The file to share, when the browser can share files; null when it can't. */
export function shareableFile(file: SavedFile): File | null {
  if (typeof navigator === "undefined" || typeof navigator.canShare !== "function") {
    return null;
  }
  const shared = new File([file.content], file.filename, { type: file.mime });
  try {
    return navigator.canShare({ files: [shared] }) ? shared : null;
  } catch {
    return null;
  }
}
