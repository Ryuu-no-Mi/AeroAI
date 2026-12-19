"""AeroAI MVP — API FastAPI (specs.md §3, §5, §6).

Motor /ask determinista: reglas + recuperación extractiva sobre SQLite.
Sin LLM externo. R2 (no invención), R3 (escaneadas), R4 (guard), R5 (tipos).
"""

import json
import re
import unicodedata
import uuid
from contextlib import asynccontextmanager
from datetime import datetime, timezone
from pathlib import Path

from fastapi import FastAPI, File, HTTPException, Query, UploadFile
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

import db
from ingest import IngestError, process_pdf

MAX_UPLOAD_BYTES = 20 * 1024 * 1024  # 20 MB
MAX_EXCERPT_CHARS = 300
MAX_CITATIONS = 3

VERSION = "0.1.0"


@asynccontextmanager
async def lifespan(app: FastAPI):
    db.init_db()
    yield


app = FastAPI(title="AeroAI Backend", version=VERSION, lifespan=lifespan)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://127.0.0.1:5173"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# ---------------------------------------------------------------------------
# Utilidades
# ---------------------------------------------------------------------------

def strip_accents(s: str) -> str:
    return "".join(c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn")


def normalize(s: str) -> str:
    return strip_accents(s).lower()


STOPWORDS = {
    "quiero", "busco", "necesito", "dime", "sobre", "para", "con", "sin", "por",
    "favor", "como", "cual", "cuales", "que", "qué", "una", "uno", "unos", "unas",
    "del", "las", "los", "el", "la", "lo", "un", "de", "en", "su", "sus", "es",
    "al", "the", "and", "for", "with", "what", "which", "how",
    "where", "who", "this", "that", "are", "was", "were", "hay", "tiene", "tienen",
    "puedo", "puede", "puedes", "ser", "esta", "este", "estos", "estas", "donde",
    "dónde", "cuando", "cuándo", "muy", "mas", "más", "pero", "entre", "desde",
    "hasta", "segun", "según", "tipo", "tipos", "algo", "me", "mi", "mis",
}


def query_terms(query: str) -> list[str]:
    toks = re.findall(r"[a-z0-9/\-]+", normalize(query))
    terms = []
    for t in toks:
        t = t.strip("-/")
        if len(t) >= 2 and t not in STOPWORDS and t not in terms:
            terms.append(t)
    return terms


def make_excerpt(text: str, anchor: str | None) -> str:
    """Extracto LITERAL de pages.text (<= 300 chars), centrado en anchor si se puede."""
    if anchor:
        idx = normalize(text).find(normalize(anchor))
        if idx >= 0:
            start = max(0, idx - 60)
            return text[start:start + MAX_EXCERPT_CHARS].strip()
    return text[:MAX_EXCERPT_CHARS].strip()


def build_citation(doc_row, page_no: int, excerpt: str, n: int) -> dict:
    return {
        "id": f"c{n}",
        "doc_id": doc_row["doc_id"],
        "doc_name": doc_row["doc_name"],
        "page": page_no,
        "excerpt": excerpt,
        "source_url": f"/documents/{doc_row['doc_id']}/file#page={page_no}",
    }


def catalog_rows(conn, where: str = "", params: tuple = ()) -> list[dict]:
    """Filas internas con description (para markdown); usar contract_part() en respuestas."""
    rows = conn.execute(
        f"SELECT * FROM parts {where} ORDER BY id", params
    ).fetchall()
    out = []
    for r in rows:
        d = db.part_row_to_dict(r)
        d["description"] = r["description"]
        out.append(d)
    return out


CONTRACT_KEYS = ("part_number", "standard", "category", "manufacturers", "datasheet_status", "doc_id")


def contract_part(d: dict) -> dict:
    """Formato exacto de catálogo de specs §5.2 / §5.4 (sin description)."""
    return {k: d[k] for k in CONTRACT_KEYS}


def finalize(resp: dict) -> dict:
    """Guard R4 + normalización de tipos R5 (specs §6.6)."""
    for key in ("follow_up_questions", "catalog_matches", "citations", "unconfirmed"):
        if not isinstance(resp.get(key), list):
            resp[key] = []
    resp["unconfirmed"] = [str(u) for u in resp["unconfirmed"]]
    if resp["status"] == "VERIFIED" and not resp["citations"]:
        resp["status"] = "PARTIAL_VALIDATE" if resp["catalog_matches"] else "UNCONFIRMED"
    return resp


def new_response(query_status: str, answer: str) -> dict:
    return {
        "query_id": uuid.uuid4().hex,
        "status": query_status,
        "answer_markdown": answer,
        "follow_up_questions": [],
        "catalog_matches": [],
        "citations": [],
        "unconfirmed": [],
    }


# ---------------------------------------------------------------------------
# Endpoints (§5)
# ---------------------------------------------------------------------------

@app.get("/health")
def health():
    conn = db.get_conn()
    try:
        parts = conn.execute("SELECT COUNT(*) AS n FROM parts").fetchone()["n"]
        documents = conn.execute("SELECT COUNT(*) AS n FROM documents").fetchone()["n"]
    finally:
        conn.close()
    return {
        "status": "ok",
        "service": "aeroai-backend",
        "version": VERSION,
        "parts": parts,
        "documents": documents,
    }


@app.get("/search")
def search(q: str = Query(default=""), limit: int = Query(default=10)):
    limit = max(1, min(limit, 50))
    q = q.strip()
    if not q:
        return {"query": q, "total": 0, "results": []}
    escaped = q.replace("\\", "\\\\").replace("%", "\\%").replace("_", "\\_")
    pattern = f"%{escaped.lower()}%"
    conn = db.get_conn()
    try:
        where = (
            "WHERE LOWER(part_number) LIKE ? ESCAPE '\\' "
            "OR LOWER(standard) LIKE ? ESCAPE '\\' "
            "OR LOWER(category) LIKE ? ESCAPE '\\'"
        )
        total = conn.execute(
            f"SELECT COUNT(*) AS n FROM parts {where}", (pattern, pattern, pattern)
        ).fetchone()["n"]
        rows = conn.execute(
            f"SELECT * FROM parts {where} ORDER BY id LIMIT ?",
            (pattern, pattern, pattern, limit),
        ).fetchall()
    finally:
        conn.close()
    return {
        "query": q,
        "total": total,
        "results": [db.part_row_to_dict(r) for r in rows],
    }


def failed_upload(doc_name: str, warning: str) -> dict:
    return {
        "doc_id": uuid.uuid4().hex,
        "doc_name": doc_name,
        "status": "FAILED",
        "pages_total": 0,
        "pages_indexed": 0,
        "tables_extracted": 0,
        "scanned_pages": [],
        "warning": warning,
    }


@app.post("/upload")
async def upload(file: UploadFile = File(...)):
    doc_name = file.filename or "documento.pdf"
    if not doc_name.lower().endswith(".pdf"):
        return failed_upload(doc_name, "Solo se admiten archivos PDF (.pdf).")

    data = await file.read()
    if len(data) > MAX_UPLOAD_BYTES:
        return failed_upload(doc_name, "El archivo supera el límite de 20 MB.")
    if not data:
        return failed_upload(doc_name, "El archivo está vacío.")

    doc_id = uuid.uuid4().hex
    stored_path = db.UPLOAD_DIR / f"{doc_id}.pdf"
    db.UPLOAD_DIR.mkdir(parents=True, exist_ok=True)
    stored_path.write_bytes(data)

    try:
        result = process_pdf(data)
    except IngestError as exc:
        stored_path.unlink(missing_ok=True)
        return failed_upload(doc_name, str(exc))
    except Exception:
        stored_path.unlink(missing_ok=True)
        return failed_upload(doc_name, "No se pudo procesar el PDF (archivo corrupto o no válido).")

    conn = db.get_conn()
    try:
        conn.execute(
            """
            INSERT INTO documents
              (doc_id, doc_name, stored_path, pages_total, pages_indexed,
               tables_extracted, scanned_pages, status, warning, uploaded_at)
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                doc_id,
                doc_name,
                str(stored_path),
                result["pages_total"],
                result["pages_indexed"],
                result["tables_extracted"],
                json.dumps(result["scanned_pages"]),
                result["status"],
                result["warning"],
                datetime.now(timezone.utc).isoformat(),
            ),
        )
        for page_no, text, tables_json in result["pages"]:
            conn.execute(
                "INSERT INTO pages (doc_id, page, text, tables_json) VALUES (?, ?, ?, ?)",
                (doc_id, page_no, text, tables_json),
            )
        conn.commit()
    finally:
        conn.close()

    return {
        "doc_id": doc_id,
        "doc_name": doc_name,
        "status": result["status"],
        "pages_total": result["pages_total"],
        "pages_indexed": result["pages_indexed"],
        "tables_extracted": result["tables_extracted"],
        "scanned_pages": result["scanned_pages"],
        "warning": result["warning"],
    }


@app.get("/documents")
def list_documents():
    conn = db.get_conn()
    try:
        rows = conn.execute(
            "SELECT * FROM documents ORDER BY uploaded_at DESC, rowid DESC"
        ).fetchall()
    finally:
        conn.close()
    return {
        "documents": [
            {
                "doc_id": r["doc_id"],
                "doc_name": r["doc_name"],
                "status": r["status"],
                "pages_total": r["pages_total"],
                "pages_indexed": r["pages_indexed"],
                "tables_extracted": r["tables_extracted"],
                "scanned_pages": json.loads(r["scanned_pages"]),
                "warning": r["warning"],
                "uploaded_at": r["uploaded_at"],
            }
            for r in rows
        ]
    }


@app.get("/documents/{doc_id}/file")
def document_file(doc_id: str):
    conn = db.get_conn()
    try:
        row = conn.execute(
            "SELECT * FROM documents WHERE doc_id = ?", (doc_id,)
        ).fetchone()
    finally:
        conn.close()
    if row is None:
        raise HTTPException(status_code=404, detail="Documento no encontrado.")
    path = Path(row["stored_path"])
    if not path.is_file():
        raise HTTPException(status_code=404, detail="Archivo PDF no disponible.")
    return FileResponse(
        path,
        media_type="application/pdf",
        filename=row["doc_name"],
        content_disposition_type="inline",
    )


# ---------------------------------------------------------------------------
# /ask — lógica determinista (specs §6, en orden)
# ---------------------------------------------------------------------------

class AskRequest(BaseModel):
    query: str


PN_RE = re.compile(r"(D38999/[A-Z0-9]+(?:[/-][A-Z0-9]+)*|M22759/[0-9]+(?:-[0-9]+)+|AS568-[0-9]+)", re.IGNORECASE)

COMPAT_KEYWORDS = [
    "aeronave", "avion", "aircraft", "compatibilidad", "compatible",
    "mantenimiento", "maintenance", "repair", "overhaul", "amm", "ipc",
    "boeing", "airbus", "aerolinea",
]

FAMILIES = {
    "MIL-DTL-38999": {"mildtl38999", "38999", "mil38999", "dtl38999", "mildtl38999"},
    "MIL-W-22759": {"milw22759", "22759", "w22759", "mil22759"},
    "AS568": {"as568"},
}


def find_pn(query: str) -> str | None:
    m = PN_RE.search(query)
    return m.group(1).upper() if m else None


def is_100_pins(query: str) -> bool:
    n = normalize(query)
    has_100 = re.search(r"\b100\b", n) is not None
    has_pins = ("pin" in n) or ("contacto" in n)
    has_circular = ("circular" in n) or ("conector" in n) or ("connector" in n)
    return has_100 and has_pins and has_circular


def family_only(query: str) -> str | None:
    compact = re.sub(r"[^a-z0-9]", "", normalize(query))
    for standard, aliases in FAMILIES.items():
        if compact in aliases:
            return standard
    return None


def has_compat_keywords(query: str) -> bool:
    n = normalize(query)
    return any(k in n for k in COMPAT_KEYWORDS)


def pages_mentioning(conn, needle: str, limit: int = MAX_CITATIONS) -> list:
    """Páginas indexadas que mencionan literalmente needle (case/sin acentos)."""
    rows = conn.execute(
        """
        SELECT p.page, p.text, d.doc_id, d.doc_name
        FROM pages p JOIN documents d ON d.doc_id = p.doc_id
        ORDER BY p.doc_id, p.page
        """
    ).fetchall()
    hits = []
    target = normalize(needle)
    for r in rows:
        if target in normalize(r["text"]):
            hits.append(r)
            if len(hits) >= limit:
                break
    return hits


def citations_from_hits(hits: list, anchor: str | None) -> list[dict]:
    citations = []
    for i, r in enumerate(hits, start=1):
        excerpt = make_excerpt(r["text"], anchor)
        citations.append(build_citation(r, r["page"], excerpt, i))
    return citations


def append_excerpts_section(answer: str, citations: list[dict]) -> str:
    if not citations:
        return answer
    lines = [answer, "", "**Extractos literales de documentos públicos indexados:**", ""]
    for i, c in enumerate(citations, start=1):
        lines.append(f"> {c['excerpt']} [{i}]")
        lines.append(f"*Fuente: {c['doc_name']}, página {c['page']}.*")
        lines.append("")
    return "\n".join(lines).rstrip()


def answer_pn(conn, pn: str, part: dict) -> dict:
    """§6.1 — PN exacto en catálogo."""
    hits = pages_mentioning(conn, pn)
    citations = citations_from_hits(hits, pn)
    manufacturers = ", ".join(part["manufacturers"])
    answer = (
        f"**{part['part_number']}** — {part['standard']} · `{part['category']}`\n\n"
        f"{part['description']}\n\n"
        f"Fabricantes (catálogo público): {manufacturers}.\n\n"
        f"Estado de documentación: **{part['datasheet_status']}** "
        "(documentación pública a nivel de norma; no implica datasheet del fabricante indexado)."
    )
    answer = append_excerpts_section(answer, citations)
    if citations:
        resp = new_response("VERIFIED", answer)
        resp["follow_up_questions"] = [
            "¿Necesitas la hoja de norma (slash sheet) correspondiente a esta designación?",
            "¿Quieres contrastar la designación con otro fabricante del catálogo?",
        ]
    else:
        resp = new_response("PARTIAL_VALIDATE", answer)
        resp["unconfirmed"] = [
            "Sin documento fuente indexado para este PN; sube un PDF público para obtener citas verificables."
        ]
        resp["follow_up_questions"] = [
            "¿Dispones de un PDF público (norma o catálogo) que puedas subir para obtener citas?",
            "¿Necesitas la hoja de norma (slash sheet) correspondiente a esta designación?",
        ]
    resp["catalog_matches"] = [contract_part(part)]
    resp["citations"] = citations
    return resp


def answer_100_pins(conn) -> dict:
    """§6.2 — Regla obligatoria de 100 pines: siempre PARTIAL_VALIDATE."""
    answer = (
        "**100 contactos no es un estándar único simple en conectores circulares.** "
        "MIL-DTL-38999 define arreglos de inserto por tamaño de carcasa, y las densidades "
        "altas de contactos deben verificarse contra las tablas de inserto de la norma; "
        "no puede afirmarse un conteo de contactos sin esa verificación.\n\n"
        "Opciones a revisar:\n\n"
        "- **(a) Densidades de inserto / tamaño de carcasa:** comprobar en las tablas de "
        "MIL-DTL-38999 qué combinaciones carcasa/inserto se acercan al número de contactos requerido.\n"
        "- **(b) Partición en varios conectores:** dividir las señales entre varios conectores "
        "de menor densidad, validando cada arreglo contra la norma.\n"
        "- **(c) Familias rectangulares:** si la aplicación lo permite, evaluar familias "
        "rectangulares como alternativa a la circular.\n\n"
        "Como candidatas a revisar se listan referencias de la familia MIL-DTL-38999 del "
        "catálogo semilla (solo decodificación de designación, sin conteos de contactos verificados). "
        "Este MVP no afirma compatibilidades con aeronaves."
    )
    resp = new_response("PARTIAL_VALIDATE", answer)
    resp["catalog_matches"] = [contract_part(m) for m in catalog_rows(conn, "WHERE standard = ?", ("MIL-DTL-38999",))]
    resp["follow_up_questions"] = [
        "¿Qué AWG (calibre) necesita cada contacto?",
        "¿Qué corriente por contacto y qué temperatura ambiente de operación?",
        "¿Requiere sellado ambiental o resistencia a fluidos?",
        "¿Necesita apantallamiento / blindaje EMI?",
    ]
    resp["unconfirmed"] = [
        "Arreglo de inserto para 100 contactos no verificado contra las tablas de MIL-DTL-38999.",
        "No se afirma ningún conteo de contactos ni compatibilidad con aeronaves sin fuente indexada.",
    ]
    return resp


FAMILY_QUESTIONS = {
    "MIL-DTL-38999": [
        "¿Qué serie (I, II o III) necesitas?",
        "¿Qué tamaño de carcasa e inserto requieres?",
        "¿Tipo de contacto: pin o socket?",
        "¿Qué polarización (N, A, B, C, D, E)?",
    ],
    "MIL-W-22759": [
        "¿Qué AWG (calibre) necesitas?",
        "¿Qué hoja de norma (slash sheet) de MIL-W-22759 aplica?",
    ],
    "AS568": [
        "¿Qué dash number (p. ej. -214, -116) necesitas?",
        "¿Qué material de junta requiere la aplicación (fluido, temperatura)?",
    ],
}

FAMILY_UNCONFIRMED = {
    "MIL-DTL-38999": "Consulta de norma incompleta: faltan serie, carcasa/inserto, tipo de contacto y polarización para acotar la referencia.",
    "MIL-W-22759": "Consulta de norma incompleta: faltan AWG y hoja de norma para acotar la referencia.",
    "AS568": "Consulta de norma incompleta: faltan dash number y material para acotar la referencia.",
}


def answer_family(conn, standard: str) -> dict:
    """§6.3 — Norma/familia a secas: PARTIAL_VALIDATE + preguntas de cierre."""
    matches = catalog_rows(conn, "WHERE standard = ?", (standard,))
    lines = [
        f"**{standard}** es una familia/norma; la consulta no acota una referencia concreta.",
        "",
        "Referencias del catálogo semilla en esta familia (solo decodificación de designación):",
        "",
    ]
    for m in matches:
        lines.append(f"- **{m['part_number']}** — {m['description']}")
    answer = "\n".join(lines)
    hits = pages_mentioning(conn, standard)
    citations = citations_from_hits(hits, standard)
    answer = append_excerpts_section(answer, citations)
    resp = new_response("PARTIAL_VALIDATE", answer)
    resp["catalog_matches"] = [contract_part(m) for m in matches]
    resp["citations"] = citations
    resp["follow_up_questions"] = FAMILY_QUESTIONS[standard]
    resp["unconfirmed"] = [FAMILY_UNCONFIRMED[standard]]
    return resp


def retrieve_pages(conn, query: str) -> tuple[list, list, list[str]]:
    """§6.4 — Solapamiento de términos sobre pages (sin acentos, case-insensitive).

    Devuelve (hits_fuertes, hits_debiles, terms). Fuerte: >= 2 términos o frase exacta.
    """
    terms = query_terms(query)
    phrase = " ".join(normalize(query).split())
    rows = conn.execute(
        """
        SELECT p.page, p.text, d.doc_id, d.doc_name
        FROM pages p JOIN documents d ON d.doc_id = p.doc_id
        ORDER BY p.doc_id, p.page
        """
    ).fetchall()
    scored = []
    for r in rows:
        ntext = normalize(r["text"])
        matched = [t for t in terms if t in ntext]
        # Frase exacta solo si la consulta tiene >= 2 palabras (una palabra suelta
        # no es "frase exacta"; cuenta como coincidencia de término).
        exact_phrase = len(phrase.split()) >= 2 and phrase in ntext
        score = len(matched) + (100 if exact_phrase else 0)
        if score > 0:
            scored.append((score, len(matched), exact_phrase, r, matched))
    scored.sort(key=lambda x: (-x[0], x[3]["doc_id"], x[3]["page"]))
    strong = [s for s in scored if s[2] or s[1] >= 2][:MAX_CITATIONS]
    weak = [s for s in scored if not s[2] and s[1] == 1][:2]
    return strong, weak, terms


def catalog_for_query(conn, query: str) -> list[dict]:
    nq = normalize(query)
    out = []
    for part in catalog_rows(conn):
        if normalize(part["part_number"]) in nq or normalize(part["standard"]) in nq:
            out.append(part)
    return out


def answer_retrieval(conn, query: str) -> dict:
    """§6.4 + §6.5 — Recuperación extractiva y regla de compatibilidad/mantenimiento."""
    compat = has_compat_keywords(query)
    strong, weak, terms = retrieve_pages(conn, query)
    matches = catalog_for_query(conn, query)

    if strong:
        citations = []
        for i, (_, _, _, r, matched) in enumerate(strong, start=1):
            anchor = matched[0] if matched else None
            citations.append(build_citation(r, r["page"], make_excerpt(r["text"], anchor), i))
        lines = ["Evidencia encontrada en documentos públicos indexados (extractos literales):", ""]
        for i, c in enumerate(citations, start=1):
            lines.append(f"> {c['excerpt']} [{i}]")
            lines.append(f"*Fuente: {c['doc_name']}, página {c['page']}.*")
            lines.append("")
        if matches:
            lines.append("**Referencias de catálogo relacionadas:**")
            lines.append("")
            for m in matches:
                lines.append(f"- **{m['part_number']}** ({m['standard']}) — {m['description']}")
        resp = new_response("VERIFIED", "\n".join(lines).rstrip())
        resp["citations"] = citations
        resp["catalog_matches"] = [contract_part(m) for m in matches]
        resp["follow_up_questions"] = [
            "¿Quieres abrir el PDF fuente para validar el extracto en su contexto?",
            "¿Necesitas acotar la consulta con un part number o norma concreta?",
        ]
        if compat:
            resp["unconfirmed"] = [
                "La respuesta se limita a extractos literales; el MVP no proporciona compatibilidades con aeronaves ni procedimientos de mantenimiento."
            ]
        return resp

    if compat:
        # §6.5 — sin cita literal: UNCONFIRMED obligatorio.
        resp = new_response(
            "UNCONFIRMED",
            "El MVP no proporciona compatibilidades con aeronaves ni procedimientos de "
            "mantenimiento. Solo se responde con el catálogo público semilla y extractos "
            "literales de PDFs públicos indexados, y no hay evidencia indexada para esta consulta.",
        )
        resp["unconfirmed"] = [
            "El MVP no proporciona compatibilidades con aeronaves ni procedimientos de mantenimiento."
        ]
        resp["follow_up_questions"] = [
            "¿Puedes reformular la consulta sobre una referencia de catálogo o norma pública?",
            "¿Dispones de un documento público indexable que contenga esa información?",
        ]
        resp["catalog_matches"] = [contract_part(m) for m in matches]
        return resp

    if weak:
        citations = []
        for i, (_, _, _, r, matched) in enumerate(weak, start=1):
            citations.append(build_citation(r, r["page"], make_excerpt(r["text"], matched[0]), i))
        lines = [
            "Coincidencia parcial en documentos públicos indexados (extractos literales):",
            "",
        ]
        for i, c in enumerate(citations, start=1):
            lines.append(f"> {c['excerpt']} [{i}]")
            lines.append(f"*Fuente: {c['doc_name']}, página {c['page']}.*")
            lines.append("")
        resp = new_response("PARTIAL_VALIDATE", "\n".join(lines).rstrip())
        resp["citations"] = citations
        resp["catalog_matches"] = [contract_part(m) for m in matches]
        resp["unconfirmed"] = [
            "Cobertura parcial: solo un término de la consulta coincide con el texto indexado; valida el resto contra la fuente original."
        ]
        resp["follow_up_questions"] = [
            "¿Puedes concretar la consulta (part number, norma, AWG, tamaño de carcasa)?",
            "¿Quieres subir un PDF público que cubra el resto de la consulta?",
        ]
        return resp

    # Sin coincidencias.
    resp = new_response(
        "UNCONFIRMED",
        "No hay evidencia indexada para esta consulta. El catálogo semilla y los PDFs "
        "públicos subidos no contienen texto que la respalde.\n\n"
        "Sugerencias: sube un PDF **público** (norma, catálogo de fabricante) para indexarlo, "
        "o concreta la consulta con un part number, norma o calibre (AWG).",
    )
    resp["catalog_matches"] = matches
    resp["unconfirmed"] = ["No hay documentos indexados que respalden esta consulta."]
    resp["follow_up_questions"] = [
        "¿Puedes indicar el part number exacto o la norma aplicable?",
        "¿Dispones de un PDF público que puedas subir para indexarlo?",
    ]
    return resp


@app.post("/ask")
def ask(body: AskRequest):
    query = body.query.strip()
    if not query:
        raise HTTPException(status_code=422, detail="El campo 'query' no puede estar vacío o contener solo espacios.")

    conn = db.get_conn()
    try:
        # 1) PN exacto
        pn = find_pn(query)
        part = None
        if pn:
            row = conn.execute("SELECT * FROM parts WHERE part_number = ?", (pn,)).fetchone()
            if row is not None:
                part = db.part_row_to_dict(row)
                part["description"] = row["description"]
        if part is not None:
            resp = answer_pn(conn, pn, part)
        # 2) Regla 100 pines (obligatoria)
        elif is_100_pins(query):
            resp = answer_100_pins(conn)
        else:
            # 3) Norma/familia incompleta
            fam = family_only(query)
            if fam:
                resp = answer_family(conn, fam)
            else:
                # 4) Recuperación textual + 5) compatibilidad/mantenimiento
                resp = answer_retrieval(conn, query)
    finally:
        conn.close()

    # 6) Guard final R4 + R5
    return finalize(resp)