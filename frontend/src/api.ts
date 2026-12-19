// src/api.ts — Cliente HTTP y tipos EXACTOS de los contratos de specs.md §5.
// Cualquier cambio de contrato debe reflejarse en specs.md y CHANGELOG.md.

export type AskStatus = "VERIFIED" | "PARTIAL_VALIDATE" | "UNCONFIRMED";

export type DocumentStatus =
  | "INDEXED"
  | "PARTIAL_OCR_NEEDED"
  | "OCR_REQUIRED"
  | "FAILED";

export type DatasheetStatus = "PUBLIC" | "LINKED" | "PENDING";

/** specs §5.2 / §5.4 — fila de catálogo (misma forma en /search y catalog_matches). */
export interface CatalogMatch {
  part_number: string;
  standard: string;
  category: string;
  manufacturers: string[];
  datasheet_status: DatasheetStatus;
  doc_id: string | null;
}

/** specs §5.4 — cita literal de un PDF indexado. */
export interface Citation {
  id: string;
  doc_id: string;
  doc_name: string;
  page: number;
  excerpt: string;
  source_url: string;
}

/** specs §5.4 — POST /ask. */
export interface AskResponse {
  query_id: string;
  status: AskStatus;
  answer_markdown: string;
  follow_up_questions: string[];
  catalog_matches: CatalogMatch[];
  citations: Citation[];
  /** R5: siempre string[], incluso vacío. */
  unconfirmed: string[];
}

/** specs §5.3 — POST /upload. */
export interface UploadResponse {
  doc_id: string;
  doc_name: string;
  status: DocumentStatus;
  pages_total: number;
  pages_indexed: number;
  tables_extracted: number;
  /** Enteros 1-based de páginas escaneadas (requieren OCR). */
  scanned_pages: number[];
  warning: string | null;
}

/** specs §5.2 — GET /search. */
export interface SearchResponse {
  query: string;
  total: number;
  results: CatalogMatch[];
}

/** specs §5.5 — elemento de GET /documents. */
export interface DocumentMeta {
  doc_id: string;
  doc_name: string;
  status: DocumentStatus;
  pages_total: number;
  pages_indexed: number;
  tables_extracted: number;
  scanned_pages: number[];
  warning: string | null;
  uploaded_at: string;
}

/** specs §5.5 — GET /documents. */
export interface DocumentsResponse {
  documents: DocumentMeta[];
}

/** specs §5.1 — GET /health. */
export interface HealthResponse {
  status: string;
  service: string;
  version: string;
  parts: number;
  documents: number;
}

export const API_BASE_URL: string = (
  (import.meta.env.VITE_API_URL as string | undefined) ?? "http://localhost:8000"
).replace(/\/+$/, "");

export class ApiError extends Error {
  readonly status: number | null;

  constructor(message: string, status: number | null = null) {
    super(message);
    this.name = "ApiError";
    this.status = status;
  }
}

async function request<T>(path: string, init?: RequestInit): Promise<T> {
  let res: Response;
  try {
    res = await fetch(`${API_BASE_URL}${path}`, init);
  } catch {
    throw new ApiError(
      `No se pudo conectar con el backend (${API_BASE_URL}). Comprueba que esté en marcha e inténtalo de nuevo.`,
    );
  }

  if (!res.ok) {
    let detail = `Error ${res.status} del servidor`;
    try {
      const body: unknown = await res.json();
      if (body && typeof body === "object" && "detail" in body) {
        const d = (body as { detail: unknown }).detail;
        if (typeof d === "string") {
          detail = d;
        } else if (Array.isArray(d)) {
          // FastAPI 422: lista de errores de validación.
          detail = d
            .map((item) =>
              item && typeof item === "object" && "msg" in item
                ? String((item as { msg: unknown }).msg)
                : String(item),
            )
            .join("; ");
        }
      }
    } catch {
      // Cuerpo no JSON: se mantiene el mensaje genérico.
    }
    throw new ApiError(detail, res.status);
  }

  return (await res.json()) as T;
}

/** GET /health */
export function health(): Promise<HealthResponse> {
  return request<HealthResponse>("/health");
}

/** GET /search?q=<texto>&limit=<n> (limit por defecto 10, máx. 50). */
export function search(q: string, limit = 10): Promise<SearchResponse> {
  const params = new URLSearchParams({ q, limit: String(limit) });
  return request<SearchResponse>(`/search?${params.toString()}`);
}

/** POST /upload — multipart/form-data, campo "file". */
export function upload(file: File): Promise<UploadResponse> {
  const form = new FormData();
  form.append("file", file);
  return request<UploadResponse>("/upload", { method: "POST", body: form });
}

/** POST /ask — JSON { query }. */
export function ask(query: string): Promise<AskResponse> {
  return request<AskResponse>("/ask", {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ query }),
  });
}

/** GET /documents — más reciente primero. */
export async function listDocuments(): Promise<DocumentMeta[]> {
  const data = await request<DocumentsResponse>("/documents");
  return data.documents;
}

/** URL absoluta del PDF inline; page es 1-based y añade #page=N. */
export function documentFileUrl(docId: string, page?: number): string {
  const fragment = page !== undefined ? `#page=${page}` : "";
  return `${API_BASE_URL}/documents/${docId}/file${fragment}`;
}

/** Prefija source_url (ruta relativa del backend) con la base URL. */
export function absoluteSourceUrl(sourceUrl: string): string {
  return /^https?:\/\//i.test(sourceUrl)
    ? sourceUrl
    : `${API_BASE_URL}${sourceUrl}`;
}