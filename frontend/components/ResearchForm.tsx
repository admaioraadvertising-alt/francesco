"use client";

import { useState } from "react";
import { useRouter } from "next/navigation";
import { ApiError, createProject, startResearch, uploadFile } from "@/lib/api";
import type { NewProjectInput } from "@/lib/types";

const FIELDS: Array<{
  name: keyof NewProjectInput;
  label: string;
  type: "text" | "textarea";
  required?: boolean;
  placeholder?: string;
}> = [
  { name: "company_name", label: "Company Name", type: "text", required: true, placeholder: "Harbour Help" },
  { name: "website", label: "Website", type: "text", placeholder: "harbourhelp.com.au" },
  { name: "industry", label: "Industry", type: "text", placeholder: "In-home aged care" },
  { name: "location", label: "Location", type: "text", placeholder: "Sydney, Australia" },
  { name: "services", label: "Services", type: "textarea", placeholder: "Respite care, personal care, companionship…" },
  {
    name: "target_audience",
    label: "Target Audience",
    type: "textarea",
    placeholder: "Adult children arranging care for elderly parents",
  },
  {
    name: "business_goal",
    label: "Main Business Goal",
    type: "textarea",
    placeholder: "Generate more qualified leads for respite care",
  },
  { name: "notes", label: "Notes (optional)", type: "textarea", placeholder: "Anything else useful for the research…" },
];

export default function ResearchForm() {
  const router = useRouter();
  const [values, setValues] = useState<NewProjectInput>({ company_name: "" });
  const [files, setFiles] = useState<File[]>([]);
  const [error, setError] = useState<string | null>(null);
  const [submitting, setSubmitting] = useState(false);

  function update(name: keyof NewProjectInput, value: string) {
    setValues((prev) => ({ ...prev, [name]: value }));
  }

  async function onSubmit(e: React.FormEvent) {
    e.preventDefault();
    setError(null);
    if (!values.company_name.trim()) {
      setError("Company name is required.");
      return;
    }
    setSubmitting(true);
    try {
      const cleaned = Object.fromEntries(
        Object.entries(values).filter(([, v]) => typeof v === "string" && v.trim() !== "")
      ) as NewProjectInput;

      const project = await createProject(cleaned);

      for (const file of files) {
        // eslint-disable-next-line no-await-in-loop
        await uploadFile(project.id, file);
      }

      await startResearch(project.id);
      router.push(`/projects/${project.id}`);
    } catch (err) {
      setError(err instanceof ApiError ? err.message : "Failed to start research.");
      setSubmitting(false);
    }
  }

  return (
    <form onSubmit={onSubmit} className="card space-y-5 p-8">
      {FIELDS.map((field) => (
        <div key={field.name}>
          <label className="label">
            {field.label}
            {field.required && <span className="text-red-500"> *</span>}
          </label>
          {field.type === "textarea" ? (
            <textarea
              className="input min-h-[80px]"
              placeholder={field.placeholder}
              value={values[field.name] ?? ""}
              onChange={(e) => update(field.name, e.target.value)}
            />
          ) : (
            <input
              className="input"
              placeholder={field.placeholder}
              required={field.required}
              value={values[field.name] ?? ""}
              onChange={(e) => update(field.name, e.target.value)}
            />
          )}
        </div>
      ))}

      <div>
        <label className="label">Upload files (optional)</label>
        <input
          type="file"
          multiple
          accept=".pdf,.docx,.txt,.md"
          className="input file:mr-3 file:rounded-md file:border-0 file:bg-brand-50 file:px-3 file:py-1.5 file:text-sm file:text-brand-700"
          onChange={(e) => setFiles(Array.from(e.target.files ?? []))}
        />
        <p className="mt-1 text-xs text-muted">PDF, DOCX, TXT or Markdown. Used as extra research context.</p>
        {files.length > 0 && (
          <ul className="mt-2 text-xs text-muted">
            {files.map((f) => (
              <li key={f.name}>{f.name}</li>
            ))}
          </ul>
        )}
      </div>

      {error && <p className="text-sm text-red-600">{error}</p>}

      <button type="submit" disabled={submitting} className="btn-primary w-full">
        {submitting ? "Starting…" : "Start Research"}
      </button>
    </form>
  );
}
