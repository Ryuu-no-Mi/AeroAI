import type { AskResponse, Citation } from "../api";
import type { ActiveCitation } from "../types";
import { AskStatusBadge } from "./Badges";
import { CatalogCard } from "./CatalogCard";
import { MarkdownAnswer } from "./MarkdownAnswer";

interface AssistantMessageProps {
  messageKey: string;
  response: AskResponse;
  activeCitationKey: string | null;
  onCitationSelect: (active: ActiveCitation) => void;
  onFollowUp: (question: string) => void;
}

export function AssistantMessage({
  messageKey,
  response,
  activeCitationKey,
  onCitationSelect,
  onFollowUp,
}: AssistantMessageProps) {
  function selectCitation(citation: Citation, index: number) {
    onCitationSelect({
      key: `${messageKey}:${citation.id}`,
      index,
      citation,
    });
  }

  return (
    <article className="space-y-3 rounded-xl border border-slate-800 bg-slate-900 p-4">
      <AskStatusBadge status={response.status} />

      <MarkdownAnswer
        markdown={response.answer_markdown}
        citations={response.citations}
        keyPrefix={messageKey}
        activeKey={activeCitationKey}
        onSelect={selectCitation}
      />

      {response.citations.length > 0 && (
        <div className="flex flex-wrap gap-1.5" aria-label="Fuentes citadas">
          {response.citations.map((citation, i) => {
            const key = `${messageKey}:${citation.id}`;
            const active = key === activeCitationKey;
            return (
              <button
                key={citation.id}
                type="button"
                onClick={() => selectCitation(citation, i + 1)}
                aria-pressed={active}
                aria-label={`Ver cita ${i + 1}: ${citation.doc_name}, página ${citation.page}`}
                className={`max-w-full truncate rounded-full border px-2.5 py-1 text-xs transition-colors ${
                  active
                    ? "border-sky-400 bg-sky-500/20 text-sky-200"
                    : "border-slate-700 bg-slate-800 text-slate-300 hover:border-sky-500/50 hover:text-sky-300"
                }`}
              >
                <span className="font-mono font-bold">[{i + 1}]</span>{" "}
                {citation.doc_name} · pág. {citation.page}
              </button>
            );
          })}
        </div>
      )}

      {response.unconfirmed.length > 0 && (
        <div className="rounded-lg border border-red-500/40 bg-red-500/10 p-3">
          <h3 className="text-sm font-semibold text-red-300">No confirmado</h3>
          <ul className="mt-1 list-disc space-y-1 pl-5 text-sm text-red-200/90">
            {response.unconfirmed.map((item, i) => (
              <li key={i}>{item}</li>
            ))}
          </ul>
        </div>
      )}

      {response.follow_up_questions.length > 0 && (
        <div>
          <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">
            Preguntas de seguimiento
          </h3>
          <div className="flex flex-wrap gap-1.5">
            {response.follow_up_questions.map((question, i) => (
              <button
                key={i}
                type="button"
                onClick={() => onFollowUp(question)}
                className="rounded-full border border-slate-700 bg-slate-800 px-3 py-1 text-left text-xs text-slate-300 transition-colors hover:border-sky-500/50 hover:text-sky-300"
              >
                {question}
              </button>
            ))}
          </div>
        </div>
      )}

      {response.catalog_matches.length > 0 && (
        <div>
          <h3 className="mb-1.5 text-xs font-semibold uppercase tracking-wide text-slate-400">
            Coincidencias de catálogo
          </h3>
          <div className="grid gap-2 sm:grid-cols-2">
            {response.catalog_matches.map((match) => (
              <CatalogCard key={match.part_number} match={match} />
            ))}
          </div>
        </div>
      )}
    </article>
  );
}