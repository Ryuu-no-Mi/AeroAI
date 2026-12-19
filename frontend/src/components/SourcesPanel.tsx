import { useEffect, useRef, useState } from "react";
import { upload, type DocumentMeta, type UploadResponse } from "../api";
import type { ActiveCitation } from "../types";
import { CitationView } from "./CitationView";
import { DocumentList } from "./DocumentList";
import { UploadResultCard } from "./UploadResultCard";
import { UploadZone } from "./UploadZone";

interface SourcesPanelProps {
  documents: DocumentMeta[];
  docsLoading: boolean;
  docsError: string | null;
  onRefreshDocuments: () => void;
  onUploaded: () => void;
  activeCitation: ActiveCitation | null;
  onCloseCitation: () => void;
}

export function SourcesPanel({
  documents,
  docsLoading,
  docsError,
  onRefreshDocuments,
  onUploaded,
  activeCitation,
  onCloseCitation,
}: SourcesPanelProps) {
  const [uploading, setUploading] = useState(false);
  const [uploadResult, setUploadResult] = useState<UploadResponse | null>(null);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const citationRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (activeCitation) {
      citationRef.current?.scrollIntoView({
        behavior: "smooth",
        block: "nearest",
      });
    }
  }, [activeCitation]);

  async function handleFiles(files: FileList | null) {
    const file = files?.[0];
    if (!file || uploading) return;
    setUploading(true);
    setUploadError(null);
    setUploadResult(null);
    try {
      const result = await upload(file);
      setUploadResult(result);
    } catch (err) {
      setUploadError(
        err instanceof Error ? err.message : "Error al subir el PDF",
      );
    } finally {
      setUploading(false);
      onUploaded();
    }
  }

  return (
    <section aria-label="Fuentes y PDFs" className="space-y-4 px-4 py-4">
      <h2 className="text-sm font-semibold uppercase tracking-wide text-slate-400">
        Fuentes y PDFs
      </h2>

      {activeCitation && (
        <div ref={citationRef}>
          <CitationView active={activeCitation} onClose={onCloseCitation} />
        </div>
      )}

      <UploadZone uploading={uploading} onFiles={(files) => void handleFiles(files)} />

      {uploadError && (
        <p
          role="alert"
          className="rounded-lg border border-red-500/40 bg-red-500/10 p-3 text-sm text-red-300"
        >
          {uploadError}
        </p>
      )}

      {uploadResult && <UploadResultCard result={uploadResult} />}

      <DocumentList
        documents={documents}
        loading={docsLoading}
        error={docsError}
        onRefresh={onRefreshDocuments}
      />
    </section>
  );
}