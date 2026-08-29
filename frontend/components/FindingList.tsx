import type { Finding } from "@/lib/types";

const KIND_STYLES: Record<string, string> = {
  fact: "bg-green-100 text-green-700",
  inference: "bg-amber-100 text-amber-700",
  recommendation: "bg-brand-100 text-brand-700",
};

const CONFIDENCE_STYLES: Record<string, string> = {
  high: "text-green-700",
  medium: "text-amber-700",
  low: "text-red-600",
};

export function FindingItem({ finding }: { finding: Finding }) {
  return (
    <li className="border-b border-line py-3 last:border-b-0">
      <div className="flex flex-wrap items-center gap-2">
        <span className={`badge ${KIND_STYLES[finding.kind]}`}>{finding.kind}</span>
        {finding.confidence && (
          <span className={`text-xs font-medium ${CONFIDENCE_STYLES[finding.confidence]}`}>
            Confidence: {finding.confidence}
          </span>
        )}
      </div>
      <p className="mt-1.5 text-sm text-ink">{finding.statement}</p>
      {finding.reason && <p className="mt-1 text-xs text-muted">Why: {finding.reason}</p>}
      {finding.sources.length > 0 && (
        <ul className="mt-1.5 space-y-0.5">
          {finding.sources.map((s, i) => (
            <li key={i} className="text-xs">
              <a href={s.url} target="_blank" rel="noreferrer" className="text-brand-600 hover:underline">
                {s.title || s.url}
              </a>
            </li>
          ))}
        </ul>
      )}
    </li>
  );
}

export default function FindingList({ title, findings }: { title: string; findings: Finding[] }) {
  return (
    <div className="card p-5">
      <h3 className="text-sm font-semibold text-ink">{title}</h3>
      {findings.length === 0 ? (
        <p className="mt-2 text-sm text-muted">Insufficient evidence available.</p>
      ) : (
        <ul className="mt-1">
          {findings.map((f, i) => (
            <FindingItem key={i} finding={f} />
          ))}
        </ul>
      )}
    </div>
  );
}
