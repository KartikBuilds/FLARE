import { api } from "../lib/api";
import { useLoad } from "../components/useLoad";
import { ErrorPanel } from "../components/ErrorPanel";
import { SeverityChip } from "../components/Severity";

export function RecommendationsPage() {
  const load = useLoad(api.recommendations, "recs");
  return (
    <div className="page page-narrow">
      <h1>Rules and recommendations</h1>
      <p className="lede">
        Every finding FLARE reports comes from one of these versioned rules. Each rule names the fund-lock pattern it
        detects, the change that removes the risk, and the research it is based on.
      </p>
      {load.state === "loading" && <p role="status">Loading rules…</p>}
      {load.state === "error" && <ErrorPanel error={load.error} />}
      {load.state === "ready" &&
        load.data.categories.map((cat) => {
          const rules = load.data.rules.filter((r) => r.category === cat);
          return (
            <section key={cat} aria-labelledby={`cat-${cat}`}>
              <h2 id={`cat-${cat}`}>{cat}</h2>
              {rules.length === 0 ? (
                <p className="muted">No rule in this release.</p>
              ) : (
                rules.map((r) => (
                  <article key={r.rule_id} className="rule">
                    <div className="finding-head">
                      <SeverityChip level={r.severity} />
                      <code className="finding-rule">{r.rule_id}</code>
                      <span className="muted small">
                        version {r.version} · {r.origin === "flare" ? "FLARE detector" : "Slither detector"}{" "}
                        <code>{r.detector}</code>
                      </span>
                    </div>
                    <p>{r.title}</p>
                    <p>
                      <strong>What to change:</strong> {r.recommendation}
                    </p>
                    <p className="muted small">
                      Pattern {r.pattern} · evidence{" "}
                      {r.evidence.map((e, i) => (
                        <span key={e}>
                          {i > 0 && ", "}
                          <code>{e}</code>
                        </span>
                      ))}
                    </p>
                  </article>
                ))
              )}
            </section>
          );
        })}
    </div>
  );
}
