const CATEGORY_LABELS: Record<string, string> = {
  circular_connector: "Conector circular",
  wire_cable: "Cable / conductor",
  sealing: "Junta / sellado",
};

export function categoryLabel(category: string): string {
  return CATEGORY_LABELS[category] ?? category;
}

export function formatUploadedAt(iso: string): string {
  const date = new Date(iso);
  if (Number.isNaN(date.getTime())) return iso;
  return date.toLocaleString("es-ES", {
    dateStyle: "short",
    timeStyle: "short",
  });
}