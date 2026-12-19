import { documentFileUrl, type CatalogMatch } from "../api";
import { categoryLabel } from "../labels";
import { DatasheetBadge } from "./Badges";

interface CatalogCardProps {
  match: CatalogMatch;
}

export function CatalogCard({ match }: CatalogCardProps) {
  return (
    <article className="space-y-1.5 rounded-lg border border-slate-700 bg-slate-800/60 p-3">
      <div className="flex flex-wrap items-center justify-between gap-2">
        <span className="font-mono text-sm font-semibold text-sky-300">
          {match.part_number}
        </span>
        <DatasheetBadge status={match.datasheet_status} />
      </div>
      <p className="text-xs text-slate-300">
        <span className="rounded border border-slate-700 bg-slate-900 px-1.5 py-0.5 text-[11px]">
          {match.standard}
        </span>{" "}
        <span className="text-slate-400">{categoryLabel(match.category)}</span>
      </p>
      <p className="text-xs text-slate-400">{match.manufacturers.join(" · ")}</p>
      {match.doc_id && (
        <a
          href={documentFileUrl(match.doc_id)}
          target="_blank"
          rel="noreferrer"
          className="inline-block text-xs font-medium text-sky-400 underline hover:text-sky-300"
        >
          Abrir PDF indexado ↗
        </a>
      )}
    </article>
  );
}