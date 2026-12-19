"""AeroAI MVP — SQLite schema + idempotent seed (specs.md §4, §4.1)."""

import json
import sqlite3
from pathlib import Path

BASE_DIR = Path(__file__).resolve().parent
DB_PATH = BASE_DIR / "aeroai.db"
UPLOAD_DIR = BASE_DIR / "uploads"

SCHEMA = """
CREATE TABLE IF NOT EXISTS parts (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  part_number TEXT UNIQUE NOT NULL,
  standard TEXT NOT NULL,            -- MIL-DTL-38999 | MIL-W-22759 | AS568
  category TEXT NOT NULL,            -- circular_connector | wire_cable | sealing
  manufacturers TEXT NOT NULL,       -- JSON array de strings
  description TEXT NOT NULL,         -- solo decodificación de la designación; sin ratings no citados
  datasheet_status TEXT NOT NULL,    -- PUBLIC | LINKED | PENDING
  doc_id TEXT                        -- NULL salvo documento indexado asociado
);

CREATE TABLE IF NOT EXISTS documents (
  doc_id TEXT PRIMARY KEY,           -- uuid4 hex
  doc_name TEXT NOT NULL,            -- nombre original del archivo
  stored_path TEXT NOT NULL,
  pages_total INTEGER NOT NULL,
  pages_indexed INTEGER NOT NULL,    -- páginas con texto extraíble
  tables_extracted INTEGER NOT NULL, -- nº de tablas detectadas (pdfplumber)
  scanned_pages TEXT NOT NULL,       -- JSON array de enteros (1-based)
  status TEXT NOT NULL,              -- INDEXED | PARTIAL_OCR_NEEDED | OCR_REQUIRED | FAILED
  warning TEXT,                      -- string | NULL
  uploaded_at TEXT NOT NULL          -- ISO-8601 UTC
);

CREATE TABLE IF NOT EXISTS pages (
  id INTEGER PRIMARY KEY AUTOINCREMENT,
  doc_id TEXT NOT NULL REFERENCES documents(doc_id),
  page INTEGER NOT NULL,             -- 1-based
  text TEXT NOT NULL,
  tables_json TEXT NOT NULL DEFAULT '[]',
  UNIQUE(doc_id, page)
);
"""

# Seed EXACTO de specs.md §4.1 (datasheet_status PUBLIC, doc_id NULL).
SEED_PARTS = [
    (
        "D38999/26WB35PN",
        "MIL-DTL-38999",
        "circular_connector",
        ["Amphenol Aerospace", "TE Connectivity", "Glenair"],
        "Clavija (plug) Serie III, carcasa B, inserto 35, contactos pin, polarización N",
    ),
    (
        "D38999/20WB35PN",
        "MIL-DTL-38999",
        "circular_connector",
        ["Amphenol Aerospace", "TE Connectivity", "Glenair"],
        "Receptáculo de montaje en pared Serie III, carcasa B, inserto 35, contactos pin, polarización N",
    ),
    (
        "D38999/24WB35PN",
        "MIL-DTL-38999",
        "circular_connector",
        ["Amphenol Aerospace", "TE Connectivity", "Glenair"],
        "Receptáculo con tuerca (jam-nut) Serie III, carcasa B, inserto 35, contactos pin, polarización N",
    ),
    (
        "M22759/16-22-9",
        "MIL-W-22759",
        "wire_cable",
        ["Nexans Aerospace", "Habia Cable", "Carlisle Interconnect Technologies"],
        "Cable según hoja MIL-W-22759/16, AWG 22, código de color 9 (blanco)",
    ),
    (
        "M22759/16-20-9",
        "MIL-W-22759",
        "wire_cable",
        ["Nexans Aerospace", "Habia Cable", "Carlisle Interconnect Technologies"],
        "Cable según hoja MIL-W-22759/16, AWG 20, código de color 9 (blanco)",
    ),
    (
        "M22759/32-22-9",
        "MIL-W-22759",
        "wire_cable",
        ["Nexans Aerospace", "Habia Cable", "Carlisle Interconnect Technologies"],
        "Cable según hoja MIL-W-22759/32, AWG 22, código de color 9 (blanco)",
    ),
    (
        "AS568-214",
        "AS568",
        "sealing",
        ["Parker Hannifin", "Trelleborg Sealing Solutions", "Freudenberg Sealing Technologies"],
        "Junta tórica (O-ring) dimensión estándar AS568 -214; material según aplicación",
    ),
    (
        "AS568-116",
        "AS568",
        "sealing",
        ["Parker Hannifin", "Trelleborg Sealing Solutions", "Freudenberg Sealing Technologies"],
        "Junta tórica (O-ring) dimensión estándar AS568 -116; material según aplicación",
    ),
]


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def init_db() -> None:
    """Crea el esquema y siembra el catálogo (idempotente)."""
    UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    conn = get_conn()
    try:
        conn.executescript(SCHEMA)
        for pn, standard, category, manufacturers, description in SEED_PARTS:
            conn.execute(
                """
                INSERT OR IGNORE INTO parts
                  (part_number, standard, category, manufacturers, description,
                   datasheet_status, doc_id)
                VALUES (?, ?, ?, ?, ?, 'PUBLIC', NULL)
                """,
                (pn, standard, category, json.dumps(manufacturers, ensure_ascii=False), description),
            )
        conn.commit()
    finally:
        conn.close()


def part_row_to_dict(row: sqlite3.Row) -> dict:
    """Formato de catálogo usado en /search y catalog_matches (specs §5.2)."""
    return {
        "part_number": row["part_number"],
        "standard": row["standard"],
        "category": row["category"],
        "manufacturers": json.loads(row["manufacturers"]),
        "datasheet_status": row["datasheet_status"],
        "doc_id": row["doc_id"],
    }