import type { BenchmarkRun, Health, Recommendations, ScanRecord } from "./types";

/** An error the UI can explain: an API error envelope, or a network failure (status 0). */
export class ApiError extends Error {
  constructor(
    public status: number,
    public code: string,
    message: string,
    public requestId: string | null = null,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let resp: Response;
  try {
    resp = await fetch(path, { ...init, headers: { Accept: "application/json", ...(init?.headers ?? {}) } });
  } catch {
    throw new ApiError(0, "NETWORK", "The FLARE server could not be reached. Check that it is running, then try again.");
  }
  let body: unknown = null;
  try {
    body = await resp.json();
  } catch {
    body = null;
  }
  if (!resp.ok) {
    const err = (body as { error?: { code?: string; message?: string; request_id?: string } } | null)?.error;
    throw new ApiError(
      resp.status,
      err?.code ?? "HTTP_" + resp.status,
      err?.message ?? `The server answered with status ${resp.status}.`,
      err?.request_id ?? resp.headers.get("X-Request-ID"),
    );
  }
  if (body === null) {
    throw new ApiError(resp.status, "BAD_RESPONSE", "The server sent a response FLARE could not read.");
  }
  return body as T;
}

export const api = {
  health: () => request<Health>("/health"),
  scan: (name: string, source: string) =>
    request<ScanRecord>("/scan", {
      method: "POST",
      headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ name, source }),
    }),
  result: (id: string) => request<ScanRecord>(`/results/${encodeURIComponent(id)}`),
  recommendations: () => request<Recommendations>("/recommendations"),
  benchmark: () => request<{ runs: BenchmarkRun[] }>("/benchmark"),
  reportUrl: (id: string, format: "md" | "json" | "pdf") => `/results/${encodeURIComponent(id)}/report?format=${format}`,
};
