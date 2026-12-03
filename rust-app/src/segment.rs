//! Remoción de fondo con inferencia ONNX real (ISNet) dentro de WebAssembly.
//!
//! El modelo NO va en el binario: se descarga desde el CDN de @imgly en chunks
//! y se pasa a `load_model`. La codificación PNG la hace el lado JS (igual que
//! en el retoque), así que aquí solo se devuelve RGBA con el alfa ya aplicado.

use std::cell::RefCell;
use std::io::Cursor;
use tract_onnx::prelude::*;
use wasm_bindgen::prelude::*;

const SIZE: usize = 1024;

thread_local! {
    static MODEL: RefCell<Option<RunnableModel<TypedFact, Box<dyn TypedOp>, TypedModel>>> =
        RefCell::new(None);
}

/// ToUint8 de ECMA-262 (asignación a `Uint8Array`): trunca hacia cero y luego
/// módulo 256. Es lo que hace la referencia con la máscara.
fn to_u8_trunc(v: f64) -> u8 {
    if !v.is_finite() {
        return 0;
    }
    v.trunc().rem_euclid(256.0) as u8
}

/// Mismo resize bilineal que `rt()` de la referencia, con salida `Uint8Array`
/// (por eso el resultado se trunca: `en()` devuelve `Uint8Array`, no Float32).
fn resize_u8(src: &[u8], in_w: usize, in_h: usize, out_w: usize, out_h: usize, ch: usize) -> Vec<u8> {
    let x_scale = in_w as f64 / out_w as f64;
    let y_scale = in_h as f64 / out_h as f64;
    let mut out = vec![0u8; out_w * out_h * ch];
    for oy in 0..out_h {
        let sy = oy as f64 * y_scale;
        let y1 = (sy.floor().max(0.0)) as usize;
        let y2 = (sy.ceil() as usize).min(in_h - 1);
        let n = sy - y1 as f64;
        for ox in 0..out_w {
            let sx = ox as f64 * x_scale;
            let x1 = (sx.floor().max(0.0)) as usize;
            let x2 = (sx.ceil() as usize).min(in_w - 1);
            let r = sx - x1 as f64;
            for c in 0..ch {
                let at = |yy: usize, xx: usize| src[(yy * in_w + xx) * ch + c] as f64;
                let he = at(y1, x1);
                let je = at(y1, x2);
                let t = at(y2, x1);
                let se = at(y2, x2);
                // Mismo agrupado y mismo orden de sumas que la expresión JS.
                let v = ((1.0 - r) * (1.0 - n)) * he
                    + ((r * (1.0 - n)) * je)
                    + (((1.0 - r) * n) * t)
                    + ((r * n) * se);
                out[(oy * out_w + ox) * ch + c] = to_u8_trunc(v);
            }
        }
    }
    out
}

/// `tn()` de la referencia: (v - 128) / 256 por canal RGB, en planos NCHW.
fn normalize(resized: &[u8]) -> Vec<f32> {
    let n = SIZE * SIZE;
    let mut out = vec![0f32; 3 * n];
    for i in 0..n {
        let c = i * 4;
        out[i] = ((resized[c] as f64 - 128.0) / 256.0) as f32;
        out[i + n] = ((resized[c + 1] as f64 - 128.0) / 256.0) as f32;
        out[i + 2 * n] = ((resized[c + 2] as f64 - 128.0) / 256.0) as f32;
    }
    out
}

/// Descarga el modelo ONNX (bytes completos) y lo deja listo para inferir.
/// Bloquea unos segundos: el llamador debe mostrar progreso.
#[wasm_bindgen]
pub fn load_model(bytes: &[u8]) -> Result<(), JsValue> {
    let err = |e: &dyn std::fmt::Debug| JsValue::from_str(&format!("modelo: {e:?}"));

    let parsed = tract_onnx::onnx()
        .model_for_read(&mut Cursor::new(bytes))
        .map_err(|e| err(&e))?;
    let optimized = parsed.into_optimized().map_err(|e| err(&e))?;
    let runnable = optimized.into_runnable().map_err(|e| err(&e))?;

    MODEL.with(|slot| *slot.borrow_mut() = Some(runnable));
    Ok(())
}

/// Quita el fondo: RGBA de entrada (w×h) → RGBA de salida con el alfa = máscara.
#[wasm_bindgen]
pub fn segment(rgba: &[u8], w: u32, h: u32) -> Result<Vec<u8>, JsValue> {
    let (w, h) = (w as usize, h as usize);
    if w == 0 || h == 0 || rgba.len() != w * h * 4 {
        return Err(JsValue::from_str("imagen RGBA invalida"));
    }

    MODEL.with(|slot| {
        let guard = slot.borrow();
        let model = match guard.as_ref() {
            Some(m) => m,
            None => return Err(JsValue::from_str("modelo no cargado")),
        };

        // 1) Resize a 1024×1024 (truncado, como la referencia).
        let resized = resize_u8(rgba, w, h, SIZE, SIZE, 4);
        // 2) Normalización → tensor [1,3,1024,1024].
        let input = normalize(&resized);
        let tensor = Tensor::from_shape(&[1usize, 3, SIZE, SIZE], &input)
            .map_err(|e| JsValue::from_str(&format!("tensor: {e:?}")))?;
        drop(input);

        // 3) Inferencia.
        let outputs = model
            .run(tvec!(tensor.into()))
            .map_err(|e| JsValue::from_str(&format!("inferencia: {e:?}")))?;
        let mask = outputs[0]
            .as_slice::<f32>()
            .map_err(|e| JsValue::from_str(&format!("salida: {e:?}")))?;

        // 4) Máscara → u8 (×255 con truncamiento, como `rn()`).
        let mut mask_u8 = vec![0u8; SIZE * SIZE];
        for (i, v) in mask.iter().enumerate() {
            mask_u8[i] = to_u8_trunc(*v as f64 * 255.0);
        }

        // 5) Máscara al tamaño original y composición (alpha = máscara).
        let mask_full = resize_u8(&mask_u8, SIZE, SIZE, w, h, 1);
        let mut out = rgba.to_vec();
        for (i, a) in mask_full.iter().enumerate() {
            out[i * 4 + 3] = *a;
        }
        Ok(out)
    })
}

#[cfg(test)]
mod tests {
    use super::*;

    #[test]
    fn resize_bilineal_2x2_a_4x4() {
        // Entrada 2x2 en escala de grises: (0,0)=0 (0,1)=128 (1,0)=64 (1,1)=192.
        let src = [0u8, 128, 64, 192];
        let out = resize_u8(&src, 2, 2, 4, 4, 1);
        let expected = [
            0u8, 64, 128, 128, //
            32, 96, 160, 160, //
            64, 128, 192, 192, //
            64, 128, 192, 192,
        ];
        assert_eq!(out, expected, "bilineal 2x2 -> 4x4 con truncado");
    }

    #[test]
    fn resize_trunca_como_uint8array() {
        // 0.5 -> trunc 0 (la referencia escribe en Uint8Array, no redondea).
        let src = [0u8, 1]; // 1x2 -> 1x4: escalado y=0.5, valores 0 y 1
        let out = resize_u8(&src, 1, 2, 1, 4, 1);
        assert_eq!(out, vec![0, 0, 1, 1], "truncado hacia cero");
    }

    #[test]
    fn to_u8_trunc_igual_que_uint8array() {
        assert_eq!(to_u8_trunc(255.9), 255);
        assert_eq!(to_u8_trunc(256.5), 0, "wrap modulo 256");
        assert_eq!(to_u8_trunc(-1.5), 255, "negativos: ToUint8");
        assert_eq!(to_u8_trunc(f64::NAN), 0);
        assert_eq!(to_u8_trunc(f64::INFINITY), 0);
    }

    #[test]
    fn normalize_planos_nchw() {
        let n = SIZE * SIZE;
        let mut resized = vec![0u8; n * 4];
        resized[0..8].copy_from_slice(&[0, 128, 255, 200, 10, 20, 30, 40]);
        let out = normalize(&resized);
        assert_eq!(out.len(), 3 * n);
        assert_eq!(out[0], -0.5f32); // (0-128)/256
        assert_eq!(out[1], -118.0 / 256.0); // píxel 2, canal R
        assert_eq!(out[n], 0.0); // (128-128)/256
        assert_eq!(out[n + 1], -108.0 / 256.0); // píxel 2, canal G
        assert_eq!(out[2 * n], 127.0 / 256.0); // (255-128)/256
        assert_eq!(out[2 * n + 1], -98.0 / 256.0); // píxel 2, canal B
    }
}
