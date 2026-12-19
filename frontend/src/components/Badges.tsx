import type { AskStatus, DatasheetStatus, DocumentStatus } from "../api";

interface BadgeStyle {
  label: string;
  badge: string;
  dot: string;
}

const ASK_STYLES: Record<AskStatus, BadgeStyle> = {
  VERIFIED: {
    label: "Verificado",
    badge: "border-emerald-500/40 bg-emerald-500/10 text-emerald-300",
    dot: "bg-emerald-400",
  },
  PARTIAL_VALIDATE: {
    label: "Validación parcial",
    badge: "border-amber-500/40 bg-amber-500/10 text-amber-300",
    dot: "bg-amber-400",
  },
  UNCONFIRMED: {
    label: "No confirmado",
    badge: "border-red-500/40 bg-red-500/10 text-red-300",
    dot: "bg-red-400",
  },
};

const DOC_STYLES: Record<DocumentStatus, BadgeStyle> = {
  INDEXED: {
    label: "Indexado",
    badge: "border-emerald-500/40 bg-emerald-500/10 text-emerald-300",
    dot: "bg-emerald-400",
  },
  PARTIAL_OCR_NEEDED: {
    label: "OCR parcial necesario",
    badge: "border-amber-500/40 bg-amber-500/10 text-amber-300",
    dot: "bg-amber-400",
  },
  OCR_REQUIRED: {
    label: "Requiere OCR",
    badge: "border-orange-500/40 bg-orange-500/10 text-orange-300",
    dot: "bg-orange-400",
  },
  FAILED: {
    label: "Fallido",
    badge: "border-red-500/40 bg-red-500/10 text-red-300",
    dot: "bg-red-400",
  },
};

const DATASHEET_STYLES: Record<DatasheetStatus, string> = {
  PUBLIC: "border-emerald-500/40 bg-emerald-500/10 text-emerald-300",
  LINKED: "border-sky-500/40 bg-sky-500/10 text-sky-300",
  PENDING: "border-slate-600 bg-slate-700/30 text-slate-300",
};

const DATASHEET_LABELS: Record<DatasheetStatus, string> = {
  PUBLIC: "Público",
  LINKED: "PDF indexado",
  PENDING: "Pendiente",
};

function Badge({ style }: { style: BadgeStyle }) {
  return (
    <span
      className={`inline-flex shrink-0 items-center gap-1.5 rounded-full border px-2.5 py-0.5 text-xs font-semibold ${style.badge}`}
    >
      <span aria-hidden="true" className={`h-2 w-2 rounded-full ${style.dot}`} />
      {style.label}
    </span>
  );
}

export function AskStatusBadge({ status }: { status: AskStatus }) {
  return <Badge style={ASK_STYLES[status]} />;
}

export function DocStatusBadge({ status }: { status: DocumentStatus }) {
  return <Badge style={DOC_STYLES[status]} />;
}

export function DatasheetBadge({ status }: { status: DatasheetStatus }) {
  return (
    <span
      className={`inline-flex shrink-0 items-center rounded-full border px-2 py-0.5 text-[11px] font-medium ${DATASHEET_STYLES[status]}`}
      title={`Estado de datasheet: ${status}`}
    >
      {DATASHEET_LABELS[status]}
    </span>
  );
}