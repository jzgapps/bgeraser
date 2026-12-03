use wasm_bindgen::prelude::*;

mod segment;
pub use segment::{load_model, segment};

/// clamp() de la versión JS: acota a [0, 255] sin redondear (devuelve f64).
fn clamp255(v: f64) -> f64 {
    if v < 0.0 {
        0.0
    } else if v > 255.0 {
        255.0
    } else {
        v
    }
}

/// ToUint8Clamp de ECMA-262: redondea al entero más cercano y en empate (x.5)
/// usa el par. Uint8ClampedArray del canvas hace exactamente esto, y así el
/// resultado de Rust coincide bit a bit con la versión JS.
fn to_u8_clamp(v: f64) -> u8 {
    if v.is_nan() {
        return 0;
    }
    if v <= 0.0 {
        return 0;
    }
    if v >= 255.0 {
        return 255;
    }
    let f = v.floor();
    let d = v - f;
    let fi = f as i32;
    if d < 0.5 {
        f as u8
    } else if d > 0.5 {
        (f as u8) + 1
    } else if fi % 2 == 0 {
        f as u8
    } else {
        (f as u8) + 1
    }
}

/// Mismo orden de operaciones que `retouchFile` en docs/index.html, en f64
/// (JS usa doubles; con f32 los redondeos de borde divergen).
pub fn apply_retouch(
    rgba: &mut [u8],
    brightness: f64,
    contrast: f64,
    saturation: f64,
    shadows: f64,
    highlights: f64,
) {
    for px in rgba.chunks_exact_mut(4) {
        let mut r = px[0] as f64 * brightness;
        let mut g = px[1] as f64 * brightness;
        let mut b = px[2] as f64 * brightness;

        r = (r - 128.0) * contrast + 128.0;
        g = (g - 128.0) * contrast + 128.0;
        b = (b - 128.0) * contrast + 128.0;

        let lum = 0.299 * r + 0.587 * g + 0.114 * b;
        r = lum + (r - lum) * saturation;
        g = lum + (g - lum) * saturation;
        b = lum + (b - lum) * saturation;

        let l = clamp255(lum) / 255.0;
        let lift = if l < 0.5 {
            shadows * (1.0 - l * 2.0) * 255.0
        } else {
            highlights * (l * 2.0 - 1.0) * 255.0
        };

        px[0] = to_u8_clamp(r + lift);
        px[1] = to_u8_clamp(g + lift);
        px[2] = to_u8_clamp(b + lift);
    }
}

#[wasm_bindgen]
pub fn retouch(
    rgba: &[u8],
    brightness: f64,
    contrast: f64,
    saturation: f64,
    shadows: f64,
    highlights: f64,
) -> Vec<u8> {
    let mut out = rgba.to_vec();
    apply_retouch(&mut out, brightness, contrast, saturation, shadows, highlights);
    out
}

#[cfg(test)]
mod tests {
    use super::*;

    // Caso sin cambio: todos los parámetros en su valor neutro deben dejar el
    // píxel intacto (esto es lo que afirma el spec en ambos lados).
    #[test]
    fn neutro_no_cambia_nada() {
        let mut px = vec![10u8, 128, 250, 255];
        apply_retouch(&mut px, 1.0, 1.0, 1.0, 0.0, 0.0);
        assert_eq!(px, vec![10, 128, 250, 255]);
    }

    #[test]
    fn brillo_2_en_medio_da_255() {
        // 128 * 2 = 256 → recorte a 255, igual que Uint8ClampedArray
        let mut px = vec![128u8, 128, 128, 255];
        apply_retouch(&mut px, 2.0, 1.0, 1.0, 0.0, 0.0);
        assert_eq!(px[0], 255);
    }

    #[test]
    fn opacidad_no_se_toca() {
        let mut px = vec![0u8, 0, 0, 77];
        apply_retouch(&mut px, 1.5, 1.2, 1.1, 0.2, -0.2);
        assert_eq!(px[3], 77, "el canal alfa no debe modificarse");
    }

    #[test]
    fn sin_panico_con_valores_extremos() {
        let mut px = vec![0u8, 255, 128, 255];
        apply_retouch(&mut px, 2.0, 2.0, 2.0, 0.5, -0.5);
        apply_retouch(&mut px, 0.5, 0.5, 0.0, -0.5, 0.5);
    }

    // Empate x.5 → par: 0.5 redondea a 0, 1.5 a 2 (ToUint8Clamp).
    #[test]
    fn redondeo_empate_al_par() {
        let mut px = vec![1u8, 3, 5, 255];
        // 1 * 0.5 = 0.5 → 0 (par); 3 * 0.5 = 1.5 → 2 (par); 5 * 0.5 = 2.5 → 2 (par)
        apply_retouch(&mut px, 0.5, 1.0, 1.0, 0.0, 0.0);
        assert_eq!(&px[0..3], &[0, 2, 2]);
    }
}
