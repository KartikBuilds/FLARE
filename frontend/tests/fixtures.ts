import type { ScanRecord, SandboxStatus } from "../src/lib/types";

// Shapes copied from docs/api/CONTRACT.md. These are test inputs for rendering, never shown to users.
export const sandbox = (over: Partial<SandboxStatus> = {}): SandboxStatus => ({
  platform: "linux",
  mode: "strict",
  scan_permitted: true,
  controls: {
    network_isolation: { enforced: true, required: true, reason: "r" },
    memory_limit: { enforced: true, required: true, reason: "r" },
    write_restriction: { enforced: false, required: false, reason: "r" },
  },
  unavailable: ["write_restriction"],
  warnings: [],
  ...over,
});

export const record = (over: Partial<ScanRecord> = {}): ScanRecord => ({
  scan_id: "7a902dfa-380e-4e64-8e0a-75e27e6ae672",
  created_at: "2026-11-29T17:44:00+00:00",
  status: "complete",
  source_name: "Vault.sol",
  source_sha256: "a".repeat(64),
  size_bytes: 292,
  line_count: 11,
  compiler: "0.8.24",
  analyzers: [{ name: "slither", version: "0.11.6", status: "completed", exit_code: 0, duration_ms: 374 }],
  findings: [
    {
      rule_id: "FL-MR-001",
      rule_version: "1",
      category: "Missing Recovery",
      secondary_category: null,
      severity: "High",
      confidence: "High",
      detector: "locked-ether",
      analyzer: "slither",
      line_start: 5,
      line_end: 11,
      where: ["DonationBox"],
      description: "The contract can receive ETH but has no function that sends it out.",
      recommendation: "Add a withdrawal or rescue function.",
      evidence: ["research/patterns.md#P6"],
    },
  ],
  unclassified: [],
  not_checked: ["Runtime behavior (FLARE does not execute code)"],
  error: null,
  overall_level: "High",
  flare_version: "1.0.0",
  disclaimer: "FLARE is a triage aid, not an audit. An empty report does not mean the contract is safe.",
  sandbox: sandbox(),
  ...over,
});

type Reply = { status?: number; body?: unknown; reject?: boolean };

/** Replace fetch with a router of canned HTTP replies keyed by "METHOD path". */
export function serve(routes: Record<string, Reply | ((init?: RequestInit) => Reply)>) {
  const calls: { key: string; init?: RequestInit }[] = [];
  const fetchMock = vi.fn(async (url: string, init?: RequestInit) => {
    const key = `${init?.method ?? "GET"} ${url}`;
    calls.push({ key, init });
    const entry = routes[key];
    const reply = typeof entry === "function" ? entry(init) : entry;
    if (!reply) return new Response(JSON.stringify({ error: { code: "NOT_FOUND", message: "nf", request_id: "r" } }), { status: 404 });
    if (reply.reject) throw new TypeError("Failed to fetch");
    return new Response(JSON.stringify(reply.body), {
      status: reply.status ?? 200,
      headers: { "Content-Type": "application/json", "X-Request-ID": "hdr-id" },
    });
  });
  vi.stubGlobal("fetch", fetchMock);
  return calls;
}

export const envelope = (code: string, message = "msg", request_id = "req-123") => ({ error: { code, message, request_id } });
