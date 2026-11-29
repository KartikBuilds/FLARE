import { useEffect, useRef } from "react";
import { api } from "./lib/api";
import { useRoute, type Route } from "./lib/router";
import { useLoad } from "./components/useLoad";
import { ScanPage } from "./pages/ScanPage";
import { ResultPage } from "./pages/ResultPage";
import { RecommendationsPage } from "./pages/RecommendationsPage";
import { BenchmarkPage } from "./pages/BenchmarkPage";
import { AboutPage } from "./pages/AboutPage";
import { controlName } from "./components/SandboxPanel";

const NAV: { href: string; label: string; page: Route["page"] }[] = [
  { href: "#/", label: "Scan", page: "scan" },
  { href: "#/recommendations", label: "Recommendations", page: "recommendations" },
  { href: "#/benchmark", label: "Benchmark", page: "benchmark" },
  { href: "#/about", label: "About and privacy", page: "about" },
];

export function App() {
  const route = useRoute();
  const main = useRef<HTMLElement>(null);
  const first = useRef(true);
  useEffect(() => {
    // After navigation, move focus to the new page so keyboard and screen-reader users land on it.
    // Not on first load, so the skip link stays the first thing Tab reaches.
    if (first.current) {
      first.current = false;
      return;
    }
    main.current?.focus();
    window.scrollTo(0, 0);
  }, [route]);
  return (
    <>
      <a className="skip" href="#main" onClick={(e) => { e.preventDefault(); main.current?.focus(); }}>
        Skip to content
      </a>
      <header className="site-head">
        <a className="brand" href="#/">
          <span className="brand-mark" aria-hidden="true" />
          FLARE
        </a>
        <nav aria-label="Main">
          <ul>
            {NAV.map((n) => (
              <li key={n.href}>
                <a href={n.href} aria-current={route.page === n.page ? "page" : undefined}>
                  {n.label}
                </a>
              </li>
            ))}
          </ul>
        </nav>
        <SandboxBadge />
      </header>
      <main id="main" ref={main} tabIndex={-1}>
        <Page route={route} />
      </main>
      <footer className="site-foot">
        <p>FLARE is a triage aid, not an audit. An empty report does not mean the contract is safe.</p>
      </footer>
    </>
  );
}

function Page({ route }: { route: Route }) {
  switch (route.page) {
    case "scan":
      return <ScanPage />;
    case "result":
      return <ResultPage id={route.id} />;
    case "recommendations":
      return <RecommendationsPage />;
    case "benchmark":
      return <BenchmarkPage />;
    case "about":
      return <AboutPage />;
    default:
      return (
        <div className="page page-narrow">
          <h1>Page not found</h1>
          <p>
            <a href="#/">Start a scan</a>
          </p>
        </div>
      );
  }
}

function SandboxBadge() {
  const health = useLoad(api.health, "health");
  if (health.state === "loading") return <p className="badge badge-muted" role="status">Checking server…</p>;
  if (health.state === "error")
    return (
      <p className="badge badge-bad" role="status">
        Server not reachable
      </p>
    );
  const s = health.data.sandbox;
  const missing = Object.entries(s.controls).filter(([, c]) => c.required && !c.enforced).map(([k]) => controlName(k));
  if (!s.scan_permitted)
    return (
      <p className="badge badge-bad" role="status" title={`Missing: ${missing.join(", ")}`}>
        Scans refused: sandbox incomplete ({missing.join(", ")})
      </p>
    );
  if (missing.length)
    return (
      <p className="badge badge-warn" role="status">
        Permissive mode: {missing.join(", ")} not enforced
      </p>
    );
  return (
    <p className="badge badge-ok" role="status">
      Sandbox {s.mode}: all required controls on · v{health.data.version}
    </p>
  );
}
