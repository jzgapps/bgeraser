/* tslint:disable */
/* eslint-disable */

/**
 * Descarga el modelo ONNX (bytes completos) y lo deja listo para inferir.
 * Bloquea unos segundos: el llamador debe mostrar progreso.
 */
export function load_model(bytes: Uint8Array | number[]): void;

export function retouch(rgba: Uint8Array | number[], brightness: number, contrast: number, saturation: number, shadows: number, highlights: number): Uint8Array;

/**
 * Quita el fondo: RGBA de entrada (w×h) → RGBA de salida con el alfa = máscara.
 */
export function segment(rgba: Uint8Array | number[], w: number, h: number): Uint8Array;

export type InitInput = RequestInfo | URL | Response | BufferSource | WebAssembly.Module;

export interface InitOutput {
    readonly memory: WebAssembly.Memory;
    readonly load_model: (a: number, b: number) => [number, number];
    readonly retouch: (a: number, b: number, c: number, d: number, e: number, f: number, g: number) => [number, number];
    readonly segment: (a: number, b: number, c: number, d: number) => [number, number, number, number];
    readonly __wbindgen_exn_store: (a: number) => void;
    readonly __externref_table_alloc: () => number;
    readonly __wbindgen_externrefs: WebAssembly.Table;
    readonly __wbindgen_malloc: (a: number, b: number) => number;
    readonly __wbindgen_free: (a: number, b: number, c: number) => void;
    readonly __externref_table_dealloc: (a: number) => void;
    readonly __wbindgen_start: () => void;
}

export type SyncInitInput = BufferSource | WebAssembly.Module;

/**
 * Instantiates the given `module`, which can either be bytes or
 * a precompiled `WebAssembly.Module`.
 *
 * @param {{ module: SyncInitInput }} module - Passing `SyncInitInput` directly is deprecated.
 *
 * @returns {InitOutput}
 */
export function initSync(module: { module: SyncInitInput } | SyncInitInput): InitOutput;

/**
 * If `module_or_path` is {RequestInfo} or {URL}, makes a request and
 * for everything else, calls `WebAssembly.instantiate` directly.
 *
 * @param {{ module_or_path: InitInput | Promise<InitInput> }} module_or_path - Passing `InitInput` directly is deprecated.
 *
 * @returns {Promise<InitOutput>}
 */
export default function __wbg_init (module_or_path?: { module_or_path: InitInput | Promise<InitInput> } | InitInput | Promise<InitInput>): Promise<InitOutput>;
