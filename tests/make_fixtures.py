"""Genera fixtures PDF para el smoke test de AeroAI (specs.md §9).

Uso (con el venv del backend, que ya incluye pymupdf):
    backend\\.venv\\Scripts\\python.exe tests\\make_fixtures.py

Salida en tests/fixtures/:
  - texto.pdf     : 2 páginas con capa de texto (INDEXED esperado).
  - escaneado.pdf : las mismas páginas renderizadas como imagen, SIN texto (OCR_REQUIRED).
  - mixto.pdf     : página 1 con texto + página 2 escaneada (PARTIAL_OCR_NEEDED).

Contenido original de prueba, nivel divulgativo público. Sin datos de cliente.
"""

from pathlib import Path

import fitz  # pymupdf

HERE = Path(__file__).resolve().parent
OUT = HERE / "fixtures"

PAGE1 = """MIL-DTL-38999 - Resumen publico (documento de prueba AeroAI)

Esta especificacion define conectores circulares de alta densidad con
acoplamiento de bayoneta y sellado ambiental, usados en aplicaciones
aeroespaciales. Se organiza en Series I, II y III.

Los arreglos de inserto (disposicion de contactos) se definen por tamano
de carcasa en las tablas de la norma. La cantidad de contactos depende
del inserto elegido; no existe un "conector de 100 pines" unico.

Ejemplo de designacion: D38999/26WB35PN
  /26  -> clavija (plug) Serie III
  B    -> tamano de carcasa B
  35   -> arreglo de inserto 35
  P    -> contactos pin (macho)
  N    -> polarizacion normal

Documento de prueba generado para validar la indexacion. No es una
publicacion oficial ni sustituye a la norma vigente.
"""

PAGE2 = """MIL-W-22759 y AS568 - Referencias publicas (prueba AeroAI)

MIL-W-22759 cubre cable electrico aeronautico. Ejemplo: M22759/16-22-9
(hoja /16, calibre AWG 22, codigo de color 9 = blanco). La construccion
y los ratings se consultan en la hoja de norma correspondiente.

AS568 define dimensiones estandar de juntas toricas (O-rings), p. ej.
AS568-214. El material del compuesto se selecciona segun la aplicacion.

Tabla de ejemplo (para probar pdfplumber):
"""

TABLE_ROWS = [
    ["Referencia", "Norma", "Tipo"],
    ["D38999/26WB35PN", "MIL-DTL-38999", "Conector circular"],
    ["M22759/16-22-9", "MIL-W-22759", "Cable AWG 22"],
    ["AS568-214", "AS568", "Junta torica"],
]


def build_text_pdf(path: Path) -> None:
    doc = fitz.open()
    for text in (PAGE1, PAGE2):
        page = doc.new_page(width=612, height=792)
        page.insert_textbox(fitz.Rect(50, 50, 562, 742), text, fontsize=11, fontname="helv")

    # Tabla simple con lineas en la pagina 2 para que pdfplumber la detecte.
    page = doc[1]
    x0, y0, col_w, row_h = 50, 420, 170, 24
    for r, row in enumerate(TABLE_ROWS):
        for c, cell in enumerate(row):
            page.insert_text((x0 + c * col_w + 6, y0 + r * row_h + 16), cell, fontsize=9, fontname="helv")
    width, height = col_w * 3, row_h * len(TABLE_ROWS)
    for r in range(len(TABLE_ROWS) + 1):
        page.draw_line((x0, y0 + r * row_h), (x0 + width, y0 + r * row_h))
    for c in range(4):
        page.draw_line((x0 + c * col_w, y0), (x0 + c * col_w, y0 + height))
    doc.save(path)
    doc.close()


def render_page_image(src: fitz.Document, index: int) -> bytes:
    pix = src[index].get_pixmap(dpi=150)
    return pix.tobytes("png")


def build_scanned_pdf(src_path: Path, out_path: Path) -> None:
    src = fitz.open(src_path)
    doc = fitz.open()
    for i in range(len(src)):
        img = render_page_image(src, i)
        page = doc.new_page(width=612, height=792)
        page.insert_image(page.rect, stream=img)
    doc.save(out_path)
    doc.close()
    src.close()


def build_mixed_pdf(src_path: Path, out_path: Path) -> None:
    src = fitz.open(src_path)
    doc = fitz.open()
    p1 = doc.new_page(width=612, height=792)
    p1.insert_textbox(fitz.Rect(50, 50, 562, 742), PAGE1, fontsize=11, fontname="helv")
    img = render_page_image(src, 1)
    p2 = doc.new_page(width=612, height=792)
    p2.insert_image(p2.rect, stream=img)
    doc.save(out_path)
    doc.close()
    src.close()


def main() -> None:
    OUT.mkdir(parents=True, exist_ok=True)
    texto = OUT / "texto.pdf"
    build_text_pdf(texto)
    build_scanned_pdf(texto, OUT / "escaneado.pdf")
    build_mixed_pdf(texto, OUT / "mixto.pdf")
    print(f"Fixtures generados en {OUT}: texto.pdf, escaneado.pdf, mixto.pdf")


if __name__ == "__main__":
    main()
