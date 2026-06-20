/** API-related type definitions */

export interface ProviderInfo {
  name: string;
  display_name: string;
  models: string[];
  available: boolean;
  requires_api_key: boolean;
}

export interface ValidateKeyRequest {
  provider: string;
  api_key: string;
}

export interface ValidateKeyResponse {
  valid: boolean;
  message: string;
}

export interface Template {
  id: string;
  name: string;
  description: string | null;
  graph_json: Record<string, unknown>;
  category: string;
  author: string | null;
  is_builtin: boolean;
  download_count: number;
  created_at: string;
}

export interface KnowledgeBase {
  id: string;
  name: string;
  description: string | null;
  embedding_model: string;
  chunk_size: number;
  chunk_overlap: number;
  created_at: string;
  documents: KBDocuments[];
}

export interface KBDocuments {
  id: string;
  kb_id: string;
  filename: string;
  file_type: string;
  file_size: number | null;
  chunk_count: number;
  status: "processing" | "ready" | "error";
  created_at: string;
}

export interface HealthResponse {
  status: string;
  service: string;
}
