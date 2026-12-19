# Changelog

Formato basado en [Keep a Changelog](https://keepachangelog.com/es/) y versionado semántico para el MVP de **AeroAI**.

## [Unreleased]
### Added
- `specs.md` con requisitos no negociables, esquema SQLite y contratos JSON.
- Configuración multiagente en `.opencode/agents/` (`architect`, `backend`, `frontend`, `qa`).
- Backend FastAPI + SQLite (`db.py`, `ingest.py`, `main.py`) con extracción en `pymupdf` y `pdfplumber`.
- Frontend React + Vite + Tailwind con layout de dos columnas, buscador rápido de PN, citas `[1]` clicables y panel de PDFs con aviso de páginas escaneadas.
- Indicador de salud del backend (`/health`) en la cabecera del frontend.
- `tests/smoke_test.py`: smoke test integral de specs §9 (27 checks, casos a–h) y fixtures PDF en `tests/fixtures/`.

### Fixed
- `/ask`: stopwords funcionales ausentes (`el`, `la`, `lo`, `un`, `de`, `en`, `su`, `sus`, `es`, `al`) provocaban coincidencias "fuertes" espurias por subcadena y `VERIFIED` en consultas de compatibilidad con aeronaves sin evidencia real (specs §6.5 → ahora `UNCONFIRMED`).
- `/upload`: concordancia del warning de OCR en singular ("Página 2 requiere OCR; no se simuló su lectura.").

### Changed
- Degradación automática en `/ask` cuando `status == "VERIFIED"` no tiene citas (`PARTIAL_VALIDATE` o `UNCONFIRMED`).
- Normalización de `unconfirmed` como array de strings en todas las respuestas.

### Known Limitations
- Páginas escaneadas sin texto extraíble se marcan como `requiere OCR` (sin OCR automático en el MVP).
- Sin autenticación ni soporte de planos o datos de cliente.
