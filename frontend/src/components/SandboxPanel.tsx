import type { SandboxStatus } from "../lib/types";

const NAMES: Record<string, string> = {
  network_isolation: "Network isolation",
  write_restriction: "Write restriction",
  memory_limit: "Memory limit",
  cpu_limit: "CPU time limit",
  file_size_limit: "File size limit",
  environment_allow_list: "Environment allow-list",
  process_group_kill: "Process-group kill",
};

export const controlName = (key: string) => NAMES[key] ?? key.replace(/_/g, " ");

export function SandboxPanel({ status }: { status: SandboxStatus }) {
  return (
    <section aria-labelledby="sandbox-h">
      <h2 id="sandbox-h">Sandbox on this machine</h2>
      <p className="muted">
        Live status of the machine serving this page ({status.platform}, {status.mode} mode). It is checked
        now, not stored with the scan.
      </p>
      {status.warnings.length > 0 && (
        <ul className="warnings">
          {status.warnings.map((w) => (
            <li key={w}>{w}</li>
          ))}
        </ul>
      )}
      <table className="table">
        <thead>
          <tr>
            <th scope="col">Control</th>
            <th scope="col">Enforced</th>
            <th scope="col">Required here</th>
          </tr>
        </thead>
        <tbody>
          {Object.entries(status.controls).map(([key, c]) => (
            <tr key={key}>
              <th scope="row">{controlName(key)}</th>
              <td className={c.enforced ? "ok" : c.required ? "bad" : "muted"}>{c.enforced ? "Yes" : "No"}</td>
              <td>{c.required ? "Yes" : "No"}</td>
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
