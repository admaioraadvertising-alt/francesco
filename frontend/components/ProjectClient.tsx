"use client";

import { useCallback, useEffect, useState } from "react";
import AuthGuard from "@/components/AuthGuard";
import Header from "@/components/Header";
import ProgressStages from "@/components/ProgressStages";
import ReportTabs from "@/components/ReportTabs";
import ChatPanel from "@/components/ChatPanel";
import ApprovalBar from "@/components/ApprovalBar";
import { ApiError, getProject, getReport, getStatus, startResearch } from "@/lib/api";
import type { ProjectDetail, ResearchReport, ResearchStatusResponse } from "@/lib/types";

const ACTIVE_STATUSES = new Set(["running"]);

function ProjectContent({ projectId }: { projectId: string }) {
  const [project, setProject] = useState<ProjectDetail | null>(null);
  const [status, setStatus] = useState<ResearchStatusResponse | null>(null);
  const [report, setReport] = useState<ResearchReport | null>(null);
  const [error, setError] = useState<string | null>(null);

  const refreshReport = useCallback(() => {
    getReport(projectId)
      .then((r) => setReport(r.report))
      .catch(() => {
        /* no report yet — fine */
      });
  }, [projectId]);

  useEffect(() => {
    getProject(projectId)
      .then(setProject)
      .catch((err) => setError(err instanceof ApiError ? err.message : "Failed to load project."));
    refreshReport();
  }, [projectId, refreshReport]);

  useEffect(() => {
    let cancelled = false;
    let timer: ReturnType<typeof setTimeout>;

    async function poll() {
      try {
        const s = await getStatus(projectId);
        if (cancelled) return;
        setStatus(s);
        if (s.status === "completed") {
          refreshReport();
        }
        if (ACTIVE_STATUSES.has(s.status)) {
          timer = setTimeout(poll, 2500);
        }
      } catch (err) {
        if (!cancelled) setError(err instanceof ApiError ? err.message : "Failed to load status.");
      }
    }
    poll();
    return () => {
      cancelled = true;
      clearTimeout(timer);
    };
  }, [projectId, refreshReport]);

  async function retryResearch() {
    setError(null);
    try {
      const s = await startResearch(projectId);
      setStatus(s);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to start research.");
    }
  }

  if (error) {
    return (
      <div className="mx-auto max-w-3xl px-6 py-10">
        <p className="text-sm text-red-600">{error}</p>
      </div>
    );
  }

  const isResearching = status ? ACTIVE_STATUSES.has(status.status) : project?.status === "researching";
  const failed = status?.status === "failed" || project?.status === "failed";

  return (
    <div className="min-h-screen">
      <Header crumb={project?.company_name} />
      <main className="mx-auto max-w-7xl px-6 py-8">
        <h1 className="text-2xl font-semibold text-ink">{project?.company_name ?? "Loading…"}</h1>
        <p className="mt-1 text-sm text-muted">
          {[project?.industry, project?.location].filter(Boolean).join(" · ")}
        </p>

        {isResearching && (
          <div className="mt-8 max-w-xl">
            <ProgressStages currentStage={status?.current_stage ?? null} />
          </div>
        )}

        {failed && (
          <div className="card mt-8 max-w-xl border-red-200 p-6">
            <h2 className="text-sm font-semibold text-red-700">Research failed</h2>
            <p className="mt-2 text-sm text-ink">{status?.error_message ?? "An unknown error occurred."}</p>
            <button className="btn-primary mt-4" onClick={retryResearch}>
              Retry Research
            </button>
          </div>
        )}

        {!isResearching && !failed && report && (
          <div className="mt-8 grid grid-cols-1 gap-6 xl:grid-cols-[1fr_360px]">
            <div className="space-y-6">
              <ApprovalBar
                projectId={projectId}
                status={project?.status ?? report.status}
                onUpdated={(s) => setProject((p) => (p ? { ...p, status: s } : p))}
              />
              <ReportTabs report={report} />
            </div>
            <div className="h-[calc(100vh-220px)] xl:sticky xl:top-6">
              <ChatPanel projectId={projectId} onReportUpdated={refreshReport} />
            </div>
          </div>
        )}

        {!isResearching && !failed && !report && project && (
          <div className="card mt-8 max-w-xl p-6 text-center">
            <p className="text-sm text-muted">No research has been run for this project yet.</p>
            <button className="btn-primary mt-4" onClick={retryResearch}>
              Start Research
            </button>
          </div>
        )}
      </main>
    </div>
  );
}

export default function ProjectClient({ projectId }: { projectId: string }) {
  return (
    <AuthGuard>
      <ProjectContent projectId={projectId} />
    </AuthGuard>
  );
}
