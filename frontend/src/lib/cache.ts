import type { ScanRecord } from "./types";

// In-memory only: the scan just returned, so the result page needs no second request.
// Holds results (never source) and is gone when the tab closes.
const results = new Map<string, ScanRecord>();
export const remember = (r: ScanRecord) => results.set(r.scan_id, r);
export const recall = (id: string) => results.get(id);
