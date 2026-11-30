# BG Eraser

Quita fondos de imágenes y retoca fotos (brillo, contraste, saturación, sombras, luces altas).

## 🌐 Versión web (GitHub Pages)
https://jzgapps.github.io/bgeraser/ — se ejecuta 100 % en tu navegador; las imágenes no se suben a ningún servidor. Código en [`docs/index.html`](docs/index.html).

## 🖥️ Versión local (Flask + Electron)
Requiere Windows x64 y Python:

```powershell
pip install flask withoutbg pillow opencv-python
python app.py            # http://127.0.0.1:5000
```

Ejecutable: `powershell -ExecutionPolicy Bypass -File build.ps1` → `dist\win-x64-unpacked\BG Eraser.exe`.
Más detalles en [`USUARIO_GUIA.txt`](USUARIO_GUIA.txt) y [`MEMORY.md`](MEMORY.md).

## Créditos
Remoción de fondo web: [@imgly/background-removal](https://github.com/imgly/background-removal-js) (licencia dual AGPL/comercial). Local: [withoutbg](https://pypi.org/project/withoutbg/).
