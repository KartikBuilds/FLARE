import { CATEGORIES, type Finding } from "../lib/types";

/** The five fund-lock categories as joined compartments: count and highest severity in each. */
export function LockStrip({ findings }: { findings: Finding[] }) {
  return (
    <ol className="lockstrip" aria-label="Findings by category">
      {CATEGORIES.map((cat) => {
        const hits = findings.filter((f) => f.category === cat);
        const top = hits.some((f) => f.severity === "High") ? "High" : hits.length ? "Medium" : null;
        return (
          <li
            key={cat}
            className={`compartment ${top ? `compartment-${top.toLowerCase()}` : "compartment-empty"}`}
            data-testid={`compartment-${cat}`}
          >
            <span className="compartment-count">{hits.length}</span>
            <span className="compartment-name">{cat}</span>
            <span className="compartment-level">{top ? `highest: ${top}` : "nothing found"}</span>
          </li>
        );
      })}
    </ol>
  );
}
