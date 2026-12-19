import { documentFileUrl, type DocumentMeta } from "../api";
import { formatUploadedAt } from "../labels";
import { DocStatusBadge } from "./Badges";
import { Spinner } from "./Spinner";

interface DocumentListProps {
  documents: DocumentMeta[];
  loading: boolean;
  error: string | null;
  onRefresh: () => void;
}

export function DocumentList({
  documents,
  loading,
  error,
  onRefresh,
}: DocumentListProps) {
  return (
    <div>
      <div className="mb-2 flex items-center justify-between gap-2">
        <h3 className="text-xs font-semibold uppercase tracking-wide text-slate-400">
          Documentos indexados
        </h3>
        <button
          type="button"
          onClick={onRefresh}
          disabled={loading}
          aria-label="Actualizar lista de documentos"
          className="inline-flex items-center gap-1.5 rounded-md border border-slate-700 bg-slate-800 px-2 py-1 text-xs text-slate-300 transition-colors hover:border-sky-500/50 hover:text-sky-300 disabled:cursor-not-allowed disabled:opacity-50"
        >
          {loading ? <Spinner label="Actualizando documentos" /> : null}
          Actualizar
        </button>
      </div>

      {error && (
        <p role="alert" className="mb-2 text-sm text-red-300">
          {error}
        </p>
      )}

      {!loading && !error && documents.length === 0 && (
        <p className="rounded-lg border border-slate-800 bg-slate-900/60 p-3 text-sm text-slate-400">
          Aún no hay documentos. Sube un PDF público para obtener citas
          verificables.
        </p>
      )}

      {documents.length > 0 && (
        <ul className="space-y-2">
          {documents.map((doc) => (
            <li
              key={doc.doc_id}
              className="space-y-1 rounded-lg border border-slate-800 bg-slate-900 p-3"
            >
              <div className="flex flex-wrap items-center justify-between gap-2">
                <p
                  className="min-w-0 truncate text-sm font-medium text-slate-100"
                  title={doc.doc_name}
                >
                  {doc.doc_name}
                </p>
                <DocStatusBadge status={doc.status} />
              </div>
              <p className="text-xs text-slate-400">
                Páginas indexadas {doc.pages_indexed}/{doc.pages_total} · Tablas{" "}
                {doc.tables_extracted}
              </p>
              {doc.scanned_pages.length > 0 && (
                <p className="text-xs font-medium text-orange-300">
                  Requiere OCR: páginas {doc.scanned_pages.join(", ")}
                </p>
              )}
              {doc.warning && (
                <p className="text-xs text-amber-300">{doc.warning}</p>
              )}
              <div className="flex flex-wrap items-center justify-between gap-2 pt-0.5">
                <span className="text-[11px] text-slate-500">
                  {formatUploadedAt(doc.uploaded_at)}
                </span>
                <a
                  href={documentFileUrl(doc.doc_id)}
                  target="_blank"
                  rel="noreferrer"
                  className="text-xs font-medium text-sky-400 underline hover:text-sky-300"
                >
                  Abrir PDF ↗
                </a>
              </div>
            </li>
          ))}
        </ul>
      )}
    </div>
  );
}