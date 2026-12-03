// Test de paridad: el retoque en Rust/WASM debe coincidir BIT A BIT con la
// referencia JS de docs/index.html (spec/behavior.md).
//
// Uso:  node spec/retouch_parity.mjs
import { readFileSync } from 'node:fs';
import { fileURLToPath, pathToFileURL } from 'node:url';
import { dirname, join } from 'node:path';

const here = dirname(fileURLToPath(import.meta.url));
const root = join(here, '..');

// --- Referencia JS: copia literal del bucle de `retouchFile` (docs/index.html)
const clamp = (v) => (v < 0 ? 0 : v > 255 ? 255 : v);
function refRetouch(d, p) {
  const out = new Uint8ClampedArray(d.length);
  out.set(d);
  for (let i = 0; i < out.length; i += 4) {
    let r = out[i] * p.brightness, g = out[i + 1] * p.brightness, b = out[i + 2] * p.brightness;
    r = (r - 128) * p.contrast + 128; g = (g - 128) * p.contrast + 128; b = (b - 128) * p.contrast + 128;
    const lum = (0.299 * r + 0.587 * g + 0.114 * b);
    r = lum + (r - lum) * p.saturation; g = lum + (g - lum) * p.saturation; b = lum + (b - lum) * p.saturation;
    const l = clamp(lum) / 255;
    const lift = l < 0.5 ? p.shadows * (1 - l * 2) * 255 : p.highlights * (l * 2 - 1) * 255;
    out[i] = clamp(r + lift); out[i + 1] = clamp(g + lift); out[i + 2] = clamp(b + lift);
  }
  return out;
}

// --- Módulo WASM
const glue = await import(pathToFileURL(join(root, 'docs/rust/pkg/bgeraser_wasm.js')).href);
const wasmBytes = readFileSync(join(root, 'docs/rust/pkg/bgeraser_wasm_bg.wasm'));
await glue.default(wasmBytes);
const rustRetouch = glue.retouch;

// --- Casos: neutro + rejilla de sliders + píxeles aleatorios (incluye bordes)
const sliderGrid = [];
for (const brightness of [0.5, 1, 1.5, 2])
  for (const contrast of [0.5, 1, 1.5, 2])
    for (const saturation of [0, 1, 2])
      for (const shadows of [-0.5, 0, 0.5])
        for (const highlights of [-0.5, 0, 0.5])
          sliderGrid.push({ brightness, contrast, saturation, shadows, highlights });

const edgePixels = [0, 1, 2, 63, 64, 127, 128, 129, 191, 192, 254, 255];
let seed = 12345;
const rnd = () => (seed = (seed * 1103515245 + 12345) & 0x7fffffff) / 0x7fffffff;

const px = [];
for (const v of edgePixels) px.push(v, 255 - v, (v * 7) & 255, 255, v, v, v, 200);
for (let i = 0; i < 512; i++)
  px.push(Math.floor(rnd() * 256), Math.floor(rnd() * 256), Math.floor(rnd() * 256), Math.floor(rnd() * 256));
const buf = new Uint8Array(px);

let checked = 0, bad = 0;
for (const p of sliderGrid) {
  const want = refRetouch(buf, p);
  const got = rustRetouch(buf, p.brightness, p.contrast, p.saturation, p.shadows, p.highlights);
  checked += buf.length;
  for (let i = 0; i < buf.length; i++) {
    if (want[i] !== got[i]) {
      if (bad < 5)
        console.error(`DIFERENCIA en byte ${i}: JS=${want[i]} Rust=${got[i]} con ${JSON.stringify(p)}`);
      bad++;
    }
  }
}

console.log(`combinaciones de sliders: ${sliderGrid.length}`);
console.log(`bytes comparados: ${checked}`);
console.log(bad === 0 ? 'OK: Rust == JS bit a bit' : `FALLO: ${bad} bytes distintos`);
process.exit(bad === 0 ? 0 : 1);
