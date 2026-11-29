"""Child process that runs Slither: `python -m flare.worker <file> <solc_path>`.

Runs in its own process so the engine can kill it on timeout. Prints exactly
one JSON object on the last line of stdout and never prints source code.
"""

import importlib.metadata
import json
import re
import subprocess
import sys

from flare.mapping import DETECTOR_MAP

# Compiler messages are never shown to the user: they can quote source in many
# ways (literals, identifiers, old-solc excerpts). The worker recognizes known
# message types and reports FLARE's own fixed wording plus the line number.
_HEADER = re.compile(r"(?:^|\s)\w*Error: ")
_OLD_LOCATION = re.compile(r":(\d+):\d+:\s*$")          # solc < 0.6: "file:LINE:COL: Error: ..."
_NEW_LOCATION = re.compile(r"-->\s*[^\n]*?:(\d+):\d+")  # solc >= 0.6: " --> file:LINE:COL:"
_TEMPLATES = [
    (re.compile(r"^Expected "), "Syntax error"),
    (re.compile(r"^(Function|Contract|Expected)? ?(declaration|definition|pragma)", re.I), "Syntax error"),
    (re.compile(r"not implicitly convertible|Invalid type|Type .* is not"), "Type mismatch"),
    (re.compile(r"^Undeclared identifier"), "Undeclared identifier"),
    (re.compile(r"^Member .* not found|not found or not visible"), "Unknown member or name"),
    (re.compile(r"already declared"), "Duplicate declaration"),
    (re.compile(r"requires different compiler version"), "Compiler version mismatch"),
    (re.compile(r"Wrong argument count|Invalid number of arguments"), "Wrong number of arguments"),
]


def compile_reason(text: str) -> str:
    """FLARE-owned description of the first compiler error, with its line.

    No compiler text is passed through: the message only selects one of the
    fixed labels above (or a generic one), so nothing from the source can
    reach the output.
    """
    header = _HEADER.search(text)
    if not header:
        return "The compiler reported an error."
    message = text[header.end():header.end() + 300].split("\n", 1)[0]
    label = next((name for pattern, name in _TEMPLATES if pattern.search(message)), "Compiler error")
    location = _OLD_LOCATION.search(text[max(0, header.start() - 300):header.start() + 1])
    if location is None:
        location = _NEW_LOCATION.search(text, header.end())
    return f"{label} (line {location.group(1)})" if location else label


def _compiler_runs(solc_path: str) -> bool:
    try:
        return subprocess.run([solc_path, "--version"], capture_output=True, timeout=30).returncode == 0
    except (OSError, subprocess.SubprocessError):
        return False


def _caused_by_memory(exc: BaseException) -> bool:
    seen = set()
    while exc is not None and id(exc) not in seen:
        if isinstance(exc, MemoryError):
            return True
        seen.add(id(exc))
        exc = exc.__cause__ or exc.__context__
    return False


def _emit(obj: dict) -> None:
    sys.stdout.write(json.dumps(obj) + "\n")
    sys.stdout.flush()


def _lines(result: dict) -> tuple[int | None, int | None]:
    for element in result.get("elements", []):
        lines = element.get("source_mapping", {}).get("lines") or []
        if lines:
            return min(lines), max(lines)
    return None, None


def _where(result: dict) -> list[str]:
    """Contract and function names only (identifiers, never statements)."""
    names: list[str] = []
    for element in result.get("elements", []):
        kind = element.get("type")
        if kind == "function":
            parent = element.get("type_specific_fields", {}).get("parent", {}).get("name")
            names.append(f"{parent}.{element['name']}" if parent else element["name"])
        elif kind == "contract":
            names.append(element["name"])
    return list(dict.fromkeys(names))[:5]


def main(argv: list[str]) -> int:
    path, solc_path = argv[0], argv[1]
    from slither import Slither
    from slither.detectors import all_detectors
    from slither.detectors.abstract_detector import AbstractDetector

    from flare.detectors import ALL as FLARE_DETECTORS

    try:
        slither = Slither(path, solc=solc_path, compile_force_framework="solc")
    except Exception as exc:  # compile failure; report the solc error type only
        text = str(exc)
        if _caused_by_memory(exc):
            _emit({"ok": False, "code": "ANALYZER_FAILED",
                   "message": "The analyzer ran out of memory (a resource limit was reached). "
                              "This does not mean the source is invalid."})
            return 0
        if not _HEADER.search(text):
            # No compiler error was reported, so the source was not shown to be invalid (review I-1).
            why = ("The compiler could not run" if not _compiler_runs(solc_path)
                   else "The analyzer failed before the compiler reported any error")
            _emit({"ok": False, "code": "ANALYZER_FAILED",
                   "message": f"{why}, possibly because a resource limit was reached. "
                              "This does not mean the source is invalid."})
            return 0
        _emit({"ok": False, "code": "COMPILE_FAILED",
               "message": f"The source did not compile. {compile_reason(text)}"})
        return 0

    classes = [getattr(all_detectors, name) for name in dir(all_detectors)]
    classes = [c for c in classes if isinstance(c, type) and issubclass(c, AbstractDetector) and c.ARGUMENT]
    classes += list(FLARE_DETECTORS)
    for cls in classes:
        slither.register_detector(cls)
    registered = {d.ARGUMENT for d in slither.detectors}
    missing = sorted(set(DETECTOR_MAP) - registered)
    if missing:  # never let a missing detector turn into a clean report
        _emit({"ok": False, "code": "ANALYZER_FAILED",
               "message": "Mapped detector(s) not available in this Slither version: " + ", ".join(missing)})
        return 0
    helps = {c.ARGUMENT: c.HELP for c in classes}
    detectors = []
    for batch in slither.run_detectors():
        for r in batch:
            start, end = _lines(r)
            detectors.append({
                "check": r.get("check"), "impact": r.get("impact", ""), "confidence": r.get("confidence", ""),
                "line_start": start, "line_end": end, "where": _where(r), "title": helps.get(r.get("check"), ""),
            })
    _emit({
        "ok": True,
        "slither_version": importlib.metadata.version("slither-analyzer"),
        "detectors": detectors,
    })
    return 0


if __name__ == "__main__":
    raise SystemExit(main(sys.argv[1:]))
