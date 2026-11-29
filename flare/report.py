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


_ASCII = str.maketrans({"—": "-", "–": "-", "‘": "'", "’": "'", "“": '"',
                        "”": '"', "…": "...", " ": " ", "·": "-"})


def _pdf_text(value) -> str:
    """Flatten to one line and keep only what the PDF core fonts can draw (Latin-1)."""
    text = " ".join(str(value).split()).translate(_ASCII)
    return text.encode("latin-1", "replace").decode("latin-1")


def report_lines(result: dict) -> list[tuple[str, str]]:
    """The report as (style, text) pairs: 'h1', 'h2', 'b' (bold) or 'p'. Same data as to_markdown."""
    out = [("h1", f"FLARE report - {result['source_name']}"), ("b", result["disclaimer"]),
           ("p", f"Scan ID: {result['scan_id']}"), ("p", f"Created: {result['created_at']}"),
           ("p", f"FLARE version: {result['flare_version']}"),
           ("p", f"Compiler: solc {result['compiler'] or 'not resolved'}"),
           ("p", f"Size: {result['size_bytes']} bytes, {result['line_count']} lines"),
           ("p", f"Source SHA-256: {result['source_sha256']}"), ("h2", "Status"), ("p", f"Scan {result['status']}.")]
    if result["status"] == "complete":
        out.append(("b", f"Overall level: {result['overall_level']} (highest severity among classified findings; no numeric score)."))
    else:
        err = result.get("error") or {}
        out += [("p", f"Error {err.get('code')}: {err.get('message')}"),
                ("b", "No result is available for this scan. A failed or incomplete scan does not mean the contract is safe.")]
    out.append(("h2", f"Findings ({len(result['findings'])})"))
    for i, f in enumerate(result["findings"], 1):
        out += [("b", f"{i}. {f['rule_id']} - {f['category']} - {f['severity']}"), ("p", f["description"]),
                ("p", f"Where: {', '.join(f['where']) or 'not available'} ({_lines(f)})"),
                ("p", f"Detector: {f['detector']} ({f['analyzer']}), confidence {f['confidence']}, rule version {f['rule_version']}"),
                ("p", f"Recommendation: {f['recommendation']}"), ("p", f"Evidence: {', '.join(f['evidence'])}")]
    out += [("h2", f"Other tool output, not classified ({len(result['unclassified'])})"),
            ("p", "These come from the analyzer, match no FLARE rule and do not affect the level.")]
    out += [("p", f"- {u['detector']} ({u['tool_impact']}, {_lines(u)}): {u['title']}") for u in result["unclassified"]]
    out.append(("h2", "Not checked"))
    out += [("p", f"- {x}") for x in result["not_checked"]]
    out.append(("h2", "Analyzer runs"))
    out += [("p", f"- {a['name']} {a['version']} - {a['status']}, exit code {a.get('exit_code')}, {a.get('duration_ms')} ms")
            for a in result["analyzers"]]
    return out


def to_pdf(result: dict) -> bytes:
    """A PDF built only from the stored result (FR-07). Streams are left uncompressed so the
    text can be checked against the stored record."""
    from fpdf import FPDF

    pdf = FPDF(format="A4")
    pdf.compress = False
    pdf.set_auto_page_break(auto=True, margin=15)
    pdf.set_title(_pdf_text(f"FLARE report - {result['source_name']}"))
    pdf.set_creator("FLARE")
    pdf.add_page()
    sizes = {"h1": 15, "h2": 12, "b": 10, "p": 10}
    for style, text in report_lines(result):
        pdf.set_font("Helvetica", "" if style == "p" else "B", sizes[style])
        if style == "h2":
            pdf.ln(3)
        pdf.multi_cell(0, 6 if style == "h1" else 5, _pdf_text(text), new_x="LMARGIN", new_y="NEXT")
    return bytes(pdf.output())
