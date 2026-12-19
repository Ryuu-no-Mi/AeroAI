import { useState, type DragEvent } from "react";
import { Spinner } from "./Spinner";

interface UploadZoneProps {
  uploading: boolean;
  onFiles: (files: FileList | null) => void;
}

export function UploadZone({ uploading, onFiles }: UploadZoneProps) {
  const [dragging, setDragging] = useState(false);

  function handleDrop(e: DragEvent<HTMLDivElement>) {
    e.preventDefault();
    setDragging(false);
    if (!uploading) onFiles(e.dataTransfer.files);
  }

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={handleDrop}
      className={`rounded-xl border-2 border-dashed p-4 text-center transition-colors focus-within:border-sky-400 ${
        dragging
          ? "border-sky-400 bg-sky-500/10"
          : "border-slate-700 bg-slate-900/60"
      }`}
    >
      <input
        id="pdf-upload"
        type="file"
        accept=".pdf,application/pdf"
        className="sr-only"
        disabled={uploading}
        onChange={(e) => {
          onFiles(e.target.files);
          e.target.value = "";
        }}
      />
      <label
        htmlFor="pdf-upload"
        className={`block ${uploading ? "cursor-wait" : "cursor-pointer"}`}
      >
        <svg
          className="mx-auto mb-2 h-8 w-8 text-slate-500"
          viewBox="0 0 24 24"
          fill="none"
          stroke="currentColor"
          strokeWidth="1.5"
          aria-hidden="true"
        >
          <path
            strokeLinecap="round"
            strokeLinejoin="round"
            d="M19.5 14.25v-2.625a3.375 3.375 0 0 0-3.375-3.375h-1.5A1.125 1.125 0 0 1 13.5 7.125v-1.5a3.375 3.375 0 0 0-3.375-3.375H8.25m6.75 12-3-3m0 0-3 3m3-3v6m-1.5-15H5.625c-.621 0-1.125.504-1.125 1.125v17.25c0 .621.504 1.125 1.125 1.125h12.75c.621 0 1.125-.504 1.125-1.125V11.25a9 9 0 0 0-9-9Z"
          />
        </svg>
        <span className="block text-sm font-medium text-slate-200">
          Arrastra un PDF público aquí o haz clic para seleccionarlo
        </span>
        <span className="mt-1 block text-xs text-slate-500">
          Solo .pdf · máx. 20 MB · máx. 500 páginas
        </span>
      </label>
      {uploading && (
        <p className="mt-2 flex items-center justify-center gap-2 text-sm text-sky-300">
          <Spinner label="Subiendo e indexando PDF" />
          Subiendo e indexando…
        </p>
      )}
    </div>
  );
}