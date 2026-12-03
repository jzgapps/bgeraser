# AGENTS.md — Reglas para agentes en este proyecto

## Obligatorio
1. **Antes de iniciar CUALQUIER acción** (leer, editar, ejecutar, publicar), lee `MEMORY.md` completo.
2. **Después de generar cualquier cambio** (código, config, empaquetado, publicación, decisiones), actualiza `MEMORY.md`:
   - añade una entrada fechada en "Historial de cambios",
   - registra decisiones/trampas nuevas y ajusta "Pendiente / no verificado".
3. Si el cambio toca `docs/`, haz commit y push a `main` para que GitHub Pages (`main` → `/docs`) se actualice, y anótalo en `MEMORY.md`.
4. Responde siempre en **español**.
5. **Regla de doble cambio**: toda funcionalidad nueva o corrección de comportamiento se implementa en **las tres** implementaciones (Flask `app.py`, web JS `docs/index.html`, web Rust `docs/rust/` + `rust-app/`), se actualiza `spec/behavior.md` (fuente única) y se añade **un test por lado**:
   - Flask: `pytest` (`tests/test_app.py`).
   - Rust: `cargo test` (`rust-app/src/`) y/o `wasm-pack test`.
   - JS/Rust web: gate en `spec/*.mjs` (ej. `node spec/retouch_parity.mjs`).
   - Excepción: cambios cosméticos (texto, estilo) y este archivo no requieren los 3 lados.

## Convenciones
- Entorno Windows + PowerShell: no hay `grep`, `head`, `sed`; usa `Select-String`, `Select-Object`, etc.
- Empaquetar el `.exe` solo con `build.ps1` (no `electron-packager`, falla con Node 26).
- Cambio mínimo: no añadir funciones ni abstracciones que no se hayan pedido.
- Verificar antes de afirmar (probar endpoints, `node --check`, `python -m py_compile`).
- No versionar `node_modules/`, `dist/`, `uploads/`, `outputs/`.
- Al terminar, indicar qué no se comprobó y el riesgo.
