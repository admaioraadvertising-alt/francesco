import { PROGRESS_STAGES } from "@/lib/types";

export default function ProgressStages({ currentStage }: { currentStage: string | null }) {
  const currentIndex = currentStage ? PROGRESS_STAGES.indexOf(currentStage as (typeof PROGRESS_STAGES)[number]) : -1;

  return (
    <div className="card p-8">
      <h2 className="text-lg font-semibold text-ink">Researching…</h2>
      <p className="mt-1 text-sm text-muted">This usually takes a minute or two.</p>
      <ol className="mt-6 space-y-3">
        {PROGRESS_STAGES.map((stage, i) => {
          const done = currentIndex > i || (currentIndex === PROGRESS_STAGES.length - 1 && i <= currentIndex);
          const active = i === currentIndex;
          return (
            <li key={stage} className="flex items-center gap-3">
              <span
                className={`flex h-6 w-6 shrink-0 items-center justify-center rounded-full text-xs font-medium ${
                  active
                    ? "bg-brand-500 text-white animate-pulse"
                    : done
                    ? "bg-green-500 text-white"
                    : "bg-gray-100 text-gray-400"
                }`}
              >
                {done && !active ? "✓" : i + 1}
              </span>
              <span className={`text-sm ${active ? "font-medium text-ink" : done ? "text-ink" : "text-muted"}`}>
                {stage}
              </span>
            </li>
          );
        })}
      </ol>
    </div>
  );
}
