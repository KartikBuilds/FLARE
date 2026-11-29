// Mirrors the server defaults (docs/api/CONTRACT.md). The server stays authoritative and may be
// configured lower; its answer is always shown.
export const MAX_BYTES = 500_000;
export const MAX_LINES = 3_000;
export const MAX_NAME = 255;

export function byteLength(text: string): number {
  return new TextEncoder().encode(text).length;
}

export function lineCount(text: string): number {
  if (text === "") return 0;
  const n = text.split("\n").length;
  return text.endsWith("\n") ? n - 1 : n;
}

/** A problem that stops the scan before anything is sent, or null. */
export function checkInput(name: string, source: string): string | null {
  if (!name.trim()) return "Enter a file name ending in .sol.";
  if (!name.endsWith(".sol")) return "The file name must end in .sol.";
  if (/[\\/]/.test(name)) return "The file name cannot contain folders.";
  if (name.length > MAX_NAME) return `The file name is longer than ${MAX_NAME} characters.`;
  if (!source.trim()) return "Paste Solidity source or upload a .sol file.";
  const bytes = byteLength(source);
  if (bytes > MAX_BYTES) return `The source is ${bytes.toLocaleString("en")} bytes. The limit is ${MAX_BYTES.toLocaleString("en")} bytes.`;
  const lines = lineCount(source);
  if (lines > MAX_LINES) return `The source has ${lines.toLocaleString("en")} lines. The limit is ${MAX_LINES.toLocaleString("en")} lines.`;
  return null;
}
