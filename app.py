#!/usr/bin/env python3
"""Local Web Application for Background Removal & Photo Retouching using withoutbg."""

import os
import uuid
import tempfile
from pathlib import Path
from flask import (
    Flask, render_template, request, jsonify, 
    send_file, abort, flash, redirect, url_for
)
from PIL import Image, ImageEnhance, ImageFilter
import withoutbg
import cv2
import numpy as np

app = Flask(__name__)
app.secret_key = "bg-eraser-local-2026"

# Setup directories
BASE_DIR = Path(__file__).parent
UPLOAD_DIR = BASE_DIR / "uploads"
OUTPUT_DIR = BASE_DIR / "outputs"
MAX_FILES = 10
MAX_FILE_SIZE = 50 * 1024 * 1024  # 50MB

# Create directories if they don't exist
UPLOAD_DIR.mkdir(exist_ok=True)
OUTPUT_DIR.mkdir(exist_ok=True)


def allowed_file(filename):
    """Check if file extension is allowed."""
    ext = Path(filename).suffix.lower()
    return ext in {".jpg", ".jpeg", ".png", ".heic", ".HEIC", ".webp", ".bmp", ".tif", ".tiff"}


# El modelo ONNX pesa ~1.5 GB: se carga una sola vez y se reutiliza
_model = None


def _get_model():
    global _model
    if _model is None:
        _model = withoutbg.WithoutBG.open_weights()
    return _model


def remove_background(image_path: str, output_path: str):
    """Remove background from an image using withoutbg local model."""
    try:
        model = _get_model()
        result = model.remove_background(image_path)
        if result is None:
            raise ValueError("No result returned from background removal")
        # result is a PIL Image in RGBA mode
        result.save(output_path, "PNG")
        return True
    except Exception as e:
        print(f"Error removing background from {image_path}: {e}")
        return False


def remove_background_batch(image_paths: list, output_dir: Path):
    """Remove background from multiple images using withoutbg batch mode."""
    try:
        model = _get_model()
        # batch process - each image is processed individually but model loaded once
        results = []
        for img_path in image_paths:
            result = model.remove_background(img_path)
            if result is not None:
                # Sufijo del contrato (spec/behavior.md): _sin_fondo, siempre .png
                final_path = output_dir / f"{Path(img_path).stem}_sin_fondo.png"
                result.save(str(final_path), "PNG")
                results.append(str(final_path))
            else:
                results.append(None)
        return results
    except Exception as e:
        print(f"Error in batch processing: {e}")
        return [None] * len(image_paths)


def retouch_image(image_path: str, output_path: str, brightness: float = 1.0, 
                  contrast: float = 1.0, saturation: float = 1.0, shadows: float = 0.0,
                  highlights: float = 0.0) -> bool:
    """
    Apply professional photo retouching adjustments to an image.
    
    Adjustments include:
    - Brightness: overall lightness
    - Contrast: difference between light and dark areas
    - Saturation: color intensity
    - Shadows: lift shadow details
    - Highlights: recover highlight details
    
    Uses PIL for color adjustments and OpenCV for tone mapping.
    """
    try:
        # Load image with PIL
        pil_img = Image.open(image_path).convert("RGBA")
        alpha = pil_img.getchannel("A")   # OpenCV solo acepta 3 canales

        # Convert to numpy array for OpenCV processing
        img_np = np.array(pil_img)[:, :, :3]
        img_bgr = cv2.cvtColor(img_np, cv2.COLOR_RGB2BGR)
        
        # Apply brightness adjustment
        if brightness != 1.0:
            img_bgr = cv2.convertScaleAbs(img_bgr, alpha=brightness, beta=0)
        
        # Apply contrast adjustment
        if contrast != 1.0:
            img_bgr = cv2.convertScaleAbs(img_bgr, alpha=contrast, beta=0)
        
        # Apply saturation adjustment (convert to HSV, adjust S, convert back)
        if saturation != 1.0:
            img_hsv = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2HSV)
            img_hsv = img_hsv.astype(float)
            img_hsv[:, :, 1] = img_hsv[:, :, 1] * saturation
            img_hsv[:, :, 1] = np.clip(img_hsv[:, :, 1], 0, 255)
            img_hsv = img_hsv.astype(np.uint8)
            img_bgr = cv2.cvtColor(img_hsv, cv2.COLOR_HSV2BGR)
        
        # Apply shadows adjustment (brighten shadows)
        if shadows != 0.0:
            # Create a shadow lift using additive blending
            shadow_mask = img_bgr[:, :, 0] < 128  # Dark pixels
            img_bgr[shadow_mask] = cv2.addWeighted(
                img_bgr[shadow_mask], 1.0,
                np.full_like(img_bgr[shadow_mask], 20 * abs(shadows)), 1.0, 0
            ).astype(np.uint8)
        
        # Apply highlights recovery
        if highlights != 0.0:
            # Recover highlights using tone mapping approach
            highlight_mask = img_bgr[:, :, 2] > 200  # Bright pixels
            # Reduce highlights while preserving detail
            img_bgr[highlight_mask] = cv2.divide(
                img_bgr[highlight_mask].astype(float), 
                1.0 + abs(highlights) * 0.3
            ).astype(np.uint8)
        
        # Convert back to PIL
        img_rgb = cv2.cvtColor(img_bgr, cv2.COLOR_BGR2RGB)
        result_img = Image.fromarray(img_rgb, "RGB").convert("RGBA")
        result_img.putalpha(alpha)
        
        # Save as PNG
        result_img.save(output_path, "PNG")
        return True
        
    except Exception as e:
        print(f"Error retouching {image_path}: {e}")
        # Fallback: use PIL adjustments only
        try:
            pil_img = Image.open(image_path).convert("RGBA")
            
            # PIL brightness
            if brightness != 1.0:
                enhancer = ImageEnhance.Brightness(pil_img)
                pil_img = enhancer.enhance(brightness)
            
            # PIL contrast
            if contrast != 1.0:
                enhancer = ImageEnhance.Contrast(pil_img)
                pil_img = enhancer.enhance(contrast)
            
            # PIL saturation
            if saturation != 1.0:
                enhancer = ImageEnhance.Color(pil_img)
                pil_img = enhancer.enhance(saturation)
            
            pil_img.save(output_path, "PNG")
            return True
        except Exception as e2:
            print(f"Fallback retouch also failed: {e2}")
            return False


@app.route("/", methods=["GET", "POST"])
def index():
    if request.method == "POST":
        # Check if files were uploaded
        if "files" not in request.files:
            flash("No files uploaded", "error")
            return redirect(request.url)

        files = request.files.getlist("files")
        
        if not files or all(f.filename == "" for f in files):
            flash("No selected files", "error")
            return redirect(request.url)

        # Filter valid files
        valid_files = []
        for file in files:
            if file and allowed_file(file.filename):
                # Generate unique filename to avoid conflicts
                ext = Path(file.filename).suffix.lower()
                unique_name = f"{uuid.uuid4()}{ext}"
                file_path = UPLOAD_DIR / unique_name
                file.save(file_path)
                valid_files.append(str(file_path))
            elif file and file.filename != "":
                flash(f"Invalid file type: {file.filename}", "error")

        if not valid_files:
            flash("No valid files uploaded", "error")
            return redirect(request.url)

        # Mode: individual, batch, or retouch
        mode = request.form.get("mode", "individual")
        output_dir_str = request.form.get("output_dir", str(OUTPUT_DIR))
        output_dir = Path(output_dir_str)
        output_dir.mkdir(parents=True, exist_ok=True)

        results = []

        if mode == "batch":
            # Batch processing (background removal)
            results = remove_background_batch(valid_files, output_dir)
            # Build response with results
            response_files = []
            for i, (inp, out) in enumerate(zip(valid_files, results)):
                if out and os.path.exists(out):
                    response_files.append({
                        "original": Path(valid_files[i]).name,
                        "output": Path(out).name,
                        "download_url": url_for("download_file", filename=Path(out).name),
                        "success": True
                    })
                else:
                    response_files.append({
                        "original": Path(valid_files[i]).name,
                        "output": None,
                        "download_url": None,
                        "success": False,
                        "error": "Processing failed"
                    })
            
            return jsonify({
                "mode": "batch",
                "results": response_files,
                "output_dir": str(output_dir)
            })
        elif mode == "retouch":
            # Photo retouching mode
            # Get retouching parameters
            brightness = float(request.form.get("brightness", 1.0))
            contrast = float(request.form.get("contrast", 1.0))
            saturation = float(request.form.get("saturation", 1.0))
            shadows = float(request.form.get("shadows", 0.0))
            highlights = float(request.form.get("highlights", 0.0))
            
            # Apply retouching to each file
            for file_path in valid_files:
                # Generate output filename
                base_name = Path(file_path).stem
                output_filename = f"{base_name}_retoque.png"
                output_path = output_dir / output_filename
                
                success = retouch_image(
                    file_path, 
                    str(output_path),
                    brightness=brightness,
                    contrast=contrast,
                    saturation=saturation,
                    shadows=shadows,
                    highlights=highlights
                )
                
                if success and os.path.exists(output_path):
                    results.append({
                        "original": Path(file_path).name,
                        "output": output_filename,
                        "download_url": url_for("download_file", filename=output_filename),
                        "success": True
                    })
                else:
                    results.append({
                        "original": Path(file_path).name,
                        "output": None,
                        "download_url": None,
                        "success": False,
                        "error": "Processing failed"
                    })
            
            return jsonify({
                "mode": "retouch",
                "results": results,
                "output_dir": str(output_dir),
                "parameters": {
                    "brightness": brightness,
                    "contrast": contrast,
                    "saturation": saturation,
                    "shadows": shadows,
                    "highlights": highlights
                }
            })
        else:
            # Individual processing - background removal
            # Process each file individually
            for file_path in valid_files:
                # Generate output filename
                base_name = Path(file_path).stem
                output_filename = f"{base_name}_sin_fondo.png"
                output_path = output_dir / output_filename
                
                success = remove_background(file_path, str(output_path))
                
                if success and os.path.exists(output_path):
                    results.append({
                        "original": Path(file_path).name,
                        "output": output_filename,
                        "download_url": url_for("download_file", filename=output_filename),
                        "success": True
                    })
                else:
                    results.append({
                        "original": Path(file_path).name,
                        "output": None,
                        "download_url": None,
                        "success": False,
                        "error": "Processing failed"
                    })
            
            return jsonify({
                "mode": "individual",
                "results": results,
                "output_dir": str(output_dir)
            })

    return render_template("index.html")


@app.route("/process", methods=["POST"])
def process():
    # El JS envía los archivos aquí; reutiliza la misma lógica del POST de la portada
    return index()


@app.route("/download/<filename>")
def download_file(filename):
    """Download a processed file."""
    file_path = OUTPUT_DIR / filename
    if not file_path.exists():
        abort(404)
    return send_file(file_path, as_attachment=True, mimetype="image/png")


@app.route("/health")
def health():
    return jsonify({"status": "ok", "model": "withoutbg local"})


@app.route("/retouch", methods=["POST"])
def retouch():
    """Handle photo retouching requests."""
    try:
        data = request.form
        
        # Get parameters
        brightness = float(data.get("brightness", 1.0))
        contrast = float(data.get("contrast", 1.0))
        saturation = float(data.get("saturation", 1.0))
        shadows = float(data.get("shadows", 0.0))
        highlights = float(data.get("highlights", 0.0))
        
        # Get files
        files = request.files.getlist("files")
        
        if not files or all(f.filename == "" for f in files):
            return jsonify({"success": False, "error": "No files uploaded"})
        
        results = []
        output_dir = Path("outputs_retouch")
        output_dir.mkdir(exist_ok=True)
        
        for file in files:
            if file and allowed_file(file.filename):
                # Save original
                ext = Path(file.filename).suffix.lower()
                unique_name = f"{uuid.uuid4()}{ext}"
                file_path = UPLOAD_DIR / unique_name
                file.save(file_path)
                
                # Generate output path
                base_name = Path(file.stem).name
                output_filename = f"{base_name}_retoque.png"
                output_path = output_dir / output_filename
                
                # Apply retouching
                success = retouch_image(
                    str(file_path), 
                    str(output_path),
                    brightness=brightness,
                    contrast=contrast,
                    saturation=saturation,
                    shadows=shadows,
                    highlights=highlights
                )
                
                if success and output_path.exists():
                    results.append({
                        "original": file.filename,
                        "output": output_filename,
                        "download_url": url_for("download_retouch_file", filename=output_filename),
                        "success": True
                    })
                else:
                    results.append({
                        "original": file.filename,
                        "output": None,
                        "download_url": None,
                        "success": False,
                        "error": "Retouching failed"
                    })
        
        return jsonify({
            "success": len(results) > 0,
            "results": results,
            "output_dir": str(output_dir)
        })
        
    except Exception as e:
        return jsonify({"success": False, "error": str(e)})


@app.route("/download_retouch/<filename>")
def download_retouch_file(filename):
    """Download a retouched file."""
    file_path = Path("outputs_retouch") / filename
    if not file_path.exists():
        abort(404)
    return send_file(file_path, as_attachment=True, mimetype="image/png")


if __name__ == "__main__":
    print("=" * 60)
    print("BG Eraser - Local Background Removal Web App")
    print("=" * 60)
    print(f"Upload directory: {UPLOAD_DIR}")
    print(f"Output directory: {OUTPUT_DIR}")
    print(f"Model: withoutbg local (open-weights)")
    print("=" * 60)
    print("Features:")
    print("  • Supports: JPG, PNG, HEIC, WebP, BMP, TIFF")
    print("  • Individual or batch processing")
    print("  • Output as PNG with transparency")
    print("  • Choose output folder or save alongside originals")
    print("=" * 60)
    print("\nStarting server on http://127.0.0.1:5000")
    print("Press Ctrl+C to stop\n")
    app.run(host="127.0.0.1", port=5000, debug=False)