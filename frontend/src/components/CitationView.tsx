import { absoluteSourceUrl } from "../api";
import type { ActiveCitation } from "../types";

interface CitationViewProps {
  active: ActiveCitation;
  onClose: () => void;
}

export function CitationView({ active, onClose }: CitationViewProps) {
  const { citation, index } = active;
  return (
    <section
      aria-label="Cita activa"
      className="space-y-2 rounded-xl border border-sky-500/50 bg-sky-500/10 p-4"
    >
      <div className="flex items-start justify-between gap-2">
        <h3 className="text-sm font-semibold text-sky-300">
          Cita <span className="font-mono">[{index}]</span>
        </h3>
        <button
          type="button"
          onClick={onClose}
          aria-label="Cerrar cita activa"
          className="rounded p-1 text-slate-400 hover:bg-slate-800 hover:text-slate-200"
        >
          <svg
            className="h-4 w-4"
            viewBox="0 0 20 20"
            fill="currentColor"
            aria-hidden="true"
          >
            <path d="M6.28 5.22a.75.75 0 0 0-1.06 1.06L8.94 10l-3.72 3.72a.75.75 0 1 0 1.06 1.06L10 11.06l3.72 3.72a.75.75 0 1 0 1.06-1.06L11.06 10l3.72-3.72a.75.75 0 0 0-1.06-1.06L10 8.94 6.28 5.22Z" />
          </svg>
        </button>
      </div>

      <p className="break-all text-sm font-medium text-slate-100">
        {citation.doc_name}
      </p>
      <p className="text-xs text-slate-300">Página {citation.page}</p>

      <blockquote className="whitespace-pre-wrap rounded-md border-l-2 border-sky-400 bg-slate-900/70 p-3 font-mono text-xs leading-relaxed text-slate-200">
        {citation.excerpt}
      </blockquote>

      <a
        href={absoluteSourceUrl(citation.source_url)}
        target="_blank"
        rel="noreferrer"
        className="inline-flex items-center gap-1 text-sm font-medium text-sky-400 underline hover:text-sky-300"
      >
        Abrir PDF ↗
      </a>
    </section>
  );
}