import { api, ApiError } from "../lib/api";
import { recall } from "../lib/cache";
import type { Finding, ScanRecord } from "../lib/types";
import { useLoad } from "../components/useLoad";
import { ErrorPanel } from "../components/ErrorPanel";
import { LockStrip } from "../components/LockStrip";
import { SandboxPanel } from "../components/SandboxPanel";
import { SeverityChip } from "../components/Severity";

const UUID = /^[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}$/i;

const FAILURE_COPY: Record<string, string> = {
  COMPILE_FAILED: "The source did not compile, so it was not analysed. Fix the compile error and scan again.",
  ANALYZER_FAILED: "The compiler or analyser could not run to completion. The contract was not analysed.",
  UNSUPPORTED_COMPILER:
    "No installed compiler satisfies the pragma. Install the supported set with `python -m flare.compiler install`, or change the pragma.",
  TIMEOUT: "The analysis ran past the time limit and was stopped. Nothing was concluded about this contract.",
};

export function ResultPage({ id }: { id: string }) {
  const cached = recall(id);
  const load = useLoad<ScanRecord>(
    () => (cached ? Promise.resolve(cached) : UUID.test(id) ? api.result(id) : Promise.reject(invalid())),
    id,
  );
  if (load.state === "loading") return <p className="page" role="status">Loading result…</p>;
  if (load.state === "error") return <div className="page page-narrow"><ErrorPanel error={load.error} /></div>;
  return <Result r={load.data} />;
}

function invalid() {
  return new ApiError(422, "INVALID_SCAN_ID", "This result link is not valid. Scan IDs are UUIDs.");
}

function Result({ r }: { r: ScanRecord }) {
  const analysed = r.status === "complete";
  const seconds = r.analyzers.reduce((s, a) => s + (a.duration_ms ?? 0), 0) / 1000;
  return (
    <div className="page">
      <header className="result-head">
        <div>
          <h1 className="result-name">
            <code>{r.source_name}</code>
          </h1>
          <p className="muted">
            Scan {r.status} · solc {r.compiler ?? "not resolved"} · {seconds.toFixed(1)} s ·{" "}
            {new Date(r.created_at).toLocaleString()}
          </p>
        </div>
        <div className="verdict" data-testid="verdict">
          {analysed ? (
            <>
              <span className="verdict-label">Overall level</span>
              <SeverityChip level={r.overall_level ?? "Level not reported"} />
            </>
          ) : (
            <span className="chip chip-failed">{r.status === "incomplete" ? "Incomplete" : "Failed"}: no result</span>
          )}
        </div>
      </header>

      {!analysed && (
        <div className="panel panel-warn" role="alert">
          <h2 className="panel-title">This contract was not analysed</h2>
          <p>{FAILURE_COPY[r.error?.code ?? ""] ?? "The scan did not finish."}</p>
          {r.error && (
            <p className="muted small">
              <code>{r.error.code}</code>: {r.error.message}
            </p>
          )}
          <p>A failed or incomplete scan says nothing about whether funds can get stuck.</p>
        </div>
      )}

      {analysed && (
        <>
          <LockStrip findings={r.findings} />
          {r.findings.length === 0 ? (
            <div className="panel panel-none">
              <h2 className="panel-title">No fund-lock pattern found</h2>
              <p>
                None of FLARE's rules matched this contract. That is not a guarantee it is safe: FLARE checks five
                patterns, and the list of what it does not check is below.
              </p>
            </div>
          ) : (
            <section aria-labelledby="findings-h">
              <h2 id="findings-h">Findings ({r.findings.length})</h2>
              <ol className="findings">
                {r.findings.map((f, i) => (
                  <FindingItem key={`${f.rule_id}-${i}`} f={f} />
                ))}
              </ol>
            </section>
          )}
        </>
      )}

      <section aria-labelledby="export-h">
        <h2 id="export-h">Download the report</h2>
        <p className="muted">Built from the stored result. It contains no source code.</p>
        <div className="actions">
          <a className="button button-quiet" href={api.reportUrl(r.scan_id, "pdf")} download>
            Download PDF
          </a>
          <a className="button button-quiet" href={api.reportUrl(r.scan_id, "md")} download={`flare-${r.scan_id}.md`}>
            Download Markdown
          </a>
          <a className="button button-quiet" href={api.reportUrl(r.scan_id, "json")} download={`flare-${r.scan_id}.json`}>
            Download JSON
          </a>
        </div>
      </section>

      {analysed && (
        <section aria-labelledby="uncl-h">
          <h2 id="uncl-h">Other analyser output ({r.unclassified.length})</h2>
          <p className="muted">Slither reported these. They match no FLARE rule and do not affect the level.</p>
          {r.unclassified.length > 0 && (
            <ul className="plain-list">
              {r.unclassified.map((u, i) => (
                <li key={`${u.detector}-${i}`}>
                  <code>{u.detector}</code> ({u.tool_impact}, {lines(u.line_start, u.line_end)}): {u.title}
                </li>
              ))}
            </ul>
          )}
        </section>
      )}

      <section aria-labelledby="nc-h">
        <h2 id="nc-h">Not checked</h2>
        <ul className="plain-list">
          {r.not_checked.map((x) => (
            <li key={x}>{x}</li>
          ))}
        </ul>
      </section>

      <section aria-labelledby="an-h">
        <h2 id="an-h">Analyser runs</h2>
        <table className="table">
          <thead>
            <tr>
              <th scope="col">Tool</th>
              <th scope="col">Version</th>
              <th scope="col">Status</th>
              <th scope="col">Exit code</th>
              <th scope="col">Time</th>
            </tr>
          </thead>
          <tbody>
            {r.analyzers.map((a, i) => (
              <tr key={`${a.name}-${i}`}>
                <th scope="row">{a.name}</th>
                <td>{a.version}</td>
                <td>{a.status}</td>
                <td>{a.exit_code ?? "none"}</td>
                <td>{a.duration_ms == null ? "unknown" : `${a.duration_ms} ms`}</td>
              </tr>
            ))}
          </tbody>
        </table>
        <p className="muted small">
          Source SHA-256 <code className="hash">{r.source_sha256}</code> · {r.size_bytes.toLocaleString("en")} bytes ·{" "}
          {r.line_count.toLocaleString("en")} lines · FLARE {r.flare_version} · scan ID <code>{r.scan_id}</code>
        </p>
      </section>

      {r.sandbox && <SandboxPanel status={r.sandbox} />}

      <p className="disclaimer">{r.disclaimer}</p>
    </div>
  );
}

function lines(a: number | null, b: number | null) {
  if (a == null) return "line unknown";
  return a === b ? `line ${a}` : `lines ${a}–${b}`;
}

function FindingItem({ f }: { f: Finding }) {
  return (
    <li className={`finding finding-${f.severity.toLowerCase()}`}>
      <div className="finding-head">
        <SeverityChip level={f.severity} />
        <span className="finding-cat">{f.category}</span>
        <code className="finding-rule">{f.rule_id}</code>
        <span className="muted">{lines(f.line_start, f.line_end)}</span>
      </div>
      <p className="finding-desc">{f.description}</p>
      {f.where.length > 0 && (
        <p className="small">
          In <code>{f.where.join(", ")}</code>
        </p>
      )}
      <p className="finding-rec">
        <strong>What to change:</strong> {f.recommendation}
      </p>
      <details>
        <summary>Evidence and detector</summary>
        <ul className="plain-list small">
          <li>
            Detector <code>{f.detector}</code> ({f.analyzer}), confidence {f.confidence}, rule version {f.rule_version}
          </li>
          {f.secondary_category && <li>Also relevant to {f.secondary_category}</li>}
          <li>
            Evidence:{" "}
            {f.evidence.map((e, i) => (
              <span key={e}>
                {i > 0 && ", "}
                <code>{e}</code>
              </span>
            ))}
          </li>
          <li>
            <a href="#/recommendations">All rules and recommendations</a>
          </li>
        </ul>
      </details>
    </li>
  );
}
