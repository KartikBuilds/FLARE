export type Severity = "High" | "Medium";
export type ScanStatus = "complete" | "failed" | "incomplete";

export interface Finding {
  rule_id: string;
  rule_version: string;
  category: string;
  secondary_category: string | null;
  severity: Severity;
  confidence: string;
  detector: string;
  analyzer: string;
  line_start: number | null;
  line_end: number | null;
  where: string[];
  description: string;
  recommendation: string;
  evidence: string[];
}

export interface Unclassified {
  detector: string;
  tool_impact: string;
  title: string;
  line_start: number | null;
  line_end: number | null;
}

export interface AnalyzerRun {
  name: string;
  version: string;
  status: string;
  exit_code: number | null;
  duration_ms: number | null;
  command?: string[] | string;
}

export interface Control {
  enforced: boolean;
  required: boolean;
  reason: string;
}

export interface SandboxStatus {
  platform: string;
  mode: "strict" | "permissive";
  scan_permitted: boolean;
  controls: Record<string, Control>;
  unavailable: string[];
  warnings: string[];
}

export interface ScanRecord {
  scan_id: string;
  created_at: string;
  status: ScanStatus;
  source_name: string;
  source_sha256: string;
  size_bytes: number;
  line_count: number;
  compiler: string | null;
  analyzers: AnalyzerRun[];
  findings: Finding[];
  unclassified: Unclassified[];
  not_checked: string[];
  error: { code: string; message: string } | null;
  overall_level: string | null;
  flare_version: string;
  disclaimer: string;
  sandbox?: SandboxStatus;
}

export interface Health {
  status: string;
  version: string;
  sandbox: SandboxStatus;
}

export interface Rule {
  rule_id: string;
  version: string;
  category: string;
  secondary_category: string | null;
  severity: Severity;
  title: string;
  recommendation: string;
  pattern: string;
  evidence: string[];
  detector: string;
  origin: string;
}

export interface Recommendations {
  categories: string[];
  rules: Rule[];
}

export interface CategoryMetrics {
  controls: number;
  false_alarm_rate_on_controls: number;
  false_negative: string[];
  false_positive_on_controls: string[];
  precision: number | null;
  recall: number | null;
  recall_95ci_wilson: [number, number];
  true_positive: string[];
  vulnerable_contracts: number;
  [extra: string]: unknown;
}

export interface BenchmarkRun {
  label: string;
  blind: boolean;
  metrics: {
    caveats?: string[];
    contracts?: number;
    corpus_sha256?: string;
    flare_version?: string;
    git_commit?: string;
    metrics: Record<string, CategoryMetrics>;
    tool_failures?: string[];
    [extra: string]: unknown;
  };
}

export const CATEGORIES = [
  "Library Dependencies",
  "Withdrawal Failures",
  "Missing Recovery",
  "State Transitions",
  "Transfer Logic",
] as const;
