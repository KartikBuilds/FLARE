export function SeverityChip({ level }: { level: string }) {
  const tone = level === "High" ? "high" : level === "Medium" ? "medium" : "none";
  return <span className={`chip chip-${tone}`}>{level}</span>;
}
