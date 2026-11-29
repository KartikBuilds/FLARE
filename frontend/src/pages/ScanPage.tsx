import { useEffect, useRef, useState, type FormEvent } from "react";
import { api } from "../lib/api";
import { remember } from "../lib/cache";
import { byteLength, checkInput, lineCount, MAX_BYTES, MAX_LINES } from "../lib/limits";
import { go } from "../lib/router";
import { ErrorPanel } from "../components/ErrorPanel";

export function ScanPage() {
  const [name, setName] = useState("Contract.sol");
  const [source, setSource] = useState("");
  const [problem, setProblem] = useState<string | null>(null);
  const [error, setError] = useState<unknown>(null);
  const [busy, setBusy] = useState(false);
  const [elapsed, setElapsed] = useState(0);
  const timer = useRef<number | null>(null);

  useEffect(() => () => {
    if (timer.current) window.clearInterval(timer.current);
  }, []);

  async function onFile(file: File | undefined) {
    setError(null);
    if (!file) return;
    if (!file.name.endsWith(".sol")) {
      setProblem("Choose a file whose name ends in .sol.");
      return;
    }
    if (file.size > MAX_BYTES) {
      setProblem(`That file is ${file.size.toLocaleString("en")} bytes. The limit is ${MAX_BYTES.toLocaleString("en")} bytes.`);
      return;
    }
    const text = await file.text();
    setName(file.name);
    setSource(text);
    setProblem(checkInput(file.name, text));
  }

  async function onSubmit(e: FormEvent) {
    e.preventDefault();
    setError(null);
    const issue = checkInput(name, source);
    setProblem(issue);
    if (issue) return;
    setBusy(true);
    setElapsed(0);
    const started = Date.now();
    timer.current = window.setInterval(() => setElapsed(Math.floor((Date.now() - started) / 1000)), 500);
    try {
      const record = await api.scan(name, source);
      remember(record);
      go(`/results/${record.scan_id}`);
    } catch (err) {
      setError(err);
    } finally {
      if (timer.current) window.clearInterval(timer.current);
      timer.current = null;
      setBusy(false);
    }
  }

  const bytes = byteLength(source);
  const lines = lineCount(source);

  return (
    <div className="page page-narrow">
      <h1 className="display">Can funds get stuck in this contract?</h1>
      <p className="lede">
        Paste one Solidity file or upload it. FLARE compiles it, runs Slither with its fund-lock detectors in a
        sandbox on this machine, and shows where ETH could become permanently unreachable and where token
        transfers can fail silently. It checks five fund-lock categories; it is not an audit.
      </p>
      <form onSubmit={onSubmit} noValidate aria-describedby={problem ? "input-problem" : undefined}>
        <div className="field-row">
          <div className="field">
            <label htmlFor="name">File name</label>
            <input
              id="name"
              value={name}
              onChange={(e) => setName(e.target.value)}
              disabled={busy}
              spellCheck={false}
              autoComplete="off"
            />
          </div>
          <div className="field field-file">
            <label htmlFor="file">Upload a .sol file</label>
            <input id="file" type="file" accept=".sol" disabled={busy} onChange={(e) => onFile(e.target.files?.[0])} />
          </div>
        </div>
        <div className="field">
          <label htmlFor="source">Solidity source</label>
          <textarea
            id="source"
            className="code"
            value={source}
            onChange={(e) => {
              setSource(e.target.value);
              setProblem(null);
            }}
            disabled={busy}
            spellCheck={false}
            rows={18}
            placeholder={"// SPDX-License-Identifier: MIT\npragma solidity ^0.8.24;\n\ncontract Vault { ... }"}
          />
          <p className={`meter ${bytes > MAX_BYTES || lines > MAX_LINES ? "meter-over" : ""}`} aria-live="polite">
            {lines.toLocaleString("en")} / {MAX_LINES.toLocaleString("en")} lines · {bytes.toLocaleString("en")} /{" "}
            {MAX_BYTES.toLocaleString("en")} bytes
          </p>
        </div>
        {problem && (
          <p id="input-problem" className="problem" role="alert">
            {problem}
          </p>
        )}
        <div className="actions">
          <button type="submit" className="button" disabled={busy}>
            {busy ? "Scanning…" : "Run scan"}
          </button>
          {busy && (
            <p className="busy" role="status" aria-live="polite">
              <span className="spinner" aria-hidden="true" /> Compiling and analysing · {elapsed} s. The scan finishes on
              the server even if you leave this page.
            </p>
          )}
        </div>
      </form>
      {error !== null && <ErrorPanel error={error} />}
      <p className="muted small privacy-note">
        The source is sent only to the FLARE server on this machine. It is analysed in a temporary folder that is
        deleted afterwards and is never stored; the result keeps the file name, its SHA-256 and up to five contract
        or function names per finding.
      </p>
    </div>
  );
}
