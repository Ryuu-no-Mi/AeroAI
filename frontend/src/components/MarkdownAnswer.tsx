import { useMemo } from "react";
import ReactMarkdown, { type Components } from "react-markdown";
import type { Citation } from "../api";

interface MarkdownAnswerProps {
  markdown: string;
  citations: Citation[];
  /** Prefijo único del mensaje para identificar la cita activa. */
  keyPrefix: string;
  activeKey: string | null;
  onSelect: (citation: Citation, index: number) => void;
}

/**
 * Renderiza answer_markdown convirtiendo los marcadores [1], [2]… en
 * botones clicables que activan la cita en el panel derecho.
 * El marcador [n] apunta a citations[n-1] (specs §5.4).
 */
export function MarkdownAnswer({
  markdown,
  citations,
  keyPrefix,
  activeKey,
  onSelect,
}: MarkdownAnswerProps) {
  const processed = useMemo(
    () =>
      markdown.replace(/\[(\d+)\]/g, (match, digits: string) => {
        const n = Number(digits);
        return n >= 1 && n <= citations.length
          ? `[\\[${digits}\\]](#cite-${digits})`
          : match;
      }),
    [markdown, citations.length],
  );

  const components: Components = {
    a: ({ href, children }) => {
      if (href && href.startsWith("#cite-")) {
        const n = Number(href.slice("#cite-".length));
        const citation = citations[n - 1];
        if (!citation) return <span>{children}</span>;
        const key = `${keyPrefix}:${citation.id}`;
        const active = key === activeKey;
        return (
          <button
            type="button"
            onClick={() => onSelect(citation, n)}
            aria-label={`Ver cita ${n}: ${citation.doc_name}, página ${citation.page}`}
            aria-pressed={active}
            className={`mx-0.5 inline-flex items-center rounded px-1 align-baseline font-mono text-xs font-bold transition-colors ${
              active
                ? "bg-sky-500 text-white"
                : "bg-sky-500/15 text-sky-300 hover:bg-sky-500/30"
            }`}
          >
            [{n}]
          </button>
        );
      }
      return (
        <a
          href={href}
          target="_blank"
          rel="noreferrer"
          className="text-sky-400 underline hover:text-sky-300"
        >
          {children}
        </a>
      );
    },
    p: ({ children }) => (
      <p className="mb-2 text-sm leading-relaxed text-slate-200 last:mb-0">
        {children}
      </p>
    ),
    ul: ({ children }) => (
      <ul className="mb-2 list-disc space-y-1 pl-5 text-sm text-slate-200">
        {children}
      </ul>
    ),
    ol: ({ children }) => (
      <ol className="mb-2 list-decimal space-y-1 pl-5 text-sm text-slate-200">
        {children}
      </ol>
    ),
    li: ({ children }) => <li className="leading-relaxed">{children}</li>,
    strong: ({ children }) => (
      <strong className="font-semibold text-slate-100">{children}</strong>
    ),
    em: ({ children }) => <em className="italic">{children}</em>,
    h1: ({ children }) => (
      <h3 className="mb-2 mt-3 text-base font-bold text-slate-100">{children}</h3>
    ),
    h2: ({ children }) => (
      <h3 className="mb-2 mt-3 text-base font-bold text-slate-100">{children}</h3>
    ),
    h3: ({ children }) => (
      <h4 className="mb-1 mt-2 text-sm font-bold text-slate-100">{children}</h4>
    ),
    h4: ({ children }) => (
      <h4 className="mb-1 mt-2 text-sm font-semibold text-slate-100">
        {children}
      </h4>
    ),
    blockquote: ({ children }) => (
      <blockquote className="mb-2 border-l-2 border-slate-600 pl-3 text-sm italic text-slate-300">
        {children}
      </blockquote>
    ),
    code: ({ children }) => (
      <code className="rounded bg-slate-800 px-1 py-0.5 font-mono text-[0.85em] text-sky-300">
        {children}
      </code>
    ),
    pre: ({ children }) => (
      <pre className="mb-2 overflow-x-auto rounded-lg border border-slate-800 bg-slate-900 p-3 text-xs">
        {children}
      </pre>
    ),
    table: ({ children }) => (
      <div className="mb-2 overflow-x-auto">
        <table className="w-full border-collapse text-xs">{children}</table>
      </div>
    ),
    th: ({ children }) => (
      <th className="border border-slate-700 bg-slate-800 px-2 py-1 text-left font-semibold text-slate-200">
        {children}
      </th>
    ),
    td: ({ children }) => (
      <td className="border border-slate-800 px-2 py-1 text-slate-300">
        {children}
      </td>
    ),
    hr: () => <hr className="my-3 border-slate-800" />,
  };

  return (
    <div className="break-words">
      <ReactMarkdown components={components}>{processed}</ReactMarkdown>
    </div>
  );
}