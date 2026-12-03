# BG Eraser — especificación de comportamiento compartida

Una sola fuente de verdad para las **dos** implementaciones.
Cambio funcional → actualizar este archivo **y** ambos lados (ver `AGENTS.md`).

| Implementación | Lado |
|---|---|
| Flask + Python (local / Electron) | `app.py` (`retouch_image`, `/process`, `/retouch`) |
| JavaScript (GitHub Pages) | `docs/index.html` (`retouchFile`, `run`) |
| Rust + WebAssembly (GitHub Pages `/rust/`) | `rust-app/src/lib.rs`, `docs/rust/index.html` |

## Modos

| Modo | id | Qué hace |
|---|---|---|
| Individual | `individual` | Una sola imagen → quita fondo |
| Lote | `batch` | Varias imágenes → quita fondo a todas |
| Retoque | `retouch` | Aplica los 5 ajustes, sin quitar fondo |

En `individual` solo se procesa el primer archivo válido.

## Rangos de los sliders de retoque

| Ajuste | id | min | max | step | neutro |
|---|---|---|---|---|---|
| Brillo | `brightness` | 0.5 | 2 | 0.05 | 1 |
| Contraste | `contrast` | 0.5 | 2 | 0.05 | 1 |
| Saturación | `saturation` | 0 | 2 | 0.05 | 1 |
| Sombras | `shadows` | -0.5 | 0.5 | 0.05 | 0 |
| Luces altas | `highlights` | -0.5 | 0.5 | 0.05 | 0 |

El valor neutro (1,1,1,0,0) **no debe cambiar ningún píxel**.

## Fórmula de retoque (JS y Rust deben coincidir bit a bit)

Por píxel RGBA, en `f64`, en este orden exacto:

```
r,g,b = canal * brightness
r,g,b = (v - 128) * contrast + 128
lum   = 0.299*r + 0.587*g + 0.114*b        // izquierda a derecha
r,g,b = lum + (v - lum) * saturation
l     = clamp(lum, 0, 255) / 255           // SIN redondear antes de dividir
lift  = l < 0.5 ? shadows * (1 - l*2) * 255 : highlights * (l*2 - 1) * 255
salida = ToUint8Clamp(v + lift)            // redondeo al par en empate
```

El canal alfa **nunca** se modifica.

> Nota: el lado Python (`retouch_image`) usa PIL/OpenCV y **no** es bit a bit
> idéntico; solo se le exige el rango, el neutro y que no pierda el alfa.
> Sus sombras/luces altas son aproximadas: sombras = `+20·|shadows|` a los
> píxeles con azul `< 128`; luces altas = dividir los de azul `> 200`.

## Archivos aceptados

`image/jpeg`, `image/png`, `image/webp`, `image/bmp` — máx. 50 MB por archivo.
(HEIC no soportado en la web.)

## Salida

Siempre **PNG**. Sufijo del nombre: `_sin_fondo` (modos individual/lote) o
`_retoque` (modo retoque).

## Remoción de fondo (motor de IA)

Tres implementaciones, un mismo contrato:

| Lado | Motor |
|---|---|
| Flask + Python | `withoutbg` (modelo local ONNX) |
| JavaScript | `@imgly/background-removal@1.7.0` (modelo `isnet_fp16` descargado) |
| Rust/WASM | `tract` + `isnet` (fp32, 168 MB) descargado del CDN |

**Contrato**: entrada RGBA → salida PNG con el canal alfa = máscara del sujeto.
Solo se exige que la máscara sea *equivalente* (IoU ≥ 0.95 entre motores), **no**
bit a bit: cada motor tiene su propio runtime de inferencia.

Pipeline que Rust/WASM replica de `@imgly` (fuente: bundle `lib.mjs`):

1. Resize **estirado** (sin preservar aspecto) a 1024×1024, bilineal, salida
   `Uint8Array` → el resultado se **trunca** hacia cero (no redondea).
2. Normalización por canal `(v - 128) / 256` en planos NCHW `[1,3,1024,1024]`.
3. Inferencia → salida `[1,1,1024,1024]` f32.
4. Máscara u8 = `ToUint8(v * 255)` (trunca + módulo 256).
5. Resize de la máscara de vuelta al tamaño original (mismo bilineal truncado)
   y se copia al canal alfa.

Descarga del modelo (lado JS): chunks en la **RAÍZ** de
`https://staticimgly.com/@imgly/background-removal-data/1.7.0/dist/`
(`resources.json` da `chunks[].name` + offsets); caché en
`caches.open('bgeraser-model-v1')`.

> `ort` (ONNX Runtime) **no** puede cargar modelos en `wasm32-unknown-unknown`
> (`commit_from_memory` no disponible) → por eso `tract`.
