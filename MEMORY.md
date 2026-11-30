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

## Decisiones y trampas conocidas
- GitHub Pages es estático: **no puede ejecutar Flask**; por eso existe `docs/` separado.
- `@imgly/background-removal` tiene licencia dual (AGPL / comercial). El repo es público.
- El `.exe` **requiere Python** + `pip install flask withoutbg pillow opencv-python` en la máquina.
- Primera carga del modelo local ~30-60 s; en la web, primera descarga del modelo ~40-80 MB.
- No usar `electron-packager` con Node 26. No usar `grep`/`head`/`sed` en PowerShell (no existen).
- `uploads/` y `outputs/` son datos temporales/del usuario: no se versionan (`.gitignore`).

## Pendiente / no verificado
- Probar la ventana Electron manualmente (solo se verificó que el proceso corre y el título).
- Probar la versión estática en un navegador real (solo se validó: sintaxis JS, CDN, CORS del modelo y que el sitio publicado responde 200; no se ejecutó la IA en un navegador).
- HEIC no soportado en la versión estática.
