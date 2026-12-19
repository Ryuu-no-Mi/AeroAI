import { useState, type FormEvent } from "react";
import { search, type SearchResponse } from "../api";
import { categoryLabel } from "../labels";
import { DatasheetBadge } from "./Badges";
import { Spinner } from "./Spinner";

export type BackendState = "checking" | "ok" | "down";

interface HeaderProps {
  backend: BackendState;
}

const BACKEND_DOT: Record<BackendState, { dot: string; label: string }> = {
  checking: { dot: "bg-slate-500", label: "Comprobando conexión con el backend" },
  ok: { dot: "bg-emerald-400", label: "Backend conectado" },
  down: { dot: "bg-red-400", label: "Backend no disponible" },
};

export function Header({ backend }: HeaderProps) {
  const [query, setQuery] = useState("");
  const [searching, setSearching] = useState(false);
  const [result, setResult] = useState<SearchResponse | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [open, setOpen] = useState(false);

  async function handleSearch(e: FormEvent) {
    e.preventDefault();
    const q = query.trim();
    if (!q || searching) return;
    setSearching(true);
    setError(null);
    setOpen(true);
    try {
      const res = await search(q);
      setResult(res);
    } catch (err) {
      setResult(null);
      setError(err instanceof Error ? err.message : "Error de búsqueda");
    } finally {
      setSearching(false);
    }
  }

  const dot = BACKEND_DOT[backend];

  return (
    <header className="sticky top-0 z-40 shrink-0 border-b border-slate-800 bg-slate-950/95 backdrop-blur">
      <div className="mx-auto flex w-full max-w-7xl flex-wrap items-center gap-x-6 gap-y-2 px-4 py-3">
        <div className="flex items-center gap-2.5">
          <div
            aria-hidden="true"
            className="flex h-8 w-8 items-center justify-center rounded-md border border-sky-500/40 bg-sky-500/15 text-sm font-bold text-sky-400"
          >
            A
          </div>
          <h1 className="text-lg font-bold tracking-tight text-slate-100">
            AeroAI
          </h1>
          <span className="hidden text-xs text-slate-400 md:inline">
            Referencias aeronáuticas verificables
          </span>
          <span
            className="ml-1 inline-flex items-center"
            title={dot.label}
            aria-label={dot.label}
            role="img"
          >
            <span className={`h-2.5 w-2.5 rounded-full ${dot.dot}`} />
          </span>
        </div>

        <form
          role="search"
          onSubmit={handleSearch}
          className="relative ml-auto flex w-full items-center gap-2 sm:w-96"
        >
          <label htmlFor="pn-search" className="sr-only">
            Buscar part number, norma o categoría
          </label>
          <input
            id="pn-search"
            type="search"
            value={query}
            onChange={(e) => setQuery(e.target.value)}
            onKeyDown={(e) => {
              if (e.key === "Escape") setOpen(false);
            }}
            placeholder="Buscar PN, norma o categoría…"
            autoComplete="off"
            className="w-full rounded-md border border-slate-700 bg-slate-900 px-3 py-1.5 text-sm text-slate-100 placeholder:text-slate-500"
          />
          <button
            type="submit"
            disabled={searching || query.trim().length === 0}
            aria-label="Buscar PN"
            className="inline-flex shrink-0 items-center gap-2 rounded-md bg-sky-600 px-3 py-1.5 text-sm font-semibold text-white transition-colors hover:bg-sky-500 disabled:cursor-not-allowed disabled:opacity-50"
          >
            {searching ? <Spinner label="Buscando" /> : "Buscar"}
          </button>

          {open && (
            <div className="absolute right-0 top-full z-50 mt-2 max-h-96 w-full overflow-y-auto rounded-lg border border-slate-700 bg-slate-900 p-3 shadow-xl sm:w-[28rem]">
              <div className="mb-2 flex items-center justify-between gap-2">
                <p className="text-xs font-semibold uppercase tracking-wide text-slate-400">
                  {result
                    ? `Resultados (${result.total})`
                    : searching
                      ? "Buscando…"
                      : "Búsqueda"}
                </p>
                <button
                  type="button"
                  onClick={() => setOpen(false)}
                  aria-label="Cerrar resultados de búsqueda"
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

              {error && (
                <p role="alert" className="text-sm text-red-300">
                  {error}
                </p>
              )}

              {result && result.results.length === 0 && !error && (
                <p className="text-sm text-slate-400">
                  Sin resultados para «{result.query}».
                </p>
              )}

              {result && result.results.length > 0 && (
                <ul className="divide-y divide-slate-800">
                  {result.results.map((item) => (
                    <li key={item.part_number} className="space-y-1 py-2">
                      <div className="flex flex-wrap items-center gap-2">
                        <span className="font-mono text-sm font-semibold text-sky-300">
                          {item.part_number}
                        </span>
                        <span className="rounded border border-slate-700 bg-slate-800 px-1.5 py-0.5 text-[11px] text-slate-300">
                          {item.standard}
                        </span>
                        <DatasheetBadge status={item.datasheet_status} />
                      </div>
                      <p className="text-xs text-slate-400">
                        {categoryLabel(item.category)} ·{" "}
                        {item.manufacturers.join(" · ")}
                      </p>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          )}
        </form>
      </div>

      {/* R1 — aviso obligatorio, siempre visible, texto exacto de specs.md */}
      <p
        role="note"
        className="border-t border-amber-500/30 bg-amber-500/10 px-4 py-1.5 text-center text-xs font-medium text-amber-300 sm:text-sm"
      >
        Solo documentación pública. No subir planos ni datos de cliente.
      </p>
    </header>
  );
}