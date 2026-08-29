import type {
  ChatHistoryItem,
  NewProjectInput,
  ProjectDetail,
  ProjectSummary,
  ReportResponse,
  ResearchStatusResponse,
  UploadedFileSummary,
} from "./types";

const API_BASE_URL = process.env.NEXT_PUBLIC_API_BASE_URL || "http://localhost:8000/api";
const TOKEN_KEY = "ama_researcher_token";

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.status = status;
  }
}

export function getToken(): string | null {
  if (typeof window === "undefined") return null;
  return window.localStorage.getItem(TOKEN_KEY);
}

export function setToken(token: string): void {
  window.localStorage.setItem(TOKEN_KEY, token);
}

export function clearToken(): void {
  window.localStorage.removeItem(TOKEN_KEY);
}

async function request<T>(
  path: string,
  options: RequestInit & { json?: unknown } = {}
): Promise<T> {
  const { json, headers, ...rest } = options;
  const token = getToken();

  const finalHeaders: Record<string, string> = {
    ...(headers as Record<string, string>),
  };
  if (token) finalHeaders["Authorization"] = `Bearer ${token}`;
  let body = options.body;
  if (json !== undefined) {
    finalHeaders["Content-Type"] = "application/json";
    body = JSON.stringify(json);
  }

  const res = await fetch(`${API_BASE_URL}${path}`, { ...rest, headers: finalHeaders, body });

  if (!res.ok) {
    let detail = res.statusText;
    try {
      const errBody = await res.json();
      if (errBody.detail) {
        detail = typeof errBody.detail === "string" ? errBody.detail : JSON.stringify(errBody.detail);
      }
    } catch {
      // ignore — keep statusText
    }
    throw new ApiError(detail, res.status);
  }

  if (res.status === 204) return undefined as T;
  return (await res.json()) as T;
}

// --- Auth ---

export async function register(email: string, password: string, fullName?: string) {
  return request<{ access_token: string }>("/auth/register", {
    method: "POST",
    json: { email, password, full_name: fullName },
  });
}

export async function login(email: string, password: string) {
  return request<{ access_token: string }>("/auth/login", {
    method: "POST",
    json: { email, password },
  });
}

export async function me() {
  return request<{ id: string; email: string; full_name: string | null }>("/auth/me");
}

// --- Projects ---

export async function listProjects() {
  return request<ProjectSummary[]>("/projects");
}

export async function createProject(input: NewProjectInput) {
  return request<ProjectDetail>("/projects", { method: "POST", json: input });
}

export async function getProject(id: string) {
  return request<ProjectDetail>(`/projects/${id}`);
}

export async function startResearch(id: string) {
  return request<ResearchStatusResponse>(`/projects/${id}/start-research`, { method: "POST" });
}

export async function getStatus(id: string) {
  return request<ResearchStatusResponse>(`/projects/${id}/status`);
}

export async function getReport(id: string) {
  return request<ReportResponse>(`/projects/${id}/report`);
}

export async function submitApproval(id: string, action: "approve" | "request_more_research") {
  return request<ProjectDetail>(`/projects/${id}/approval`, { method: "POST", json: { action } });
}

// --- Files ---

export async function listFiles(projectId: string) {
  return request<UploadedFileSummary[]>(`/projects/${projectId}/files`);
}

export async function uploadFile(projectId: string, file: File) {
  const formData = new FormData();
  formData.append("file", file);
  return request<UploadedFileSummary>(`/projects/${projectId}/files`, {
    method: "POST",
    body: formData,
  });
}

export async function deleteFile(projectId: string, fileId: string) {
  return request<void>(`/projects/${projectId}/files/${fileId}`, { method: "DELETE" });
}

// --- Chat ---

export async function getChatHistory(projectId: string) {
  return request<ChatHistoryItem[]>(`/projects/${projectId}/chat`);
}

export async function postChatMessage(projectId: string, message: string) {
  return request<{ reply: string; report_updated: boolean }>(`/projects/${projectId}/chat`, {
    method: "POST",
    json: { message },
  });
}
