import { useEffect, useRef, useState, type FormEvent } from "react";
import type { ActiveCitation, ChatMessage } from "../types";
import { AssistantMessage } from "./AssistantMessage";
import { Spinner } from "./Spinner";

const EXAMPLE_CHIPS = [
  "D38999/26WB35PN",
  "MIL-DTL-38999",
  "quiero un conector circular de 100 pines",
  "M22759/16-22-9",
];

interface ChatPanelProps {
  messages: ChatMessage[];
  asking: boolean;
  onSend: (query: string) => void;
  onCitationSelect: (active: ActiveCitation) => void;
  activeCitationKey: string | null;
}

export function ChatPanel({
  messages,
  asking,
  onSend,
  onCitationSelect,
  activeCitationKey,
}: ChatPanelProps) {
  const [input, setInput] = useState("");
  const inputRef = useRef<HTMLInputElement>(null);
  const bottomRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    bottomRef.current?.scrollIntoView({ block: "nearest" });
  }, [messages]);

  function fillInput(text: string) {
    setInput(text);
    inputRef.current?.focus();
  }

  function handleSubmit(e: FormEvent) {
    e.preventDefault();
    const query = input.trim();
    if (!query || asking) return;
    onSend(query);
    setInput("");
  }

  return (
    <section
      aria-label="Chat técnico"
      className="flex flex-col lg:min-h-0 lg:overflow-hidden"
    >
      <div className="flex-1 space-y-4 px-4 py-4 lg:min-h-0 lg:overflow-y-auto">
        <div>
          <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-400">
            Chat técnico
          </h2>
          <p className="mt-1 text-xs text-slate-500">
            Consultas extractivas sobre catálogo público y PDFs indexados. Las
            citas [n] abren la fuente en el panel derecho.
          </p>
        </div>

        <div className="flex flex-wrap gap-1.5" aria-label="Consultas de ejemplo">
          {EXAMPLE_CHIPS.map((example) => (
            <button
              key={example}
              type="button"
              onClick={() => fillInput(example)}
              className="rounded-full border border-sky-500/30 bg-sky-500/10 px-3 py-1 text-xs text-sky-300 transition-colors hover:bg-sky-500/20"
            >
              {example}
            </button>
          ))}
        </div>

        {messages.length === 0 && (
          <div className="rounded-xl border border-slate-800 bg-slate-900/60 p-4 text-sm text-slate-400">
            Pregunta por un part number, una norma o una necesidad técnica
            (p. ej. un conector circular). Las respuestas indican su nivel de
            verificación y citan documentos públicos indexados.
          </div>
        )}

        {messages.map((message) => {
          if (message.role === "user") {
            return (
              <div key={message.id} className="flex justify-end">
                <p className="max-w-[85%] rounded-2xl rounded-br-sm bg-sky-600 px-4 py-2 text-sm text-white">
                  <span className="sr-only">Tú: </span>
                  {message.text}
                </p>
              </div>
            );
          }

          if (message.loading) {
            return (
              <div
                key={message.id}
                className="flex items-center gap-2 rounded-xl border border-slate-800 bg-slate-900 p-4 text-sm text-slate-400"
              >
                <Spinner label="Consultando catálogo y documentos" />
                Consultando catálogo y documentos…
              </div>
            );
          }

          if (message.error) {
            return (
              <div
                key={message.id}
                role="alert"
                className="rounded-xl border border-red-500/40 bg-red-500/10 p-4 text-sm text-red-300"
              >
                {message.error}
              </div>
            );
          }

          if (message.response) {
            return (
              <AssistantMessage
                key={message.id}
                messageKey={message.id}
                response={message.response}
                activeCitationKey={activeCitationKey}
                onCitationSelect={onCitationSelect}
                onFollowUp={fillInput}
              />
            );
          }

          return null;
        })}

        <div ref={bottomRef} aria-hidden="true" />
      </div>

      <form
        onSubmit={handleSubmit}
        className="shrink-0 border-t border-slate-800 bg-slate-900/80 p-3"
      >
        <label htmlFor="chat-input" className="sr-only">
          Consulta técnica
        </label>
        <div className="flex items-center gap-2">
          <input
            id="chat-input"
            ref={inputRef}
            type="text"
            value={input}
            onChange={(e) => setInput(e.target.value)}
            placeholder="Escribe un PN, norma o consulta técnica…"
            autoComplete="off"
            disabled={asking}
            className="w-full rounded-md border border-slate-700 bg-slate-950 px-3 py-2 text-sm text-slate-100 placeholder:text-slate-500 disabled:opacity-60"
          />
          <button
            type="submit"
            disabled={asking || input.trim().length === 0}
            aria-label="Enviar consulta"
            className="inline-flex shrink-0 items-center gap-2 rounded-md bg-sky-600 px-4 py-2 text-sm font-semibold text-white transition-colors hover:bg-sky-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {asking ? <Spinner label="Enviando consulta" /> : "Enviar"}
          </button>
        </div>
      </form>
    </section>
  );
}