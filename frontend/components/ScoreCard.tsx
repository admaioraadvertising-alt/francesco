import type { AMAResearchScore } from "@/lib/types";

function scoreColor(score: number): string {
  if (score >= 70) return "text-green-600";
  if (score >= 40) return "text-amber-600";
  return "text-red-600";
}

export default function ScoreCard({ score }: { score: AMAResearchScore }) {
  return (
    <div className="card p-6">
      <div className="flex items-center justify-between">
        <h3 className="text-sm font-semibold text-ink">AMA Research Score</h3>
        <span className={`text-2xl font-semibold ${scoreColor(score.overall)}`}>{score.overall}/100</span>
      </div>
      <div className="mt-4 space-y-3">
        {score.categories.map((cat) => (
          <details key={cat.name} className="group">
            <summary className="flex cursor-pointer items-center justify-between text-sm">
              <span className="text-ink">{cat.name}</span>
              <span className={`font-medium ${scoreColor(cat.score)}`}>{cat.score}</span>
            </summary>
            <p className="mt-1 text-xs text-muted">{cat.explanation}</p>
            {cat.criteria_met.length > 0 && (
              <ul className="mt-1 space-y-0.5">
                {cat.criteria_met.map((c) => (
                  <li key={c} className="text-xs text-green-700">✓ {c}</li>
                ))}
              </ul>
            )}
            {cat.criteria_missed.length > 0 && (
              <ul className="mt-1 space-y-0.5">
                {cat.criteria_missed.map((c) => (
                  <li key={c} className="text-xs text-muted">– {c}</li>
                ))}
              </ul>
            )}
          </details>
        ))}
      </div>
    </div>
  );
}
