"""AeroAI MVP — ingesta de PDFs (specs.md §7).

pymupdf (fitz) para texto por página; pdfplumber para tablas.
Detección de escaneadas (R3): texto strip < 20 chars Y >= 1 imagen -> requiere OCR.
Nunca se ejecuta OCR ni se inventa texto.
"""

import io
import json

import fitz  # pymupdf
import pdfplumber

MAX_PAGES = 500
MIN_TEXT_CHARS = 20


class IngestError(Exception):
    """Error de archivo que debe producir status FAILED con warning explicativo."""


def _tables_for_page(data: bytes, page_index: int) -> list:
    """Tablas de una página (0-based) con pdfplumber; nunca lanza."""
    try:
        with pdfplumber.open(io.BytesIO(data)) as pdf:
            if page_index >= len(pdf.pages):
                return []
            tables = pdf.pages[page_index].extract_tables() or []
            return tables
    except Exception:
        return []


def process_pdf(data: bytes) -> dict:
    """Analiza el contenido binario de un PDF (sin bloquear el archivo en disco).

    Devuelve dict con: status, pages_total, pages_indexed, tables_extracted,
    scanned_pages (1-based), warning, pages [(page_1based, text, tables_json)].
    Lanza IngestError para archivos que deben quedar FAILED (contadores 0).
    """
    try:
        doc = fitz.open(stream=data, filetype="pdf")
    except Exception as exc:
        raise IngestError(
            "No se pudo abrir el PDF (archivo corrupto o no es un PDF válido)."
        ) from exc

    try:
        if doc.needs_pass:
            raise IngestError("El PDF está protegido con contraseña; no se puede indexar.")
        pages_total = doc.page_count
        if pages_total == 0:
            raise IngestError("El PDF no contiene páginas.")
        if pages_total > MAX_PAGES:
            raise IngestError(f"El PDF supera el límite de {MAX_PAGES} páginas ({pages_total}).")

        indexed = []          # (page_1based, text, tables_json_str)
        scanned_pages = []    # 1-based
        empty_pages = []      # 1-based
        tables_extracted = 0

        for i in range(pages_total):
            page = doc.load_page(i)
            text = page.get_text() or ""
            page_no = i + 1
            if len(text.strip()) >= MIN_TEXT_CHARS:
                tables = _tables_for_page(data, i)
                tables_extracted += len(tables)
                indexed.append((page_no, text, json.dumps(tables, ensure_ascii=False)))
            elif len(page.get_images(full=True)) >= 1:
                # R3: escaneada -> requiere OCR; no se indexa ni se cita.
                scanned_pages.append(page_no)
            else:
                empty_pages.append(page_no)

        pages_indexed = len(indexed)

        if pages_indexed == 0 and not scanned_pages:
            raise IngestError("PDF sin texto extraíble.")

        if pages_indexed == 0 and scanned_pages:
            status = "OCR_REQUIRED"
        elif scanned_pages:
            status = "PARTIAL_OCR_NEEDED"
        else:
            status = "INDEXED"

        warnings = []
        if scanned_pages:
            nums = ", ".join(str(p) for p in scanned_pages)
            if len(scanned_pages) > 1:
                warnings.append(f"Páginas {nums} requieren OCR; no se simuló su lectura.")
            else:
                warnings.append(f"Página {nums} requiere OCR; no se simuló su lectura.")
        if empty_pages:
            nums = ", ".join(str(p) for p in empty_pages)
            label = "Páginas" if len(empty_pages) > 1 else "Página"
            warnings.append(f"{label} {nums} sin texto ni imágenes (vacías); no indexadas.")
        warning = " ".join(warnings) if warnings else None

        return {
            "status": status,
            "pages_total": pages_total,
            "pages_indexed": pages_indexed,
            "tables_extracted": tables_extracted,
            "scanned_pages": scanned_pages,
            "warning": warning,
            "pages": indexed,
        }
    finally:
        doc.close()