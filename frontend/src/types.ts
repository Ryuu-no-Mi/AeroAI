import type { AskResponse, Citation } from "./api";

/** Mensaje del historial del chat técnico. */
export interface ChatMessage {
  id: string;
  role: "user" | "assistant";
  /** Texto del mensaje de usuario. */
  text?: string;
  /** Respuesta de /ask (mensajes de asistente completados). */
  response?: AskResponse;
  /** Error de red/API (mensajes de asistente fallidos). */
  error?: string;
  /** Petición en curso. */
  loading?: boolean;
}

/** Cita activa en el panel derecho; key es único por mensaje+cita. */
export interface ActiveCitation {
  key: string;
  /** Índice 1-based del marcador [n]. */
  index: number;
  citation: Citation;
}