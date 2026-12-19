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
├── specs.md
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
└── frontend/
    ├── src/
    │   └── api.ts
    └── package.json