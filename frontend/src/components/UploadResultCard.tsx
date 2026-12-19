import type { UploadResponse } from "../api";
import { DocStatusBadge } from "./Badges";

interface UploadResultCardProps {
  result: UploadResponse;
}

export function UploadResultCard({ result }: UploadResultCardProps) {
  return (
    <div
      role="status"
      className="space-y-2 rounded-lg border border-slate-700 bg-slate-800/60 p-3"
    >
      <div className="flex flex-wrap items-center justify-between gap-2">
        <p className="min-w-0 truncate text-sm font-medium text-slate-100">
          {result.doc_name}
        </p>
        <DocStatusBadge status={result.status} />
      </div>

      <dl className="flex flex-wrap gap-x-4 gap-y-1 text-xs text-slate-400">
        <div className="flex gap-1">
          <dt>Páginas indexadas:</dt>
          <dd className="font-semibold text-slate-200">
            {result.pages_indexed}/{result.pages_total}
          </dd>
        </div>
        <div className="flex gap-1">
          <dt>Tablas extraídas:</dt>
          <dd className="font-semibold text-slate-200">
            {result.tables_extracted}
          </dd>
        </div>
      </dl>

      {result.scanned_pages.length > 0 && (
        <div className="rounded-md border border-orange-500/40 bg-orange-500/10 p-2 text-xs text-orange-300">
          <p className="font-semibold">
            Páginas escaneadas — requiere OCR: {result.scanned_pages.join(", ")}
          </p>
          <p className="mt-0.5 text-orange-200/80">
            No se simuló su lectura; no se citará texto de esas páginas.
          </p>
        </div>
      )}

      {result.warning && (
        <p className="text-xs text-amber-300">{result.warning}</p>
      )}
    </div>
  );
}