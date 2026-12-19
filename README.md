# AeroAI (MVP)

Web pública sin login para consultar referencias aeronáuticas, analizar conectores y cableado, subir PDFs públicos y mostrar citas verificables. Desarrollada con **Spec-Driven Development (SDD)** y flujo multiagente en **OpenCode**.

> **Aviso legal y de seguridad:** Solo documentación pública. No subir planos ni datos de cliente.

## Reglas no negociables (`specs.md`)
- Prohibido inventar compatibilidades con aeronaves ni procedimientos de mantenimiento.
- Las páginas de PDF escaneadas sin texto extraíble se marcan como `requiere OCR` (sin simular lectura).
- Validación en backend: si `status == "VERIFIED"` y `citations` está vacío, se degrada a `PARTIAL_VALIDATE` o `UNCONFIRMED`.
- `unconfirmed` es siempre un array de strings.

## Estructura del proyecto

```text
AeroAI/
├── .gitignore
├── README.md
├── specs.md                  # fuente de verdad (SDD)
├── CHANGELOG.md              # Keep a Changelog
├── docs/
│   └── agent-log.md          # registro de actividad multiagente
├── .opencode/
│   └── agents/
│       ├── architect.md
│       ├── backend.md
│       ├── frontend.md
│       └── qa.md
├── backend/
│   ├── db.py
│   ├── ingest.py
│   ├── main.py
│   └── requirements.txt
├── frontend/
│   ├── src/
│   │   ├── api.ts            # contratos tipados, VITE_API_URL
│   │   └── components/       # chat, fuentes, citas, subida PDF
│   └── package.json
└── tests/
    ├── make_fixtures.py      # genera fixtures PDF (texto/escaneado/mixto)
    └── smoke_test.py         # smoke test integral specs §9 (27 checks)
```

## Arranque local

```powershell
# Backend (desde backend/) — http://localhost:8000
python -m venv .venv
.venv\Scripts\python.exe -m pip install -r requirements.txt
.venv\Scripts\python.exe -m uvicorn main:app --reload --port 8000

# Frontend (desde frontend/) — http://localhost:5173
npm.cmd install
Copy-Item .env.example .env
npm.cmd run dev
```

> En Windows, la política de ejecución de PowerShell puede bloquear `npm.ps1`/`Activate.ps1`: usa `npm.cmd` y el `python.exe` del venv directamente.

## Smoke test

```powershell
# Con el backend corriendo en :8000 (desde la raíz del repo)
backend\.venv\Scripts\python.exe tests\make_fixtures.py
backend\.venv\Scripts\python.exe tests\smoke_test.py
```