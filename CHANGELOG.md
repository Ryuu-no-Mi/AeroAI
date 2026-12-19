# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/es/) y versionado semántico para el MVP de **AeroAI**.

## [Unreleased]
### Added
- `specs.md` con requisitos no negociables, esquema SQLite y contratos JSON.
- Configuración multiagente en `.opencode/agents/` (`architect`, `backend`, `frontend`, `qa`).
- Backend FastAPI + SQLite (`db.py`, `ingest.py`, `main.py`) con extracción en `pymupdf` y `pdfplumber`.
- Frontend React + Vite + Tailwind con layout de dos columnas, buscador rápido de PN, citas `[1]` clicables y panel de PDFs con aviso de páginas escaneadas.
- Indicador de salud del backend (`/health`) en la cabecera del frontend.

### Changed
- Degradación automática en `/ask` cuando `status == "VERIFIED"` no tiene citas (`PARTIAL_VALIDATE` o `UNCONFIRMED`).
- Normalización de `unconfirmed` como array de strings en todas las respuestas.

### Known Limitations
- Páginas escaneadas sin texto extraíble se marcan como `requiere OCR` (sin OCR automático en el MVP).
- Sin autenticación ni soporte de planos o datos de cliente.
