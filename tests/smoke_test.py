"""Smoke test integral AeroAI contra specs.md §9 (casos a-h del plan QA).

Uso (backend ya arrancado en :8000, fixtures generados):
    backend\\.venv\\Scripts\\python.exe tests\\smoke_test.py

Solo stdlib. Verifica contratos JSON, guard R4, tipos R5, citas literales
contra SQLite, CORS y archivos inválidos. Sale con código 1 si hay FAIL.
"""

import json
import re
import sqlite3
import sys
import unicodedata
import urllib.error
import urllib.request
import uuid
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
BASE = "http://localhost:8000"
FIX = ROOT / "tests" / "fixtures"
DB = ROOT / "backend" / "aeroai.db"
UPLOADS = ROOT / "backend" / "uploads"
TMP = Path(r"C:\Users\jmonv\AppData\Local\Temp\opencode") / "aeroai_smoke"

RESULTS = []
ASK_RESPONSES = []  # todas las respuestas /ask para el check transversal f


def norm(s: str) -> str:
    return "".join(
        c for c in unicodedata.normalize("NFD", s) if unicodedata.category(c) != "Mn"
    ).lower()


def check(name: str, ok: bool, evidence: str = "") -> None:
    RESULTS.append((name, bool(ok), evidence))
    print(f"[{'PASS' if ok else 'FAIL'}] {name}" + (f" :: {evidence}" if evidence else ""))


def http(method, path, data=None, headers=None):
    req = urllib.request.Request(BASE + path, data=data, method=method)
    for k, v in (headers or {}).items():
        req.add_header(k, v)
    try:
        with urllib.request.urlopen(req, timeout=120) as r:
            return r.status, {k.lower(): v for k, v in r.headers.items()}, r.read()
    except urllib.error.HTTPError as e:
        return e.code, {k.lower(): v for k, v in e.headers.items()}, e.read()


def jget(path):
    s, _, b = http("GET", path)
    return s, json.loads(b)


def ask(query):
    s, _, b = http(
        "POST", "/ask", json.dumps({"query": query}).encode(),
        {"Content-Type": "application/json"},
    )
    body = json.loads(b)
    if s == 200:
        ASK_RESPONSES.append((query, body))
    return s, body


def upload(path=None, filename=None, content=None):
    boundary = uuid.uuid4().hex
    fname = filename or Path(path).name
    data = content if content is not None else Path(path).read_bytes()
    body = (
        f"--{boundary}\r\n"
        f'Content-Disposition: form-data; name="file"; filename="{fname}"\r\n'
        f"Content-Type: application/pdf\r\n\r\n"
    ).encode() + data + f"\r\n--{boundary}--\r\n".encode()
    s, _, b = http(
        "POST", "/upload", body,
        {"Content-Type": f"multipart/form-data; boundary={boundary}"},
    )
    return s, json.loads(b)


def types_ok(resp) -> bool:
    return (
        isinstance(resp.get("unconfirmed"), list)
        and all(isinstance(u, str) for u in resp["unconfirmed"])
        and all(isinstance(resp.get(k), list)
                for k in ("follow_up_questions", "catalog_matches", "citations"))
    )


def main() -> int:
    TMP.mkdir(parents=True, exist_ok=True)

    # -- Transversal: /health §5.1 ------------------------------------------
    s, h = jget("/health")
    check("health 200 + contrato §5.1",
          s == 200 and h == {"status": "ok", "service": "aeroai-backend",
                             "version": "0.1.0", "parts": 8, "documents": 0},
          f"HTTP {s} {json.dumps(h, ensure_ascii=False)}")

    # -- a) PN exacto --------------------------------------------------------
    s, sr = jget("/search?q=D38999/26WB35PN")
    expected_row = {
        "part_number": "D38999/26WB35PN",
        "standard": "MIL-DTL-38999",
        "category": "circular_connector",
        "manufacturers": ["Amphenol Aerospace", "TE Connectivity", "Glenair"],
        "datasheet_status": "PUBLIC",
        "doc_id": None,
    }
    row_ok = (s == 200 and sr.get("total", 0) >= 1
              and any(r == expected_row for r in sr.get("results", [])))
    check("a1 /search PN exacto: total>=1 y fila exacta §4.1", row_ok,
          f"HTTP {s} total={sr.get('total')} results={json.dumps(sr.get('results'), ensure_ascii=False)}")

    s, sr2 = jget("/search?q=d38999/26wb35pn")
    check("a1b /search case-insensitive", s == 200 and sr2.get("total", 0) >= 1,
          f"total={sr2.get('total')}")

    s, a = ask("D38999/26WB35PN")
    pn_in_matches = any(m.get("part_number") == "D38999/26WB35PN"
                        for m in a.get("catalog_matches", []))
    never_verified_empty = not (a.get("status") == "VERIFIED" and not a.get("citations"))
    check("a2 /ask PN sin docs: PARTIAL_VALIDATE, PN en catalog_matches, nunca VERIFIED sin citas",
          s == 200 and a.get("status") == "PARTIAL_VALIDATE" and pn_in_matches
          and a.get("citations") == [] and never_verified_empty,
          f"status={a.get('status')} citations={len(a.get('citations', []))} "
          f"unconfirmed={json.dumps(a.get('unconfirmed'), ensure_ascii=False)}")
    check("a3 unconfirmed §6.1 exacto",
          "Sin documento fuente indexado para este PN; sube un PDF público para obtener citas verificables."
          in a.get("unconfirmed", []),
          json.dumps(a.get("unconfirmed"), ensure_ascii=False))

    # -- b) Norma incompleta ---------------------------------------------------
    s, b = ask("MIL-DTL-38999")
    fam_pns = {m.get("part_number") for m in b.get("catalog_matches", [])}
    expected_fam = {"D38999/26WB35PN", "D38999/20WB35PN", "D38999/24WB35PN"}
    ans_n = norm(b.get("answer_markdown", ""))
    no_fabricated = not any(k in ans_n for k in ("boeing", "airbus", "compatible con el avion", "compatibilidad con aeronaves confirmada"))
    check("b /ask MIL-DTL-38999: PARTIAL_VALIDATE + familia + follow-ups + sin compat inventadas",
          s == 200 and b.get("status") == "PARTIAL_VALIDATE"
          and expected_fam <= fam_pns
          and len(b.get("follow_up_questions", [])) > 0 and no_fabricated,
          f"status={b.get('status')} pns={sorted(fam_pns)} follow_ups={json.dumps(b.get('follow_up_questions'), ensure_ascii=False)}")

    # -- c) 100 pines ----------------------------------------------------------
    s, c = ask("quiero un conector circular de 100 pines")
    ans_n = norm(c.get("answer_markdown", ""))
    explains = ("100 contactos no es un estandar unico simple" in ans_n
                and "densidad" in ans_n and "particion" in ans_n and "rectangular" in ans_n)
    fu = norm(" ".join(c.get("follow_up_questions", [])))
    covers = all(k in fu for k in ("awg", "corriente", "sellado", "emi"))
    unc_ok = (isinstance(c.get("unconfirmed"), list) and len(c["unconfirmed"]) > 0
              and all(isinstance(u, str) for u in c["unconfirmed"])
              and "Arreglo de inserto para 100 contactos no verificado contra las tablas de MIL-DTL-38999."
              in c["unconfirmed"])
    check("c /ask 100 pines: PARTIAL_VALIDATE + explicación + AWG/corriente/sellado/EMI + unconfirmed",
          s == 200 and c.get("status") == "PARTIAL_VALIDATE" and explains and covers and unc_ok,
          f"status={c.get('status')} explains={explains} covers={covers} "
          f"follow_ups={json.dumps(c.get('follow_up_questions'), ensure_ascii=False)}")

    # -- d) PDFs escaneado / mixto / texto -------------------------------------
    s, esc = upload(FIX / "escaneado.pdf")
    w = norm(esc.get("warning") or "")
    check("d1 escaneado.pdf: OCR_REQUIRED, indexed 0, scanned [1,2], warning OCR+no simulación",
          s == 200 and esc.get("status") == "OCR_REQUIRED"
          and esc.get("pages_indexed") == 0 and esc.get("scanned_pages") == [1, 2]
          and "ocr" in w and "no se simulo" in w,
          json.dumps(esc, ensure_ascii=False))

    s, mix = upload(FIX / "mixto.pdf")
    check("d2 mixto.pdf: PARTIAL_OCR_NEEDED, scanned [2], indexed 1",
          s == 200 and mix.get("status") == "PARTIAL_OCR_NEEDED"
          and mix.get("scanned_pages") == [2] and mix.get("pages_indexed") == 1,
          json.dumps(mix, ensure_ascii=False))

    s, tex = upload(FIX / "texto.pdf")
    check("d3 texto.pdf: INDEXED, indexed 2, tables>=1, scanned []",
          s == 200 and tex.get("status") == "INDEXED"
          and tex.get("pages_indexed") == 2 and tex.get("tables_extracted", 0) >= 1
          and tex.get("scanned_pages") == [],
          json.dumps(tex, ensure_ascii=False))

    # -- e) Citas reales ---------------------------------------------------------
    s, e = ask("D38999/26WB35PN")
    cits = e.get("citations", [])
    verified_ok = (e.get("status") == "VERIFIED") == (len(cits) > 0) and e.get("status") == "VERIFIED"
    check("e1 /ask PN con texto.pdf: VERIFIED solo con citas no vacías",
          s == 200 and verified_ok,
          f"status={e.get('status')} n_citations={len(cits)}")

    conn = sqlite3.connect(f"file:{DB}?mode=ro", uri=True)
    literal_ok, url_ok, page_ok, ids_ok, len_ok = True, True, True, True, True
    scanned_set = set()
    for did, sp in conn.execute("SELECT doc_id, scanned_pages FROM documents"):
        for p in json.loads(sp):
            scanned_set.add((did, p))
    evidence = []
    for i, cit in enumerate(cits, start=1):
        row = conn.execute("SELECT text FROM pages WHERE doc_id=? AND page=?",
                           (cit["doc_id"], cit["page"])).fetchone()
        lit = row is not None and cit["excerpt"] in row[0]
        literal_ok &= lit
        ids_ok &= cit["id"] == f"c{i}"
        page_ok &= isinstance(cit["page"], int) and cit["page"] >= 1
        url_ok &= cit["source_url"] == f"/documents/{cit['doc_id']}/file#page={cit['page']}"
        len_ok &= len(cit["excerpt"]) <= 300
        evidence.append(f"{cit['id']} doc={cit['doc_name']} p{cit['page']} literal={lit}")
    check("e2 citations[].excerpt es texto LITERAL de pages.text (verificado en BD)",
          len(cits) > 0 and literal_ok, "; ".join(evidence))
    check("e3 ids c1..cn, page 1-based, source_url /documents/{id}/file#page=N, excerpt<=300",
          ids_ok and page_ok and url_ok and len_ok,
          f"ids={ids_ok} page={page_ok} url={url_ok} len={len_ok}")

    no_scanned_cites = all((cit["doc_id"], cit["page"]) not in scanned_set for cit in cits)
    no_esc_cites = all(cit["doc_id"] != esc.get("doc_id") for cit in cits)
    check("e4 /ask no cita páginas escaneadas (§9.4, R3)",
          no_scanned_cites and no_esc_cites,
          f"scanned_set={sorted(scanned_set)} citas_docs={[(c['doc_name'], c['page']) for c in cits]}")

    markers = {int(m) for m in re.findall(r"\[(\d+)\]", e.get("answer_markdown", ""))}
    check("e5 marcadores [n] del markdown dentro de rango de citations",
          len(cits) > 0 and markers and max(markers) <= len(cits),
          f"markers={sorted(markers)} n_citations={len(cits)}")

    s, docs = jget("/documents")
    dl = docs.get("documents", [])
    names = [d["doc_name"] for d in dl]
    check("e6 GET /documents lista los 3 docs, más reciente primero",
          s == 200 and len(dl) == 3 and names[0] == "texto.pdf"
          and {"escaneado.pdf", "mixto.pdf", "texto.pdf"} == set(names),
          f"orden={names}")

    did = tex["doc_id"]
    s, hh, body = http("GET", f"/documents/{did}/file")
    check("e7 GET /documents/{id}/file: application/pdf inline + %PDF",
          s == 200 and hh.get("content-type", "").startswith("application/pdf")
          and "inline" in hh.get("content-disposition", "") and body[:4] == b"%PDF",
          f"HTTP {s} ct={hh.get('content-type')} cd={hh.get('content-disposition')}")

    s, _, _ = http("GET", "/documents/00000000000000000000000000000000/file")
    check("e8 doc_id inexistente -> 404", s == 404, f"HTTP {s}")

    # -- f) Guard R4 y tipos ------------------------------------------------------
    s, comp = ask("compatibilidad del D38999 con el avión X")
    check("f1 consulta compatibilidad aeronave -> UNCONFIRMED",
          s == 200 and comp.get("status") == "UNCONFIRMED"
          and "El MVP no proporciona compatibilidades con aeronaves ni procedimientos de mantenimiento."
          in comp.get("unconfirmed", []),
          f"status={comp.get('status')} unconfirmed={json.dumps(comp.get('unconfirmed'), ensure_ascii=False)}")

    all_types = all(types_ok(r) for _, r in ASK_RESPONSES)
    check("f2 R5: en TODAS las respuestas /ask unconfirmed string[] y arrays correctos",
          all_types, f"{len(ASK_RESPONSES)} respuestas /ask verificadas")

    s1, _, _ = http("POST", "/ask", json.dumps({"query": ""}).encode(),
                    {"Content-Type": "application/json"})
    s2, _, _ = http("POST", "/ask", json.dumps({"query": "   "}).encode(),
                    {"Content-Type": "application/json"})
    check("f3 query vacía / solo espacios -> 422", s1 == 422 and s2 == 422,
          f"''={s1} '   '={s2}")

    # -- g) CORS -------------------------------------------------------------------
    s, hh, _ = http("OPTIONS", "/ask", headers={
        "Origin": "http://localhost:5173",
        "Access-Control-Request-Method": "POST",
        "Access-Control-Request-Headers": "content-type",
    })
    acao = hh.get("access-control-allow-origin", "")
    acam = hh.get("access-control-allow-methods", "")
    check("g1 preflight OPTIONS /ask Origin localhost:5173",
          s == 200 and acao == "http://localhost:5173" and "POST" in acam,
          f"HTTP {s} allow-origin={acao} allow-methods={acam}")
    s, hh, _ = http("OPTIONS", "/ask", headers={
        "Origin": "http://127.0.0.1:5173",
        "Access-Control-Request-Method": "POST",
    })
    check("g2 preflight Origin 127.0.0.1:5173",
          s == 200 and hh.get("access-control-allow-origin") == "http://127.0.0.1:5173",
          f"allow-origin={hh.get('access-control-allow-origin')}")

    # -- h) Archivo inválido ---------------------------------------------------------
    txt = TMP / "invalido.txt"
    txt.write_text("esto no es un pdf, es texto plano de prueba", encoding="utf-8")
    s, inv = upload(txt)
    check("h1 .txt -> FAILED + warning + contadores 0",
          s == 200 and inv.get("status") == "FAILED" and bool(inv.get("warning"))
          and inv.get("pages_total") == 0 and inv.get("pages_indexed") == 0
          and inv.get("tables_extracted") == 0 and inv.get("scanned_pages") == [],
          json.dumps(inv, ensure_ascii=False))

    s, cor = upload(filename="corrupto.pdf",
                    content=b"%PDF-1.5\n" + bytes(range(256)) * 8 + b"\n%%EOF")
    check("h2 PDF corrupto -> FAILED + warning + contadores 0",
          s == 200 and cor.get("status") == "FAILED" and bool(cor.get("warning"))
          and cor.get("pages_total") == 0 and cor.get("pages_indexed") == 0
          and cor.get("tables_extracted") == 0 and cor.get("scanned_pages") == [],
          json.dumps(cor, ensure_ascii=False))

    n_docs = conn.execute("SELECT COUNT(*) FROM documents").fetchone()[0]
    n_files = len(list(UPLOADS.glob("*.pdf")))
    check("h3 uploads fallidos no dejan filas ni archivos (solo 3 docs válidos)",
          n_docs == 3 and n_files == 3, f"documents={n_docs} uploads_files={n_files}")

    # -- extras §5.2 ------------------------------------------------------------------
    s, empty = jget("/search?q=")
    check("x1 /search q vacío -> total 0, results []",
          s == 200 and empty.get("total") == 0 and empty.get("results") == [],
          json.dumps(empty, ensure_ascii=False))

    conn.close()

    fails = [r for r in RESULTS if not r[1]]
    print("\n=== RESUMEN ===")
    for name, ok, _ in RESULTS:
        print(f"{'PASS' if ok else 'FAIL'}  {name}")
    print(f"\n{len(RESULTS) - len(fails)}/{len(RESULTS)} PASS")
    return 1 if fails else 0


if __name__ == "__main__":
    sys.exit(main())
