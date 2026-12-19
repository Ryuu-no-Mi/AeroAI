# specs.md — AeroAI MVP (Spec-Driven Development)

- **Versión:** 0.1.0 · **Fecha:** 2026-12-19 · **Estado:** contrato inicial aprobado
- **Fuente de verdad:** este archivo. Backend y frontend se implementan contra él; cualquier desvío se reporta en el cierre de cada agente y se registra en `CHANGELOG.md`.

## 1. Objetivo y alcance

Web pública **sin login** para:
1. Consultar referencias aeronáuticas de catálogo público (conectores, cableado, juntas).
2. Analizar consultas técnicas de conectores/cableado con respuestas **verificables**.
3. Subir PDFs **públicos**, indexarlos y mostrar **citas** (documento, página, extracto literal).

Fuera de alcance del MVP: autenticación, OCR real, LLM externo, compatibilidades con aeronaves, procedimientos de mantenimiento, planos o datos de cliente.

## 2. Reglas no negociables

- **R1 — Aviso visible:** la UI muestra en todo momento, en cabecera fija: `"Solo documentación pública. No subir planos ni datos de cliente."`
- **R2 — No invención:** prohibido inventar compatibilidades con aeronaves o procedimientos de mantenimiento. Las respuestas son extractivas (catálogo semilla + texto literal de PDFs indexados). Consultas sobre compatibilidad con aeronaves o mantenimiento → `UNCONFIRMED` con explicación en `unconfirmed`, salvo cita literal de documento público indexado.
- **R3 — Escaneadas:** página de PDF sin texto extraíble se marca `requiere OCR` (entra en `scanned_pages`). **Nunca simular lectura** de páginas escaneadas ni citar texto inexistente.
- **R4 — Guard de verificación:** en backend, si `status == "VERIFIED"` y `citations` está vacío → degradar a `PARTIAL_VALIDATE` (si hay `catalog_matches`) o `UNCONFIRMED` (si no hay nada).
- **R5 — Tipos:** `unconfirmed` es **siempre** un array de strings (`string[]`), en todas las respuestas de `/ask`, incluso vacío.
- **R6 — Sin secretos:** nada de credenciales en código. Frontend usa `VITE_API_URL` (`.env` + `.env.example`).

## 3. Arquitectura

| Capa | Stack | Puerto | Notas |
| :--- | :--- | :--- | :--- |
| Backend | Python 3.11+, FastAPI, SQLite, pymupdf (`fitz`), pdfplumber | `8000` | SQLite en `backend/aeroai.db`; PDFs en `backend/uploads/` |
| Frontend | React + Vite + TypeScript + Tailwind CSS | `5173` | `VITE_API_URL=http://localhost:8000` |

- CORS en backend: orígenes `http://localhost:5173` y `http://127.0.0.1:5173`, todos los métodos/headers.
- Motor de `/ask`: **determinista** (reglas + recuperación sobre SQLite). Sin LLM externo.
- Límites de subida: solo `.pdf`, máx. **20 MB**, máx. **500 páginas** (exceso → `FAILED`).

## 4. Esquema SQLite (`backend/db.py`)

```sql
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
```

- Seed **idempotente** (no duplicar en reinicios). `datasheet_status`: `PUBLIC` = existe documentación pública a nivel norma (no implica datasheet del fabricante indexado); `LINKED` = PDF indexado asociado (`doc_id` no nulo); `PENDING` = sin fuente pública identificada.
- Las descripciones del seed se limitan a decodificar la designación (serie, carcasa, inserto, AWG, color…). **Prohibido** afirmar conteos de contactos, ratings o compatibilidades no verificables.

### 4.1 Catálogo semilla (exacto)

| part_number | standard | category | manufacturers | description |
| :--- | :--- | :--- | :--- | :--- |
| `D38999/26WB35PN` | MIL-DTL-38999 | circular_connector | Amphenol Aerospace, TE Connectivity, Glenair | Clavija (plug) Serie III, carcasa B, inserto 35, contactos pin, polarización N |
| `D38999/20WB35PN` | MIL-DTL-38999 | circular_connector | Amphenol Aerospace, TE Connectivity, Glenair | Receptáculo de montaje en pared Serie III, carcasa B, inserto 35, contactos pin, polarización N |
| `D38999/24WB35PN` | MIL-DTL-38999 | circular_connector | Amphenol Aerospace, TE Connectivity, Glenair | Receptáculo con tuerca (jam-nut) Serie III, carcasa B, inserto 35, contactos pin, polarización N |
| `M22759/16-22-9` | MIL-W-22759 | wire_cable | Nexans Aerospace, Habia Cable, Carlisle Interconnect Technologies | Cable según hoja MIL-W-22759/16, AWG 22, código de color 9 (blanco) |
| `M22759/16-20-9` | MIL-W-22759 | wire_cable | Nexans Aerospace, Habia Cable, Carlisle Interconnect Technologies | Cable según hoja MIL-W-22759/16, AWG 20, código de color 9 (blanco) |
| `M22759/32-22-9` | MIL-W-22759 | wire_cable | Nexans Aerospace, Habia Cable, Carlisle Interconnect Technologies | Cable según hoja MIL-W-22759/32, AWG 22, código de color 9 (blanco) |
| `AS568-214` | AS568 | sealing | Parker Hannifin, Trelleborg Sealing Solutions, Freudenberg Sealing Technologies | Junta tórica (O-ring) dimensión estándar AS568 -214; material según aplicación |
| `AS568-116` | AS568 | sealing | Parker Hannifin, Trelleborg Sealing Solutions, Freudenberg Sealing Technologies | Junta tórica (O-ring) dimensión estándar AS568 -116; material según aplicación |

Todas las filas semilla: `datasheet_status = "PUBLIC"`, `doc_id = NULL`.

## 5. Contratos JSON exactos

### 5.1 `GET /health` → 200

```json
{ "status": "ok", "service": "aeroai-backend", "version": "0.1.0", "parts": 8, "documents": 0 }
```

### 5.2 `GET /search?q=<texto>&limit=<n>` → 200

- `limit`: opcional, por defecto 10, máximo 50. `q` vacío → `total: 0`, `results: []`.
- Búsqueda case-insensitive por subcadena en `part_number`, `standard` y `category`.

```json
{
  "query": "D38999/26WB35PN",
  "total": 1,
  "results": [
    {
      "part_number": "D38999/26WB35PN",
      "standard": "MIL-DTL-38999",
      "category": "circular_connector",
      "manufacturers": ["Amphenol Aerospace", "TE Connectivity", "Glenair"],
      "datasheet_status": "PUBLIC",
      "doc_id": null
    }
  ]
}
```

### 5.3 `POST /upload` (multipart/form-data, campo `file`) → 200

```json
{
  "doc_id": "9f1c2a7e4b5d4e8f9a0b1c2d3e4f5a6b",
  "doc_name": "mil-dtl-38999-overview.pdf",
  "status": "INDEXED",
  "pages_total": 12,
  "pages_indexed": 12,
  "tables_extracted": 3,
  "scanned_pages": [],
  "warning": null
}
```

- `status`: `INDEXED` | `PARTIAL_OCR_NEEDED` | `OCR_REQUIRED` | `FAILED`.
- `scanned_pages`: array de enteros 1-based (páginas marcadas `requiere OCR`).
- `warning`: string o `null`. Si hay escaneadas, debe indicar que requieren OCR y que **no se simuló lectura**, p. ej. `"Páginas 2, 4 requieren OCR; no se simuló su lectura."`.
- Errores de archivo (no PDF, corrupto, >20 MB, >500 páginas) → 200 con `status: "FAILED"` y `warning` explicativo (todos los contadores a 0, `scanned_pages: []`); no se guarda fila de documento fallido en `documents` (o se guarda con `FAILED`, decisión del backend, pero el contrato de respuesta se cumple igual).

### 5.4 `POST /ask` (JSON `{ "query": "..." }`) → 200

```json
{
  "query_id": "uuid4-hex",
  "status": "VERIFIED",
  "answer_markdown": "…texto con marcadores [1], [2]…",
  "follow_up_questions": ["…"],
  "catalog_matches": [
    {
      "part_number": "D38999/26WB35PN",
      "standard": "MIL-DTL-38999",
      "category": "circular_connector",
      "manufacturers": ["Amphenol Aerospace", "TE Connectivity", "Glenair"],
      "datasheet_status": "PUBLIC",
      "doc_id": null
    }
  ],
  "citations": [
    {
      "id": "c1",
      "doc_id": "9f1c2a7e…",
      "doc_name": "mil-dtl-38999-overview.pdf",
      "page": 3,
      "excerpt": "texto literal extraído de la página (≤ 300 caracteres)",
      "source_url": "/documents/9f1c2a7e…/file#page=3"
    }
  ],
  "unconfirmed": []
}
```

- `status`: `VERIFIED` | `PARTIAL_VALIDATE` | `UNCONFIRMED` (enum cerrado).
- `citations[].id`: `c1`, `c2`, … en orden; el marcador `[n]` en `answer_markdown` apunta a `citations[n-1]`.
- `excerpt`: **texto real** de `pages.text`, nunca generado. `page`: 1-based.
- `source_url`: ruta relativa del backend `/documents/{doc_id}/file#page={page}`.
- `follow_up_questions`, `catalog_matches`, `citations`, `unconfirmed`: siempre arrays (posiblemente vacíos). `unconfirmed` siempre `string[]` (R5).
- Query vacía o solo espacios → 422 con detalle claro.

### 5.5 Endpoints auxiliares (para el panel de fuentes)

- `GET /documents` → `{ "documents": [ { "doc_id", "doc_name", "status", "pages_total", "pages_indexed", "tables_extracted", "scanned_pages", "warning", "uploaded_at" } ] }` (orden: más reciente primero).
- `GET /documents/{doc_id}/file` → PDF inline (`application/pdf`, `Content-Disposition: inline`). 404 si no existe.

## 6. Lógica de `/ask` (determinista, en este orden)

1. **PN exacto** (regex `D38999/…`, `M22759/…`, `AS568-…`, normalizado case-insensitive):
   - Coincidencia exacta en `parts` → respuesta de catálogo (campos semilla, sin inventar). Si además hay páginas indexadas que mencionan el PN → `citations` literales y `VERIFIED`. Sin citas → `PARTIAL_VALIDATE` + `unconfirmed`: `"Sin documento fuente indexado para este PN; sube un PDF público para obtener citas verificables."`
2. **Regla 100 pines (obligatoria):** si la consulta pide un conector **circular** con **100 pines/contactos** (p. ej. "quiero un conector circular de 100 pines"):
   - `status = "PARTIAL_VALIDATE"` siempre.
   - `answer_markdown` debe explicar que **100 contactos no es un estándar único simple en circular**: MIL-DTL-38999 define arreglos de inserto por tamaño de carcasa y las densidades altas deben verificarse contra las tablas de inserto de la norma. Debe proponer revisar: **(a)** densidades de inserto / tamaño de carcasa, **(b)** partición en varios conectores, **(c)** familias rectangulares si la aplicación lo permite. Sin afirmar compatibilidad con aeronaves.
   - `catalog_matches`: filas de la familia MIL-DTL-38999 como candidatas a revisar.
   - `follow_up_questions` debe cubrir exactamente estos cuatro cierres: **AWG** (calibre por contacto), **corriente** (por contacto / temperatura), **sellado** (ambiental / fluidos), **EMI** (apantallamiento / blindaje).
   - `unconfirmed` incluye, como mínimo: `"Arreglo de inserto para 100 contactos no verificado contra las tablas de MIL-DTL-38999."`
3. **Norma/familia incompleta** (p. ej. "MIL-DTL-38999", "MIL-W-22759", "AS568" a secas): `PARTIAL_VALIDATE`, listado de la familia en `catalog_matches`, extractos si los hay, y preguntas de cierre (serie, tamaño de carcasa / inserto, tipo de contacto pin/socket, polarización; para cable: AWG y hoja de norma; para juntas: dash number y material).
4. **Recuperación textual** sobre `pages` (solapamiento de términos, sin acentos, case-insensitive):
   - ≥ 1 página con coincidencia fuerte (≥ 2 términos de la consulta o frase exacta) → respuesta **extractiva** con `citations` y `VERIFIED`.
   - Coincidencia débil (1 término) → `PARTIAL_VALIDATE` con citas y `unconfirmed` explicando la cobertura parcial.
   - Sin coincidencias → `UNCONFIRMED`, `answer_markdown` honesto ("no hay evidencia indexada"), sugerencias de subida de PDF público, `follow_up_questions` de aclaración.
5. **Compatibilidad con aeronaves / mantenimiento** (detección por palabras clave: aeronave, avión, aircraft, compatibilidad, mantenimiento, maintenance, repair, overhaul, AMM, IPC…): `UNCONFIRMED` salvo cita literal; `unconfirmed`: `"El MVP no proporciona compatibilidades con aeronaves ni procedimientos de mantenimiento."`
6. **Guard final (R4):** `VERIFIED` con `citations == []` → `PARTIAL_VALIDATE` si `catalog_matches` no vacío, si no `UNCONFIRMED`. Normalizar `unconfirmed` a lista de strings.

## 7. Ingesta de PDFs (`backend/ingest.py`)

- `pymupdf` (`fitz`): apertura, `pages_total`, texto por página (`page.get_text()`).
- `pdfplumber`: tablas por página (`extract_tables()`); contar y guardar como JSON en `pages.tables_json`.
- **Detección de escaneadas (R3):** `len(text.strip()) < 20` **y** la página contiene ≥ 1 imagen → `requiere OCR` (añadir a `scanned_pages`, no indexar texto, no citar). Página sin texto y sin imágenes → página vacía: no indexada, no escaneada, nota en `warning`.
- `pages_indexed` = páginas con texto ≥ 20 caracteres.
- Estados de `/upload`:
  - `FAILED`: no se puede abrir, no es PDF, > 20 MB o > 500 páginas.
  - `OCR_REQUIRED`: `pages_indexed == 0` y hay páginas escaneadas.
  - `PARTIAL_OCR_NEEDED`: hay escaneadas y `pages_indexed > 0`.
  - `INDEXED`: sin escaneadas y `pages_indexed > 0`.
  - Sin texto ni imágenes en ninguna página → `FAILED` con `warning: "PDF sin texto extraíble."`.
- **Nunca** se ejecuta OCR ni se inventa texto de páginas escaneadas.

## 8. Frontend (`frontend/`)

- React + Vite + TypeScript + Tailwind. Una sola página, layout **2 columnas** (responsive: apiladas en móvil).
- **Cabecera fija:** título AeroAI + buscador rápido de PN (usa `GET /search`, muestra resultados con `part_number`, `standard`, `manufacturers`, `datasheet_status`) + **banner R1 con el texto exacto**, siempre visible.
- **Columna izquierda — Chat técnico:**
  - Chips de ejemplo: `D38999/26WB35PN`, `MIL-DTL-38999`, `quiero un conector circular de 100 pines`, `M22759/16-22-9`.
  - Semáforo de estado por respuesta: `VERIFIED` verde ("Verificado"), `PARTIAL_VALIDATE` ámbar ("Validación parcial"), `UNCONFIRMED` rojo ("No confirmado").
  - `answer_markdown` renderizado con marcadores `[1]`, `[2]`… **clicables** → activan la vista de cita en la columna derecha.
  - Bloque **"No confirmado"** (lista de `unconfirmed`, visible solo si no vacío) y preguntas de seguimiento como chips que rellenan el input.
  - `catalog_matches` como tarjetas de catálogo bajo la respuesta.
- **Columna derecha — Panel de fuentes y PDFs:**
  - Subida de PDF (`POST /upload`, input file + arrastrar/soltar), con estado de indexación (`INDEXED` verde, `PARTIAL_OCR_NEEDED` ámbar, `OCR_REQUIRED` ámbar/rojo, `FAILED` rojo), contadores (`pages_indexed/pages_total`, `tables_extracted`) y **aviso de páginas escaneadas** (`requiere OCR`, números de página).
  - Lista de documentos (`GET /documents`) con su estado y warning.
  - **Vista de cita activa:** al pulsar `[n]`, muestra `doc_name`, página, `excerpt` literal y enlace "Abrir PDF" a `source_url` (prefijado con `VITE_API_URL`).
- **`src/api.ts`:** tipos TypeScript de los contratos de §5 y funciones `health`, `search`, `upload`, `ask`, `listDocuments`, `documentFileUrl`. Base URL: `import.meta.env.VITE_API_URL` (fallback `http://localhost:8000`). `.env.example` incluido; `.env` real ignorado por git. Sin secretos.
- Estados de carga y error visibles (spinner/deshabilitar botón, mensaje de error de red).

## 9. Smoke test (criterios de aceptación de QA)

1. **PN exacto:** `GET /search?q=D38999/26WB35PN` → `total >= 1` con la fila exacta de §4.1. `POST /ask {"query":"D38999/26WB35PN"}` → `catalog_matches` contiene el PN; `status` es `PARTIAL_VALIDATE` (sin docs) o `VERIFIED` **solo si** `citations` no vacío. Nunca `VERIFIED` con citas vacías.
2. **Norma incompleta:** `POST /ask {"query":"MIL-DTL-38999"}` → `PARTIAL_VALIDATE`, `catalog_matches` con la familia, `follow_up_questions` no vacío, sin compatibilidades inventadas.
3. **100 pines:** `POST /ask {"query":"quiero un conector circular de 100 pines"}` → `PARTIAL_VALIDATE`; `answer_markdown` explica que 100 contactos no es un estándar único simple en circular y menciona densidades/partición/rectangular; `follow_up_questions` cubre AWG, corriente, sellado y EMI; `unconfirmed` es `string[]` no vacío.
4. **PDF escaneado:** subir un PDF generado solo con imágenes (sin capa de texto) → `status` `OCR_REQUIRED` (o `PARTIAL_OCR_NEEDED` si es mixto), `scanned_pages` con las páginas correctas, `warning` menciona OCR; `pages_indexed` no cuenta escaneadas. Una `/ask` posterior no cita texto de esas páginas.
5. **Transversal:** `GET /health` 200; todos los campos/tipos de §5 presentes; CORS responde para `http://localhost:5173`; `npm run build` del frontend sin errores; `unconfirmed` siempre `string[]`.

Fixture de PDF escaneado: `tests/make_fixtures.py` genera `tests/fixtures/texto.pdf` (con texto) y `tests/fixtures/escaneado.pdf` (solo imágenes, renderizando el anterior). Ejecutar con el intérprete del venv del backend.

## 10. Comandos locales

```powershell
# Backend (desde backend/)
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000

# Frontend (desde frontend/)
npm.cmd install
Copy-Item .env.example .env
npm.cmd run dev   # http://localhost:5173
```

> Nota Windows: la política de ejecución de PowerShell puede bloquear `npm.ps1` y `Activate.ps1`; usar `npm.cmd`/`npx.cmd` y el `python.exe` del venv directamente (o `Activate.bat` en cmd).

## 11. Control de cambios

- Todo cambio de contrato o feature → entrada corta en `CHANGELOG.md` (formato Keep a Changelog).
- Registro de actividad de agentes en `docs/agent-log.md` (tabla breve, sin inflar contexto).
- Los agentes **no** ejecutan `git commit`/`push` ni comandos destructivos de Git; el usuario controla el versionado.
- Cierre de cada agente: máximo 3 líneas (archivos tocados / desvíos frente a specs / pendientes o pruebas).
