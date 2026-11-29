"""Reports built only from a stored result. They contain no source text and add no information."""

import json
import re

_SPECIAL = re.compile(r"([\\`*{}\[\]()<>|~&]|(?<![A-Za-z0-9])_|_(?![A-Za-z0-9]))")


def _esc(value) -> str:
    """Make user-influenced text inert in Markdown. Newlines are flattened so nothing can start a new block."""
    return _SPECIAL.sub(r"\\\1", " ".join(str(value).split()))


def _lines(f: dict) -> str:
    a, b = f.get("line_start"), f.get("line_end")
    if a is None:
        return "line unknown"
    return f"line {a}" if a == b else f"lines {a}-{b}"


def to_json(result: dict) -> str:
    return json.dumps(result, indent=2, sort_keys=True)


def to_markdown(result: dict) -> str:
    out = [f"# FLARE report — {_esc(result['source_name'])}", "", f"> {_esc(result['disclaimer'])}", ""]
    out += [f"- Scan ID: {result['scan_id']}", f"- Created: {result['created_at']}",
            f"- FLARE version: {_esc(result['flare_version'])}", f"- Compiler: solc {_esc(result['compiler'] or 'not resolved')}",
            f"- Size: {result['size_bytes']} bytes, {result['line_count']} lines",
            f"- Source SHA-256: {result['source_sha256']}", ""]
    status = result["status"]
    out += ["## Status", "", f"Scan {status}."]
    if status == "complete":
        out += ["", f"**Overall level:** {_esc(result['overall_level'])} (highest severity among classified findings; no numeric score)."]
    else:
        err = result.get("error") or {}
        out += ["", f"Error {_esc(err.get('code'))}: {_esc(err.get('message'))}"]
        out += ["", "No result is available for this scan. A failed or incomplete scan does not mean the contract is safe."]
    out += ["", f"## Findings ({len(result['findings'])})", ""]
    for i, f in enumerate(result["findings"], 1):
        out += [f"{i}. **{_esc(f['rule_id'])} · {_esc(f['category'])} · {_esc(f['severity'])}** — {_esc(f['description'])}",
                f"   - Where: {_esc(', '.join(f['where']) or 'not available')} ({_lines(f)})",
                f"   - Detector: {_esc(f['detector'])} ({_esc(f['analyzer'])}), confidence {_esc(f['confidence'])}, rule version {_esc(f['rule_version'])}",
                f"   - Recommendation: {_esc(f['recommendation'])}",
                f"   - Evidence: {_esc(', '.join(f['evidence']))}"]
    out += ["", f"## Other tool output, not classified ({len(result['unclassified'])})", "",
            "These come from the analyzer, match no FLARE rule and do not affect the level.", ""]
    for u in result["unclassified"]:
        out.append(f"- {_esc(u['detector'])} ({_esc(u['tool_impact'])}, {_lines(u)}): {_esc(u['title'])}")
    out += ["", "## Not checked", ""] + [f"- {_esc(x)}" for x in result["not_checked"]]
    out += ["", "## Analyzer runs", ""]
    for a in result["analyzers"]:
        out.append(f"- {_esc(a['name'])} {_esc(a['version'])} — {_esc(a['status'])}, exit code {a.get('exit_code')}, {a.get('duration_ms')} ms")
    return "\n".join(out) + "\n"
