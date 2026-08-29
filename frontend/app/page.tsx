"use client";

import Link from "next/link";
import { useEffect, useState } from "react";
import AuthGuard from "@/components/AuthGuard";
import Header from "@/components/Header";
import { listProjects } from "@/lib/api";
import type { ProjectSummary } from "@/lib/types";

const STATUS_STYLES: Record<string, string> = {
  draft: "bg-gray-100 text-gray-700",
  researching: "bg-amber-100 text-amber-700",
  pending_review: "bg-blue-100 text-blue-700",
  approved: "bg-green-100 text-green-700",
  more_research_requested: "bg-purple-100 text-purple-700",
  failed: "bg-red-100 text-red-700",
};

function StatusBadge({ status }: { status: string }) {
  return (
    <span className={`badge ${STATUS_STYLES[status] ?? "bg-gray-100 text-gray-700"}`}>
      {status.replace(/_/g, " ")}
    </span>
  );
}

function DashboardContent() {
  const [projects, setProjects] = useState<ProjectSummary[] | null>(null);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    listProjects()
      .then(setProjects)
      .catch((err) => setError(err.message ?? "Failed to load projects."));
  }, []);

  return (
    <div className="min-h-screen">
      <Header />
      <main className="mx-auto max-w-6xl px-6 py-10">
        <div className="flex items-center justify-between">
          <div>
            <h1 className="text-2xl font-semibold text-ink">Projects</h1>
            <p className="mt-1 text-sm text-muted">
              Every research project is saved — reopen one to load its previous research.
            </p>
          </div>
          <Link href="/new" className="btn-primary">
            + New Research Project
          </Link>
        </div>

        {error && <p className="mt-6 text-sm text-red-600">{error}</p>}

        {projects === null && !error && <p className="mt-10 text-sm text-muted">Loading projects…</p>}

        {projects && projects.length === 0 && (
          <div className="card mt-10 p-10 text-center">
            <p className="text-sm text-muted">
              No research projects yet. Start your first one to see it appear here.
            </p>
            <Link href="/new" className="btn-primary mt-4 inline-flex">
              + New Research Project
            </Link>
          </div>
        )}

        {projects && projects.length > 0 && (
          <div className="mt-8 grid grid-cols-1 gap-4 sm:grid-cols-2 lg:grid-cols-3">
            {projects.map((p) => (
              <Link
                key={p.id}
                href={`/projects/${p.id}`}
                className="card block p-5 transition hover:shadow-md"
              >
                <div className="flex items-start justify-between gap-2">
                  <h2 className="font-medium text-ink">{p.company_name}</h2>
                  <StatusBadge status={p.status} />
                </div>
                <p className="mt-1 text-sm text-muted">
                  {[p.industry, p.location].filter(Boolean).join(" · ") || "No details yet"}
                </p>
                <p className="mt-3 text-xs text-muted">
                  Updated {new Date(p.updated_at).toLocaleString()}
                </p>
              </Link>
            ))}
          </div>
        )}
      </main>
    </div>
  );
}

export default function DashboardPage() {
  return (
    <AuthGuard>
      <DashboardContent />
    </AuthGuard>
  );
}
