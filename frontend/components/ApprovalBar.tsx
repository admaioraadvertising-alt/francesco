"use client";

import { useState } from "react";
import { submitApproval } from "@/lib/api";

export default function ApprovalBar({
  projectId,
  status,
  onUpdated,
}: {
  projectId: string;
  status: string;
  onUpdated: (status: string) => void;
}) {
  const [busy, setBusy] = useState<string | null>(null);

  async function act(action: "approve" | "request_more_research") {
    setBusy(action);
    try {
      const project = await submitApproval(projectId, action);
      onUpdated(project.status);
    } finally {
      setBusy(null);
    }
  }

  if (status === "approved") {
    return (
      <div className="card flex items-center gap-2 p-4 text-sm text-green-700">
        ✓ This research has been approved. Recommendations are ready for the strategist to act on.
      </div>
    );
  }

  return (
    <div className="card flex flex-col gap-3 p-4 sm:flex-row sm:items-center sm:justify-between">
      <p className="text-sm text-muted">
        Research is a recommendation only — nothing is published automatically.
      </p>
      <div className="flex gap-2">
        <button
          className="btn-secondary"
          disabled={busy !== null}
          onClick={() => act("request_more_research")}
        >
          {busy === "request_more_research" ? "Updating…" : "Request More Research"}
        </button>
        <button className="btn-primary" disabled={busy !== null} onClick={() => act("approve")}>
          {busy === "approve" ? "Approving…" : "Approve Research"}
        </button>
      </div>
    </div>
  );
}
