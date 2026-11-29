import { ApiError } from "../lib/api";

const ADVICE: Record<string, string> = {
  BUSY: "The server is already running its maximum number of scans. Wait for one to finish, then run the scan again.",
  SANDBOX_UNAVAILABLE:
    "This machine cannot enforce every required sandbox control, so FLARE refused to analyse the source. Nothing was stored. See docs/RUNNING.md for how to enable the missing controls.",
  FILE_TOO_LARGE: "Reduce the file to the size limit, or scan the contracts one file at a time.",
  TOO_MANY_LINES: "Reduce the file to the line limit, or scan the contracts one file at a time.",
  UNRESOLVED_IMPORT: "FLARE scans one self-contained file. Flatten the contract so it has no imports, then scan again.",
  NO_PRAGMA: "Add a pragma solidity line so FLARE can choose the compiler.",
  NO_CONTRACT: "Paste the whole contract: the file must declare at least one contract, library or interface.",
  NETWORK: "Start the server with the command in docs/RUNNING.md, then try again.",
  INTERNAL_ERROR: "Quote the request ID below when reporting this.",
};

export function ErrorPanel({ error, title }: { error: unknown; title?: string }) {
  const e = error instanceof ApiError ? error : new ApiError(0, "UNKNOWN", "Something went wrong in the interface.");
  return (
    <div className="panel panel-error" role="alert">
      <h2 className="panel-title">{title ?? headline(e)}</h2>
      <p>{e.message}</p>
      {ADVICE[e.code] && <p>{ADVICE[e.code]}</p>}
      <p className="muted small">
        Code <code>{e.code}</code>
        {e.status > 0 && <> · HTTP {e.status}</>}
        {e.requestId && (
          <>
            {" "}
            · request ID <code>{e.requestId}</code>
          </>
        )}
      </p>
    </div>
  );
}

function headline(e: ApiError): string {
  if (e.status === 0) return "The server could not be reached";
  if (e.status === 429) return "The server is busy";
  if (e.status === 503) return "Scan refused: sandbox incomplete";
  if (e.status === 413) return "The source is too large";
  if (e.status === 422) return "The input was not accepted";
  if (e.status === 404) return "Not found";
  return "The request failed";
}
