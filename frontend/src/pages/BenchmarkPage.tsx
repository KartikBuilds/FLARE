import { api } from "../lib/api";
import type { BenchmarkRun, CategoryMetrics } from "../lib/types";
import { useLoad } from "../components/useLoad";
import { ErrorPanel } from "../components/ErrorPanel";

const pct = (x: number | null | undefined) => (x == null ? "not defined" : `${Math.round(x * 100)}%`);

export function BenchmarkPage() {
  const load = useLoad(api.benchmark, "bench");
  return (
    <div className="page">
      <div className="page-narrow">
        <h1>Benchmark</h1>
        <p className="lede">
          Measured results from running FLARE's real engine on a corpus that was frozen before any detector existed.
          The figures below are read from the generated <code>metrics.json</code>; nothing is typed in by hand.
        </p>
      </div>
      {load.state === "loading" && <p role="status">Loading benchmark…</p>}
      {load.state === "error" && (
        <div className="page-narrow">
          <ErrorPanel error={load.error} title="No benchmark results on this installation" />
        </div>
      )}
      {load.state === "ready" && load.data.runs.map((run) => <Run key={run.label} run={run} />)}
    </div>
  );
}

function Run({ run }: { run: BenchmarkRun }) {
  const m = run.metrics;
  return (
    <section aria-labelledby={`run-${run.label}`}>
      <h2 id={`run-${run.label}`}>
        Run <code>{run.label}</code> {run.blind ? "(blind, first run)" : "(after detector changes, not blind)"}
      </h2>
      <p className="muted small">
        {m.contracts ?? "?"} contracts · FLARE {m.flare_version ?? "?"} · commit <code>{(m.git_commit ?? "").slice(0, 10)}</code> ·
        corpus <code className="hash">{(m.corpus_sha256 ?? "").slice(0, 16)}…</code>
      </p>
      {m.caveats && m.caveats.length > 0 && (
        <div className="panel panel-warn">
          <h3 className="panel-title">Read these limits first</h3>
          <ul className="plain-list">
            {m.caveats.map((c) => (
              <li key={c}>{c}</li>
            ))}
          </ul>
        </div>
      )}
      <div className="table-wrap" tabIndex={0} role="region" aria-label={`Metrics for run ${run.label}`}>
        <table className="table">
          <thead>
            <tr>
              <th scope="col">Category</th>
              <th scope="col">Recall</th>
              <th scope="col">Recall 95% interval</th>
              <th scope="col">Precision</th>
              <th scope="col">False alarms on controls</th>
              <th scope="col">Missed</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(m.metrics).map(([cat, c]) => (
              <Row key={cat} cat={cat} c={c} />
            ))}
          </tbody>
        </table>
      </div>
      {m.tool_failures && m.tool_failures.length > 0 && (
        <p>
          Tool failures (excluded from the rates): <code>{m.tool_failures.join(", ")}</code>
        </p>
      )}
    </section>
  );
}

function Row({ cat, c }: { cat: string; c: CategoryMetrics }) {
  const [lo, hi] = c.recall_95ci_wilson ?? [null, null];
  return (
    <tr>
      <th scope="row">{cat}</th>
      <td>
        {pct(c.recall)} ({c.true_positive.length}/{c.vulnerable_contracts})
      </td>
      <td>
        {pct(lo)} to {pct(hi)}
      </td>
      <td>{pct(c.precision)}</td>
      <td>
        {pct(c.false_alarm_rate_on_controls)} ({c.false_positive_on_controls.length}/{c.controls})
      </td>
      <td>{c.false_negative.length ? c.false_negative.join(", ") : "none"}</td>
    </tr>
  );
}
