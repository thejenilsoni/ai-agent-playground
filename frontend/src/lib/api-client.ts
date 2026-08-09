/** Typed API client for the AI Agent Playground backend */

import type { Agent, AgentCreate, AgentUpdate } from "@/types/agent";
import type { Run, RunCreate } from "@/types/run";
import type { ProviderInfo, Template, KnowledgeBase, ValidateKeyRequest, ValidateKeyResponse } from "@/types/api";

const API_URL = process.env.NEXT_PUBLIC_API_URL || "http://localhost:8000";

export class ApiError extends Error {
  constructor(
    public status: number,
    message: string,
  ) {
    super(message);
    this.name = "ApiError";
  }
}

async function request<T>(path: string, options?: RequestInit): Promise<T> {
  const url = `${API_URL}${path}`;
  const response = await fetch(url, {
    ...options,
    headers: {
      "Content-Type": "application/json",
      ...options?.headers,
    },
  });

  if (!response.ok) {
    const error = await response.json().catch(() => ({ detail: "Unknown error" }));
    throw new ApiError(response.status, error.detail || "Request failed");
  }

  // Handle 204 No Content
  if (response.status === 204) {
    return undefined as T;
  }

  return response.json();
}

// ===== Agents =====
export const agentsApi = {
  list: () => request<Agent[]>("/api/agents"),

  get: (id: string) => request<Agent>(`/api/agents/${id}`),

  create: (data: AgentCreate) =>
    request<Agent>("/api/agents", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  update: (id: string, data: AgentUpdate) =>
    request<Agent>(`/api/agents/${id}`, {
      method: "PUT",
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    request<void>(`/api/agents/${id}`, {
      method: "DELETE",
    }),

  duplicate: (id: string) =>
    request<Agent>(`/api/agents/${id}/duplicate`, {
      method: "POST",
    }),
};

// ===== Runs =====
export const runsApi = {
  list: (agentId?: string) => {
    const params = agentId ? `?agent_id=${agentId}` : "";
    return request<Run[]>(`/api/runs${params}`);
  },

  get: (id: string) => request<Run>(`/api/runs/${id}`),

  create: (data: RunCreate) =>
    request<Run>("/api/runs", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  getTrace: (id: string) => request<Record<string, unknown>[]>(`/api/runs/${id}/trace`),
};

// ===== Templates =====
export const templatesApi = {
  list: (category?: string) => {
    const params = category ? `?category=${category}` : "";
    return request<Template[]>(`/api/templates${params}`);
  },

  get: (id: string) => request<Template>(`/api/templates/${id}`),

  create: (data: { name: string; description?: string; graph_json: Record<string, unknown>; category?: string; author?: string }) =>
    request<Template>("/api/templates", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  import: (id: string) =>
    request<Agent>(`/api/templates/${id}/import`, {
      method: "POST",
    }),

  delete: (id: string) =>
    request<void>(`/api/templates/${id}`, {
      method: "DELETE",
    }),
};

// ===== Knowledge Bases =====
export const knowledgeBasesApi = {
  list: () => request<KnowledgeBase[]>("/api/knowledge-bases"),

  get: (id: string) => request<KnowledgeBase>(`/api/knowledge-bases/${id}`),

  create: (data: { name: string; description?: string; embedding_model?: string; chunk_size?: number; chunk_overlap?: number }) =>
    request<KnowledgeBase>("/api/knowledge-bases", {
      method: "POST",
      body: JSON.stringify(data),
    }),

  delete: (id: string) =>
    request<void>(`/api/knowledge-bases/${id}`, {
      method: "DELETE",
    }),

  uploadDocument: async (kbId: string, file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    const response = await fetch(`${API_URL}/api/knowledge-bases/${kbId}/documents`, {
      method: "POST",
      body: formData,
    });
    if (!response.ok) {
      const error = await response.json().catch(() => ({ detail: "Upload failed" }));
      throw new ApiError(response.status, error.detail || "Upload failed");
    }
    return response.json();
  },

  deleteDocument: (kbId: string, docId: string) =>
    request<void>(`/api/knowledge-bases/${kbId}/documents/${docId}`, {
      method: "DELETE",
    }),
};

// ===== Providers =====
export const providersApi = {
  list: () => request<ProviderInfo[]>("/api/providers"),

  validateKey: (data: ValidateKeyRequest) =>
    request<ValidateKeyResponse>("/api/providers/validate", {
      method: "POST",
      body: JSON.stringify(data),
    }),
};

// ===== Health =====
export const healthApi = {
  check: () => request<{ status: string; service: string }>("/api/health"),
};
