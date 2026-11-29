"""Result types for a FLARE scan."""

from dataclasses import asdict, dataclass, field

from flare import __version__

SEVERITY_ORDER = ("Critical", "High", "Medium", "Low")
DISCLAIMER = "FLARE is a triage aid, not an audit. An empty report does not mean the contract is safe."


@dataclass(frozen=True)
class Finding:
    detector: str
    analyzer: str
    category: str
    severity: str
    confidence: str
    line_start: int | None
    line_end: int | None
    description: str
    rule_id: str | None = None
    rule_version: str | None = None
    secondary_category: str | None = None
    recommendation: str = ""
    evidence: tuple[str, ...] = ()
    where: tuple[str, ...] = ()          # contract and function names, never statements
    classification: str = "classified"


@dataclass(frozen=True)
class UnclassifiedFinding:
    """Tool output that matches no FLARE rule. Kept visible; never affects the level."""

    detector: str
    analyzer: str
    tool_impact: str
    confidence: str
    line_start: int | None
    line_end: int | None
    title: str                           # the detector's fixed help text


@dataclass(frozen=True)
class AnalyzerRun:
    name: str
    version: str
    status: str  # completed | failed | timed_out
    exit_code: int | None = None
    duration_ms: int | None = None
    command: tuple[str, ...] = ()   # arguments with the private temp path replaced by <source>


@dataclass
class ScanResult:
    status: str  # complete | incomplete | failed
    source_name: str
    source_sha256: str | None
    size_bytes: int | None
    line_count: int | None
    compiler: str | None
    analyzers: list[AnalyzerRun]
    findings: list[Finding]
    error: dict | None
    not_checked: list[str]
    unclassified: list[UnclassifiedFinding] = field(default_factory=list)

    def overall_level(self) -> str | None:
        """Highest severity found. Only a complete scan gets a level."""
        if self.status != "complete":
            return None
        for level in SEVERITY_ORDER:
            if any(f.severity == level for f in self.findings):
                return level
        return "None found"

    def to_dict(self) -> dict:
        data = asdict(self)
        data["flare_version"] = __version__
        data["overall_level"] = self.overall_level()
        data["disclaimer"] = DISCLAIMER
        return data
