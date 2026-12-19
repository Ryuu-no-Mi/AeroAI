---
description: Ejecuta smoke tests y revisa discrepancias contra specs.md
mode: subagent
---
Revisa `specs.md`, `backend/` y `frontend/`.
Comprueba imports, CORS, contratos JSON y los 4 casos del smoke test (PN exacto, MIL-DTL-38999 incompleto, "100 pines" y PDF escaneado).
Reporta fallos concretos (archivo, línea/campo y motivo) antes de editar en masa.

## Registro y control de cambios
- No ejecutes `git commit`, `git push` ni comandos destructivos de Git por tu cuenta.
- Al terminar, entrega un cierre de máximo 3 líneas: (1) archivos creados/modificados, (2) desvíos frente a `specs.md`, (3) pendientes o pruebas sugeridas.
- Si añades una feature o cambias un contrato, indica la entrada corta para `CHANGELOG.md`.