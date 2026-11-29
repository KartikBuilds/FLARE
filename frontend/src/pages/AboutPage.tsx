export function AboutPage() {
  return (
    <div className="page page-narrow prose">
      <h1>About FLARE</h1>
      <p className="lede">
        FLARE answers one question about a Solidity contract: can funds get permanently stuck in it, and where? It is
        a triage aid for developers and reviewers. It is not a security audit, and an empty report does not mean the
        contract is safe.
      </p>
      <h2>What it checks</h2>
      <p>
        Five fund-lock categories: Library Dependencies, Withdrawal Failures, Missing Recovery, State Transitions and
        Transfer Logic. Each finding comes from a versioned rule; see <a href="#/recommendations">Rules and
        recommendations</a>. The overall level is the highest severity found (High or Medium), or "None found". There
        is no numeric risk score in this release.
      </p>
      <h2>What it does not check</h2>
      <ul>
        <li>Reentrancy, access control, oracle and arithmetic bugs, and anything outside the five categories.</li>
        <li>Multi-file projects and imports: flatten a contract into one file first.</li>
        <li>Deployed contracts by address: paste or upload the source instead.</li>
        <li>
          A contract whose every exit path depends on one external contract that cannot be replaced (pattern P2,
          the Percent Finance incident). FLARE has no detector for it.
        </li>
        <li>Tokens held by the contract being locked: only ETH is checked for that.</li>
        <li>Behaviour that depends on other contracts or on-chain state. FLARE does not run the code.</li>
        <li>Each result lists exactly what was not checked for that scan.</li>
      </ul>
      <h2>Privacy</h2>
      <ul>
        <li>FLARE runs on your machine. The source goes only to the local server and no other service.</li>
        <li>
          The source is analysed in a temporary folder that is deleted afterwards. It is never written to the
          database, logs or reports.
        </li>
        <li>
          Each stored result keeps the file name, size, line count, SHA-256, compiler version, findings and up to five
          contract or function names per finding to locate it. Results are in <code>~/.flare/flare.db</code> unless
          <code> FLARE_DB_PATH</code> says otherwise; delete that file to remove them.
        </li>
        <li>This interface keeps nothing in browser storage.</li>
      </ul>
      <h2>Sandbox</h2>
      <p>
        Analysis runs in a restricted process: no network, limited CPU time, file size and memory (Linux), and a
        cleaned environment. In strict mode, the default, FLARE refuses to scan if a required control cannot be
        enforced on this machine. The header shows the live status.
      </p>
      <h2>Approved use</h2>
      <p>
        This release is approved for local use on a trusted machine. It is not approved for shared, untrusted or
        public deployment, which would need authentication and rate limiting.
      </p>
    </div>
  );
}
