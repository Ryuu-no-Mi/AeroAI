import { useCallback, useEffect, useState } from "react";
import { ask, health, listDocuments, type DocumentMeta } from "./api";
import { ChatPanel } from "./components/ChatPanel";
import { Header, type BackendState } from "./components/Header";
import { SourcesPanel } from "./components/SourcesPanel";
import type { ActiveCitation, ChatMessage } from "./types";

export default function App() {
  const [backend, setBackend] = useState<BackendState>("checking");
  const [messages, setMessages] = useState<ChatMessage[]>([]);
  const [asking, setAsking] = useState(false);
  const [activeCitation, setActiveCitation] = useState<ActiveCitation | null>(
    null,
  );
  const [documents, setDocuments] = useState<DocumentMeta[]>([]);
  const [docsLoading, setDocsLoading] = useState(true);
  const [docsError, setDocsError] = useState<string | null>(null);

  const refreshDocuments = useCallback(async () => {
    setDocsLoading(true);
    setDocsError(null);
    try {
      setDocuments(await listDocuments());
    } catch (err) {
      setDocsError(
        err instanceof Error ? err.message : "Error al cargar documentos",
      );
    } finally {
      setDocsLoading(false);
    }
  }, []);

  useEffect(() => {
    void refreshDocuments();
    health()
      .then(() => setBackend("ok"))
      .catch(() => setBackend("down"));
  }, [refreshDocuments]);

  async function handleSend(query: string) {
    const trimmed = query.trim();
    if (!trimmed || asking) return;

    const userMessage: ChatMessage = {
      id: crypto.randomUUID(),
      role: "user",
      text: trimmed,
    };
    const pendingId = crypto.randomUUID();
    setMessages((prev) => [
      ...prev,
      userMessage,
      { id: pendingId, role: "assistant", loading: true },
    ]);
    setAsking(true);

    try {
      const response = await ask(trimmed);
      setMessages((prev) =>
        prev.map((message) =>
          message.id === pendingId
            ? { ...message, loading: false, response }
            : message,
        ),
      );
    } catch (err) {
      const text =
        err instanceof Error ? err.message : "Error al consultar el backend";
      setMessages((prev) =>
        prev.map((message) =>
          message.id === pendingId
            ? { ...message, loading: false, error: text }
            : message,
        ),
      );
    } finally {
      setAsking(false);
    }
  }

  return (
    <div className="flex h-screen flex-col">
      <Header backend={backend} />

      <main className="mx-auto grid w-full max-w-7xl flex-1 grid-cols-1 overflow-y-auto lg:min-h-0 lg:grid-cols-[minmax(0,3fr)_minmax(0,2fr)] lg:overflow-hidden">
        <ChatPanel
          messages={messages}
          asking={asking}
          onSend={(query) => void handleSend(query)}
          onCitationSelect={setActiveCitation}
          activeCitationKey={activeCitation?.key ?? null}
        />

        <aside className="border-t border-slate-800 lg:min-h-0 lg:overflow-y-auto lg:border-l lg:border-t-0">
          <SourcesPanel
            documents={documents}
            docsLoading={docsLoading}
            docsError={docsError}
            onRefreshDocuments={() => void refreshDocuments()}
            onUploaded={() => void refreshDocuments()}
            activeCitation={activeCitation}
            onCloseCitation={() => setActiveCitation(null)}
          />
        </aside>
      </main>
    </div>
  );
}