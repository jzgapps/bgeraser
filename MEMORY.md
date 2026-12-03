# MEMORY.md — Memoria del proyecto BG Eraser

> Leer completo ANTES de cualquier acción. Actualizar DESPUÉS de cada cambio (ver `AGENTS.md`).
> Idioma de trabajo con el usuario: **español**.

## Qué es
Aplicación para quitar fondos de imágenes y retocar fotos, en dos formas:
1. **Versión local (Flask + Python)** — `app.py`, usa el modelo `withoutbg` (ONNX local). Empaquetable como `.exe` con Electron.
2. **Versión web estática (GitHub Pages)** — `docs/index.html`, 100 % en el navegador (sin servidor).

## Datos clave
- Carpeta: `D:\Info Usuarios\SENA\Desktop\Apps REA\bgEraser`
- Repo: https://github.com/jzgapps/bgeraser (organización `jzgapps`, cuenta gh: `JZGSena`)
- Sitio publicado: https://jzgapps.github.io/bgeraser/ (GitHub Pages, rama `main`, carpeta `/docs`)
- Entorno: Windows x64, Python 3.14, Node v26.13, Electron 30.5.1.

## Estructura
| Ruta | Función |
|---|---|
| `app.py` | Servidor Flask: rutas `/`, `/process`, `/download/<f>`, `/health`, `/retouch`, `/download_retouch/<f>` |
| `templates/index.html` | Interfaz de la versión Flask |
| `main.js`, `preload.js` | Electron: arranca `python app.py`, espera `/health`, abre `http://127.0.0.1:5000` |
| `build.ps1` | Empaqueta Electron x64 → `dist/win-x64-unpacked/BG Eraser.exe` (sin electron-packager) |
| `start_server.bat` | Arranque manual del servidor Flask |
| `USUARIO_GUIA.txt` | Manual de usuario (español) |
| `docs/index.html` | Versión estática (GitHub Pages) |
| `docs/rust/` | Versión Rust/WASM (GitHub Pages, `/rust/`) — `pkg/` es el WASM compilado |
| `rust-app/` | Crate Rust (`wasm-bindgen`): retoque + remoción de fondo (tract) en WebAssembly |
| `spec/` | Especificación compartida entre las 3 implementaciones + tests |
| `MEMORY.md`, `AGENTS.md` | Memoria y reglas del agente (estándar `AGENTS.md`) |

## Historial de cambios
### 2026-11-12 — Reparación de la versión local
- **Error del .exe** (`Cannot find module ...dist-electron\main.js`): `package.json` apuntaba a `dist-electron/main.js` (no existe). Ahora `"main": "main.js"`.
- `main.js` cargaba `dist/index.html` (inexistente). Ahora arranca Python solo y carga `http://127.0.0.1:5000`.
- `electron-packager@17` **falla en silencio con Node 26** (extract-zip muere). Reemplazado por `build.ps1` (Expand-Archive del ZIP de Electron en caché `%LOCALAPPDATA%\electron\Cache`).
- Interfaz sin botón / "undefined": faltaba botón **Procesar**, `formatBytes` sin `return`, `droppedFiles` inexistente, lista de archivos duplicada, tarjetas de resultado ocultas (faltaba clase `visible`).
- Ruta `/process` no existía (404) → añadida (reutiliza `index()`).
- `WithoutBG` no definido → `withoutbg.WithoutBG.open_weights()` y modelo cacheado en `_get_model()`.
- Descarga de retoque daba 404 (`outputs/` vs `outputs_retouch/`) → ahora usa `download_file`.
- Probados por curl: modos `individual`, `batch`, `retouch` → `success: true`, descarga HTTP 200.

### 2026-11-30 — Versión estática y repositorio
- `preload.js` tenía error de sintaxis (comilla sin cerrar en `exposeInMainWorld('electron, {`) → corregido; `.exe` reconstruido.
- `package.json` limpiado (quitadas dependencias vite/electron-builder sin uso, versión 1.1.0, script `pack` → `build.ps1`). Eliminados `public/` y `package-lock.json`.
- Creada versión estática `docs/index.html`: quitar fondo con `@imgly/background-removal@1.7.0` (CDN jsdelivr, modelo desde `staticimgly.com`, CORS `*`) y retoque (brillo, contraste, saturación, sombras, luces altas) con Canvas. Modos Individual / Lote / Retoque.
- Creados `MEMORY.md`, `AGENTS.md`, `README.md`, `.gitignore`.

### 2026-11-30 — Migración a AGENTS.md
- Eliminado `AGENT.md`; todas las reglas viven ahora solo en `AGENTS.md` (estándar). Referencias actualizadas.
- Repo público `jzgapps/bgeraser` creado (commit inicial `052dce4`, rama `main`, 14 archivos de código).
- GitHub Pages activado (`main` → `/docs`); build `built` y https://jzgapps.github.io/bgeraser/ responde HTTP 200 con el botón Procesar.
- Para publicar cambios: editar `docs/`, `git add -A; git commit; git push` (Pages redepliega solo, ~30 s).

### 2026-11-30 — Diagnóstico y reparación del MCP `github` de OpenCode (entorno, no del proyecto)
- **Síntoma**: MCP `github` → `failed: Error POSTing to endpoint: bad request: Authorization header is badly formatted (HTTP 400)`.
- **Causa raíz**: el servicio en segundo plano de OpenCode (PID 25916, arrancado 00:20:42 por un proceso ya terminado) **no tenía** `GITHUB_PERSONAL_ACCESS_TOKEN` en su bloque de entorno, así que `"Authorization": "Bearer {env:GITHUB_PERSONAL_ACCESS_TOKEN}"` en `~/.config/opencode/opencode.json` se resolvía a cadena vacía → GitHub rechaza un `Bearer` sin credencial con ese mensaje exacto.
- **Pruebas hechas**: (1) matriz curl sin exponer el token: token real → 200; `Bearer` vacío → 400 idéntico al log; sin cabecera → 401 distinto; PAT falsa → 401 distinto. (2) Endpoint eco local + entrada MCP temporal: OpenCode envió `Bearer <EMPTY-CREDENTIALS>` mientras `{env:USERNAME}` sí se resolvía. (3) Lectura directa del entorno del proceso (PEB): token ausente en el servicio, presente (93 car.) en el cliente TUI → por eso `gh` funcionaba en terminales y solo fallaba el MCP.
- **Corrección aplicada**: `opencode service restart` desde un shell con el token → servicio nuevo PID 13484 (entorno con el token) → `opencode mcp list`: `✓ context7 ✓ github ✓ rea ✓ vercel` (antes `✗ github`).
- **Limpieza**: sonda temporal `zz-echo-probe` eliminada de la config (JSON verificado), servidor eco y archivos temporales borrados, variable de prueba de registro eliminada; la config global quedó idéntica al original.

### 2026-11-30 — Configuración global de OpenCode
- Añadida regla global en `~/.config/opencode/AGENTS.md`: en cada proyecto/carpeta modificada se debe crear (si falta) y mantener `AGENTS.md` y `MEMORY.md`.
- Eliminado el proveedor **APInex** de OpenCode: bloque `provider.apinex` y `model` por defecto (`apinex/free/glm-5.3-flash`) quitados de `opencode.json`, y su entrada borrada de `~/.local/share/opencode/auth.json`. Ahora OpenCode usa el modelo que se elija en la interfaz.
- Nota: `opencode.json` se reescribió con `ConvertTo-Json` (formato/indentación distintos, contenido igual salvo lo eliminado).

### 2026-12-03 — Puerto a Rust/WASM (Fases 0-2)
- **Decisiones del usuario**: Pages en `docs/rust/` (mismo repo, URL `/rust/`), inferencia ONNX **real** en Rust, versiones **Electron 1.2.0** y **Rust 0.1.0**.
- **Fase 0**: rama `rust` creada; `wasm-pack` 0.15.1 instalado como binario precompilado (el `.tar.gz` de GitHub trae un solo `wasm-pack.exe` en la raíz; `cargo install` tarda demasiado).
- **Fase 1**: crate `rust-app/` + `docs/rust/index.html` (UI reutilizada de `docs/index.html`, `<script type=module>` con glue wasm). `wasm-pack build --target web --out-dir ../docs/rust/pkg`. **Ojo**: `wasm-pack` crea un `.gitignore` dentro de `pkg/` que ignora todo — hay que borrarlo o Pages no sirve los archivos.
- **Fase 2**: retoque en Rust. Detectadas y corregidas **2 divergencias reales** frente al JS:
  1. JS hace `l = clamp(lum)/255` con el float **sin redondear**; mi Rust redondeaba antes (`to_u8_clamp(lum)`).
  2. JS opera en `f64` (doubles) y yo en `f32` → redondeos de borde distintos.
  - Ahora `apply_retouch` usa `f64` en todo, `clamp255()` sin redondear y `to_u8_clamp()` = ToUint8Clamp (redondeo al par).
- **Tests**: `cargo test` → 5/5. **`node spec/retouch_parity.mjs`** → 432 combinaciones de sliders × 926.208 bytes → `OK: Rust == JS bit a bit` (exit 0). Es el gate de paridad.
- Creado `spec/behavior.md` (fuente única de verdad: modos, rangos, fórmula, formatos) y `spec/fetch_model.ps1` (reensambla chunks del CDN).
- **Fase 3 (en curso)**: descubierto que `ort` **no** puede cargar modelos desde memoria en `wasm32-unknown-unknown` (`commit_from_memory` restringido) → elegido **`tract`** (soporte browser documentado).
  - Los chunks del modelo están en la **RAÍZ** de `dist/` (`new URL(chunk.name, publicPath)`), **no** en `models/...` (eso da 404).
  - Modelo por defecto de `@imgly` = `isnet_fp16` (**88.152.708 bytes**, 22 chunks); input `input` [1,3,1024,1024], output `output`.
  - Preprocesado extraído del JS: resize bilineal 1024² (sin preservar aspecto), luego `(v-128)/256` en planos NCHW; postproceso `máscara * 255`.
  - `isnet_quint8` = 42 MB, `isnet` (fp32) = 168 MB.

### 2026-12-03 — Puerto a Rust/WASM (Fase 3: inferencia ONNX real)
- **Elección de runtime** (medido con sondas nativas y WASM):
  | Modelo | Tamaño | Nativo | WASM (node) |
  |---|---|---|---|
  | `isnet_fp16` | 88 MB | **45,5 min** ❌ | no probado |
  | `isnet_quint8` | 42 MB | 53,1 s | 76,7 s ❌ |
  | `isnet` (fp32) | 176 MB | 17,5 s | **40,1 s** ✅ (elegido) |
  - `ort` descartado: `commit_from_memory` **no existe** en `wasm32-unknown-unknown` (confirmado vía docs).
  - `tract` sí funciona en wasm (compila con `RUSTFLAGS=-C target-feature=+simd128` y `getrandom` feature `js`).
  - **WASM solo es 1,4× más lento que el nativo** en tract (el cuello de botella es tract, no wasm).
- **Implementación**: `rust-app/src/segment.rs` (`load_model` + `segment`), replica el pipeline de `@imgly` (resize estirado 1024² **truncado** a u8, normalización NCHW `(v-128)/256`, máscara `ToUint8(v*255)`, resize de vuelta al original, alfa = máscara). Modelo NO versionado: se descarga del CDN en chunks (raíz de `dist/`) con caché `caches.open('bgeraser-model-v1')`.
- **Validación end-to-end en navegador real**: `test-bg.png` → `test-bg_sin_fondo.png`; fondo → alfa 0 (62,2 % transparente), sujeto → alfa 254; sin errores. La máscara **no** se puede comparar bit a bit con `@imgly` (runtime de inferencia distinto) → contrato IoU, documentado en `spec/behavior.md`.
- **Tests**: `cargo test` → **9/9** (5 retoque + 4 segmentación: bilineal 2×2→4×4 con valores calculados a mano, truncado TipoUint8, `ToUint8` de negativos/wrap/NaN, planos NCHW). `node spec/retouch_parity.mjs` sigue OK (926.208 bytes).
- WASM final: **10,5 MB** (`docs/rust/pkg/bgeraser_wasm_bg.wasm`); `load_model` bloquea ~2 s.
- Trampas: chunks del modelo en la **RAÍZ** de `dist/` (no `models/`); `en()` del bundle devuelve `Uint8Array` → el resize **trunca** (si no lo replicas, la máscara se desvía); `drop(mask)` sobre `&[f32]` no hace nada (warning).
- **No comprobado**: tiempo real en el navegador publicado (Pages, sin hilos) — medido en Node local (40 s); el `.exe`/Flask no se tocó en esta fase.

### 2026-12-03 — Puerto a Rust/WASM (Fase 4: paridad de modos + regla de doble cambio)
- **`AGENTS.md`**: añadida la regla 5 de **doble cambio** (toda funcionalidad nueva/corrección → las 3 implementaciones + `spec/behavior.md` + 1 test por lado: `tests/test_app.py` (pytest), `cargo test` (Rust), `spec/*.mjs`).
- **Creado `tests/test_app.py`** → **6/6 en ~4 min** (el test individual/batch carga el modelo local, ~50 s la primera vez): health, retouch neutro idéntico píxel a píxel (incluye alfa), brillo 2 → 220*2=255, alfa+sombras por el camino OpenCV, individual (alfa con transparencias y opacos) y batch de 2. Leen los archivos vía `download_url` (no hardcodean directorios).
- **3 bugs reales encontrados y corregidos en `app.py`** (los otros 2 lados ya cumplían el spec):
  1. **`retouch_image` perdía el camino OpenCV con RGBA**: `cvtColor(..., COLOR_RGB2BGR)` con 4 canales lanzaba excepción → fallback PIL (que no aplica sombras/luces). Ahora separa el alfa (`getchannel("A")`), procesa `[:, :, :3]` y `putalpha` al final.
  2. **Las sombras no hacían nunca nada**: `cv2.addWeighted(a, 1.0, b, 0.0, 0)` con `beta=0` descarta `b`. Ahora `beta=1.0` (suma `20·|shadows|` a los píxeles oscuros).
  3. **Sufijos divergentes del spec**: Flask generaba `_nobg`/`_retouch`/`<uuid>.png` (batch); ahora `_sin_fondo` y `_retoque` como el JS y el Rust (el template solo usa `download_url`, no depende de los nombres).
- `package.json` **1.1.0 → 1.2.0**; `rust-app` ya era 0.1.0.
- **No comprobado (entonces)**: el `.exe` empaquetado con estos cambios — verificado después en la Fase 6.

### 2026-12-03 — Puerto a Rust/WASM (Fases 5-6: publicación y releases)
- **Commits**: rama `rust` → commit `4b8e4cb` (20 archivos: `docs/rust/`, `rust-app/` sin `target/`, `spec/`, `tests/`, `app.py`, `package.json` 1.2.0, `AGENTS.md`, `.gitignore` con `rust-app/target/`) → fast-forward a `main` → **push a `origin/main` y `origin/rust`**.
- **Publicado**: `https://jzgapps.github.io/bgeraser/rust/` → HTTP 200, glue wasm en el HTML, `pkg/bgeraser_wasm_bg.wasm` con `application/wasm`; los 3 modos (Individual/Lote/Retoque) presentes. (404 inicial ~20 s: Pages aún construía.)
- **Releases creadas** (antes no había ninguna, `gh` autenticado como JZGSena):
  - `rust-v0.1.0`: zip 2,6 MB de `docs/rust/` (`%TEMP%\rust-v0.1.0.zip`).
  - `electron-v1.2.0`: `build.ps1` OK → `dist/win-x64-unpacked/` (254 MB, versión 1.2.0 verificada dentro) → zip con **`tar.exe -a -c`** = 103,7 MB (Compress-Archive puede fallar con paths largos de `node_modules`). Nota de la release documenta los 3 bugs corregidos.
- **`.exe` verificado**: arranca, `/health` → `{"status":"ok"}` y `/` → 200 con form en <4 s; proceso cerrado después. (Sin probar el flujo completo de quitar fondo en la ventana.)

## Decisiones y trampas conocidas
- GitHub Pages es estático: **no puede ejecutar Flask**; por eso existe `docs/` separado.
- `@imgly/background-removal` tiene licencia dual (AGPL / comercial). El repo es público.
- El `.exe` **requiere Python** + `pip install flask withoutbg pillow opencv-python` en la máquina.
- Primera carga del modelo local ~30-60 s; en la web, primera descarga del modelo ~40-80 MB.
- No usar `electron-packager` con Node 26. No usar `grep`/`head`/`sed` en PowerShell (no existen).
- `uploads/` y `outputs/` son datos temporales/del usuario: no se versionan (`.gitignore`).
- **OpenCode**: el servicio en segundo plano usa un *snapshot* del entorno del momento del arranque; si se crea/rota una variable (p. ej. `GITHUB_PERSONAL_ACCESS_TOKEN`) después, `{env:...}` en la config se resuelve vacío y el MCP falla con 400. Solución: `opencode service restart` **desde una terminal que ya tenga la variable**. No confundir con los shells de OpenCode, que sí ven el token (el TUI lo tiene).

## Pendiente / no verificado
- **Ventana Electron**: se verificó por HTTP que el `.exe` arranca (`/health` y `/` en 200) pero **no** se ejecutó a mano el flujo subir-imagen → quitar fondo → descargar en la ventana (riesgo: regresión del flujo completo de la UI de Flask; los endpoints sí están cubiertos por `pytest`).
- **Rendimiento real de `/rust/` en Pages**: los ~40 s por imagen se midieron en Node local; en el navegador publicado solo se cargó la página (riesgo: podría ser más lento en máquinas débiles; el modelo sí se descarga y cachea).
- HEIC no soportado en la versión estática (ni en la Rust).
- La máscara Rust vs `@imgly` no se comparó por IoU numérico (solo visual en2 imágenes): contrato de paridad de máscaras no cerrado con número.
- No se verificó el arranque automático del servicio de OpenCode tras reiniciar el equipo: si el proceso que lo relanza no tiene el token, el MCP `github` volverá a fallar igual (riesgo: repetir `opencode service restart` desde una terminal nueva).
