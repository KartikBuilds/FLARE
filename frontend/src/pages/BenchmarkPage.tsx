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
          Measured results from running FLARE's real engine on a corpus that was frozen before any FLARE detector or
          rule was written (the stock Slither detectors were already mapped). The figures below are read from the
          generated <code>metrics.json</code>; nothing is typed in by hand.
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

type Flagged = { id: string; label: string; flagged_categories: string[] };

function Run({ run }: { run: BenchmarkRun }) {
  const m = run.metrics;
  const flaggedControls = (m.safe_or_clean_flagged_in_any_category as Flagged[] | undefined) ?? [];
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
      <div className="panel panel-warn">
        <h3 className="panel-title">How to read these numbers</h3>
        <ul className="plain-list">
          <li>
            The same person wrote the corpus and the FLARE detectors. The detectors were developed on separate
            fixtures, but this is not an independent test.
          </li>
          <li>
            Each category's controls include the same three clean contracts, so the false-alarm rates are not
            independent of each other. Precision and false-alarm rates have no interval and rest on very few
            contracts.
          </li>
          <li>Findings outside a contract's labelled category are listed below the table, not hidden.</li>
        </ul>
      </div>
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
              <th scope="col">Also flagged here (other categories' vulnerable contracts)</th>
            </tr>
          </thead>
          <tbody>
            {Object.entries(m.metrics).map(([cat, c]) => (
              <Row key={cat} cat={cat} c={c} />
            ))}
          </tbody>
        </table>
      </div>
      {flaggedControls.length > 0 && (
        <>
          <h3>Safe or clean contracts flagged in any category</h3>
          <ul className="plain-list">
            {flaggedControls.map((c) => (
              <li key={c.id}>
                <code>{c.id}</code> (labelled {c.label}): flagged for {c.flagged_categories.join(", ")}
              </li>
            ))}
          </ul>
        </>
      )}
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
  const cross = (c["flagged_on_other_categories_vulnerable (not counted as TP or FP)"] as string[] | undefined) ?? [];
  return (
    <tr>
      <th scope="row">{cat}</th>
      <td>
        {pct(c.recall)} ({c.true_positive.length}/{c.vulnerable_contracts})
      </td>
      <td>
        {pct(lo)} to {pct(hi)}
      </td>
      <td>
        {pct(c.precision)} ({c.true_positive.length} of {c.true_positive.length + c.false_positive_on_controls.length} flagged)
      </td>
      <td>
        {pct(c.false_alarm_rate_on_controls)} ({c.false_positive_on_controls.length}/{c.controls})
      </td>
      <td>{c.false_negative.length ? c.false_negative.join(", ") : "none"}</td>
      <td>{cross.length ? cross.map((id) => <code key={id}>{id} </code>) : "none"}</td>
    </tr>
  );
}
