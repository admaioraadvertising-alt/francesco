import AuthGuard from "@/components/AuthGuard";
import Header from "@/components/Header";
import ResearchForm from "@/components/ResearchForm";

export default function NewProjectPage() {
  return (
    <AuthGuard>
      <div className="min-h-screen">
        <Header crumb="New Research Project" />
        <main className="mx-auto max-w-2xl px-6 py-10">
          <h1 className="text-2xl font-semibold text-ink">New Research Project</h1>
          <p className="mt-1 text-sm text-muted">
            Tell AMA Researcher about the business. It will research the company, competitors,
            audience, market and marketing opportunities, then produce a structured report.
          </p>
          <div className="mt-6">
            <ResearchForm />
          </div>
        </main>
      </div>
    </AuthGuard>
  );
}
