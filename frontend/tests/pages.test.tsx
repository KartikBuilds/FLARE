import { render, screen, waitFor, within } from "@testing-library/react";
import userEvent from "@testing-library/user-event";
import { App } from "../src/App";
import { ResultPage } from "../src/pages/ResultPage";
import { ScanPage } from "../src/pages/ScanPage";
import { BenchmarkPage } from "../src/pages/BenchmarkPage";
import { RecommendationsPage } from "../src/pages/RecommendationsPage";
import { envelope, record, sandbox, serve } from "./fixtures";

const ID = "7a902dfa-380e-4e64-8e0a-75e27e6ae672";
const OTHER = "11111111-2222-4333-8444-555555555555";

afterEach(() => {
  vi.unstubAllGlobals();
  window.location.hash = "";
});

async function submit(source = "pragma solidity ^0.8.0;\ncontract A {}\n") {
  const user = userEvent.setup();
  await user.type(screen.getByLabelText("Solidity source"), source.replace(/[{[]/g, (c) => c + c));
  await user.click(screen.getByRole("button", { name: "Run scan" }));
  return user;
}

describe("scan page", () => {
  it("blocks invalid input before sending anything", async () => {
    const calls = serve({});
    render(<ScanPage />);
    await userEvent.setup().click(screen.getByRole("button", { name: "Run scan" }));
    expect(screen.getByRole("alert")).toHaveTextContent("Paste Solidity source");
    expect(calls).toHaveLength(0);
  });

  it("shows progress while the scan runs, then opens the result", async () => {
    let release: () => void = () => {};
    const gate = new Promise<void>((r) => (release = r));
    const fetchMock = vi.fn(async () => {
      await gate;
      return new Response(JSON.stringify(record({ scan_id: OTHER })), { status: 200 });
    });
    vi.stubGlobal("fetch", fetchMock);
    render(<ScanPage />);
    await submit();
    expect(screen.getByRole("button", { name: "Scanning…" })).toBeDisabled();
    expect(screen.getByRole("status")).toHaveTextContent("Compiling and analysing");
    release();
    await waitFor(() => expect(window.location.hash).toBe(`#/results/${OTHER}`));
  });

  it.each([
    [429, "BUSY", "The server is busy"],
    [503, "SANDBOX_UNAVAILABLE", "Scan refused: sandbox incomplete"],
    [413, "FILE_TOO_LARGE", "The source is too large"],
    [422, "NO_PRAGMA", "The input was not accepted"],
    [500, "INTERNAL_ERROR", "The request failed"],
  ])("explains HTTP %i %s", async (status, code, title) => {
    serve({ "POST /scan": { status, body: envelope(code, "server says why") } });
    render(<ScanPage />);
    await submit();
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent(title);
    expect(alert).toHaveTextContent("server says why");
    expect(alert).toHaveTextContent(code);
    expect(alert).toHaveTextContent("req-123");
    expect(screen.getByRole("button", { name: "Run scan" })).toBeEnabled();
  });

  it("explains that the server cannot be reached", async () => {
    serve({ "POST /scan": { reject: true } });
    render(<ScanPage />);
    await submit();
    const alert = await screen.findByRole("alert");
    expect(alert).toHaveTextContent("could not be reached");
    expect(alert).toHaveTextContent("Start the server with the command in docs/RUNNING.md");
  });

  it("rejects an uploaded file over the size limit without reading it", async () => {
    const calls = serve({});
    render(<ScanPage />);
    const big = new File(["x".repeat(500_001)], "Big.sol");
    await userEvent.setup().upload(screen.getByLabelText("Upload a .sol file"), big);
    expect(await screen.findByRole("alert")).toHaveTextContent("500,001 bytes");
    expect(calls).toHaveLength(0);
  });

  it("loads an uploaded .sol file into the editor", async () => {
    serve({});
    render(<ScanPage />);
    await userEvent.setup().upload(screen.getByLabelText("Upload a .sol file"), new File(["pragma solidity 0.8.24;"], "V.sol"));
    await waitFor(() => expect(screen.getByLabelText("Solidity source")).toHaveValue("pragma solidity 0.8.24;"));
    expect(screen.getByLabelText("File name")).toHaveValue("V.sol");
  });
});

describe("result page", () => {
  // Each test uses a fresh ID: the in-memory cache keeps results the scan page just received.
  const show = (over: Parameters<typeof record>[0]) => {
    const r = record({ ...over, scan_id: crypto.randomUUID() });
    serve({ [`GET /results/${r.scan_id}`]: { body: r } });
    render(<ResultPage id={r.scan_id} />);
  };

  it("shows level, category breakdown, finding, recommendation and exports", async () => {
    const r = record({ scan_id: crypto.randomUUID() });
    serve({ [`GET /results/${r.scan_id}`]: { body: r } });
    render(<ResultPage id={r.scan_id} />);
    expect(await screen.findByTestId("verdict")).toHaveTextContent("High");
    expect(screen.getByTestId("compartment-Missing Recovery")).toHaveTextContent("1");
    expect(screen.getByTestId("compartment-Transfer Logic")).toHaveTextContent("nothing found");
    expect(screen.getByText(/has no function that sends it out/)).toBeInTheDocument();
    expect(screen.getByText(/Add a withdrawal or rescue function/)).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "Download PDF" })).toHaveAttribute("href", `/results/${r.scan_id}/report?format=pdf`);
    expect(screen.getByText(record().disclaimer)).toBeInTheDocument();
  });

  it("says none found without calling the contract safe", async () => {
    show({ findings: [], overall_level: "None found" });
    expect(await screen.findByText("No fund-lock pattern found")).toBeInTheDocument();
    expect(screen.getByText(/not a guarantee it is safe/)).toBeInTheDocument();
    expect(screen.getByTestId("verdict")).toHaveTextContent("None found");
  });

  it("a complete scan without a level never shows 'None found'", async () => {
    // Phase 5 gate M-4: only an explicit level from the server is shown.
    show({ overall_level: null });
    expect(await screen.findByTestId("verdict")).toHaveTextContent("Level not reported");
    expect(screen.getByTestId("verdict")).not.toHaveTextContent("None found");
  });

  it.each([
    ["failed", "COMPILE_FAILED", "did not compile"],
    ["failed", "ANALYZER_FAILED", "could not run"],
    ["failed", "UNSUPPORTED_COMPILER", "No installed compiler"],
    ["incomplete", "TIMEOUT", "time limit"],
  ] as const)("a %s scan (%s) shows no level and no findings", async (status, code, copy) => {
    show({ status, findings: [], overall_level: null, error: { code, message: "m" } });
    const verdict = await screen.findByTestId("verdict");
    expect(verdict).not.toHaveTextContent(/High|Medium|None found/);
    expect(screen.getByRole("alert")).toHaveTextContent(copy);
    expect(screen.queryByText("No fund-lock pattern found")).not.toBeInTheDocument();
    expect(screen.queryByLabelText("Findings by category")).not.toBeInTheDocument();
  });

  it("renders HTML in analyser text as literal text", async () => {
    const evil = '<img src=x onerror="window.pwned=1">';
    const XSS = crypto.randomUUID();
    const r = record({ scan_id: XSS, source_name: `${evil}.sol` });
    r.findings[0] = { ...r.findings[0], description: evil, where: [evil] };
    r.unclassified = [{ detector: evil, tool_impact: "Low", title: evil, line_start: 1, line_end: 1 }];
    const { container } = (() => {
      serve({ [`GET /results/${XSS}`]: { body: r } });
      return render(<ResultPage id={XSS} />);
    })();
    await screen.findByTestId("verdict");
    expect(container.querySelector("img")).toBeNull();
    expect(screen.getAllByText(evil, { exact: false }).length).toBeGreaterThan(0);
    expect((window as unknown as { pwned?: number }).pwned).toBeUndefined();
  });

  it("rejects a malformed result link without calling the server", async () => {
    const calls = serve({});
    render(<ResultPage id="not-a-uuid" />);
    expect(await screen.findByRole("alert")).toHaveTextContent("not valid");
    expect(calls).toHaveLength(0);
  });

  it("explains an unknown scan ID", async () => {
    serve({ [`GET /results/${ID}`]: { status: 404, body: envelope("SCAN_NOT_FOUND", "No stored result exists") } });
    render(<ResultPage id={ID} />);
    expect(await screen.findByRole("alert")).toHaveTextContent("No stored result exists");
  });
});

describe("benchmark page", () => {
  it("shows the generated metrics, interval and caveats", async () => {
    serve({
      "GET /benchmark": {
        body: {
          runs: [{ label: "blind-1", blind: true, metrics: {
            caveats: ["Synthetic contracts; n=3."], contracts: 33, git_commit: "1f636a6d9cd9", corpus_sha256: "c".repeat(64),
            flare_version: "0.1.0",
            safe_or_clean_flagged_in_any_category: [{ id: "wf_s3_bounded_array", label: "safe", flagged_categories: ["Transfer Logic"] }],
            metrics: { "Missing Recovery": {
              controls: 6, false_alarm_rate_on_controls: 0, false_negative: [], false_positive_on_controls: [],
              "flagged_on_other_categories_vulnerable (not counted as TP or FP)": ["wf_v1_lottery"],
              precision: 1, recall: 1, recall_95ci_wilson: [0.438, 1], true_positive: ["a", "b", "c"], vulnerable_contracts: 3 } } } }],
        },
      },
    });
    render(<BenchmarkPage />);
    const row = (await screen.findByRole("rowheader", { name: "Missing Recovery" })).closest("tr")!;
    expect(within(row).getByText("100% (3/3)")).toBeInTheDocument();
    expect(within(row).getByText("44% to 100%")).toBeInTheDocument();
    expect(screen.getByText("Synthetic contracts; n=3.")).toBeInTheDocument();
    expect(screen.getByText(/blind, first run/)).toBeInTheDocument();
    // Phase 6 research review I-1: the page must not read as a clean sheet.
    expect(within(row).getByText("100% (3 of 3 flagged)")).toBeInTheDocument();
    expect(within(row).getByText("wf_v1_lottery")).toBeInTheDocument();
    expect(screen.getByText("wf_s3_bounded_array").closest("li")).toHaveTextContent("flagged for Transfer Logic");
    expect(screen.getByText(/same person wrote the corpus and the FLARE detectors/)).toBeInTheDocument();
    expect(screen.getByText(/same three clean contracts/)).toBeInTheDocument();
  });

  it("says when there are no results instead of showing zeros", async () => {
    serve({ "GET /benchmark": { status: 404, body: envelope("BENCHMARK_UNAVAILABLE", "No generated benchmark results") } });
    render(<BenchmarkPage />);
    expect(await screen.findByRole("alert")).toHaveTextContent("No benchmark results on this installation");
    expect(screen.queryByRole("table")).not.toBeInTheDocument();
  });
});

describe("recommendations page", () => {
  it("groups the rule catalogue by category and says when a category has none", async () => {
    serve({
      "GET /recommendations": {
        body: {
          categories: ["Missing Recovery", "Transfer Logic"],
          rules: [{ rule_id: "FL-MR-001", version: "1", category: "Missing Recovery", secondary_category: null, severity: "High",
            title: "Receives ETH, never sends it.", recommendation: "Add a rescue function.", pattern: "P6",
            evidence: ["research/patterns.md#P6"], detector: "locked-ether", origin: "slither" }],
        },
      },
    });
    render(<RecommendationsPage />);
    expect(await screen.findByText("FL-MR-001")).toBeInTheDocument();
    expect(screen.getByText("Add a rescue function.")).toBeInTheDocument();
    expect(screen.getByText("No rule in this release.")).toBeInTheDocument();
  });
});

describe("app shell", () => {
  it("shows that scans are refused when the sandbox is incomplete", async () => {
    serve({ "GET /health": { body: { status: "ok", version: "1.0.0", sandbox: sandbox({ scan_permitted: false,
      controls: { network_isolation: { enforced: false, required: true, reason: "r" } } }) } } });
    render(<App />);
    expect(await screen.findByText(/Scans refused: sandbox incomplete \(Network isolation\)/)).toBeInTheDocument();
  });

  it("shows when the server is down", async () => {
    serve({ "GET /health": { reject: true } });
    render(<App />);
    expect(await screen.findByText("Server not reachable")).toBeInTheDocument();
  });

  it("navigates between pages and marks the current one", async () => {
    serve({ "GET /health": { body: { status: "ok", version: "1.0.0", sandbox: sandbox() } } });
    render(<App />);
    expect(await screen.findByText(/all required controls on/)).toBeInTheDocument();
    window.location.hash = "#/about";
    window.dispatchEvent(new HashChangeEvent("hashchange"));
    expect(await screen.findByRole("heading", { name: "About FLARE" })).toBeInTheDocument();
    expect(screen.getByRole("link", { name: "About and privacy" })).toHaveAttribute("aria-current", "page");
    window.location.hash = "#/missing";
    window.dispatchEvent(new HashChangeEvent("hashchange"));
    expect(await screen.findByRole("heading", { name: "Page not found" })).toBeInTheDocument();
  });
});
