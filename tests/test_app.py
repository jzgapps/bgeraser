"""Tests de comportamiento del lado Flask (contrato en spec/behavior.md).

Cubren los 3 modos: individual, batch y retouch.
`test_individual_*`/`test_batch_*` cargan el modelo local (~50 s la primera vez).
"""
import io
from pathlib import Path

import pytest
from PIL import Image

from app import app


@pytest.fixture(scope="module")
def client():
    app.config["TESTING"] = True
    with app.test_client() as c:
        yield c


def _make_image(path: Path, mode: str) -> Path:
    """Fondo (30,60,120) + rectángulo rojo (40..120, 30..90)."""
    im = Image.new(mode, (160, 120), (30, 60, 120, 255) if mode == "RGBA" else (30, 60, 120))
    for x in range(40, 120):
        for y in range(30, 90):
            im.putpixel((x, y), (220, 40, 40, 128) if mode == "RGBA" else (220, 40, 40))
    im.save(path)
    return path


def _post(client, mode: str, files, **form):
    data = {"mode": mode, **{k: str(v) for k, v in form.items()}}
    data["files"] = [(io.BytesIO(p.read_bytes()), p.name) for p in files]
    return client.post("/", data=data, content_type="multipart/form-data")


def _download(client, res) -> Image.Image:
    r = client.get(res["download_url"])
    assert r.status_code == 200, res
    return Image.open(io.BytesIO(r.data))


def test_health(client):
    r = client.get("/health")
    assert r.status_code == 200
    assert r.get_json()["status"] == "ok"


def test_retouch_neutro_no_cambia_nada(tmp_path, client):
    src = _make_image(tmp_path / "orig.png", "RGBA")
    r = _post(client, "retouch", [src], brightness=1, contrast=1,
              saturation=1, shadows=0, highlights=0)
    j = r.get_json()
    assert j["mode"] == "retouch"
    res = j["results"][0]
    assert res["success"], j["results"]
    assert res["output"].endswith("_retoque.png"), res["output"]

    out = _download(client, res)
    assert out.size == Image.open(src).size
    assert list(out.getdata()) == list(Image.open(src).getdata()), \
        "el neutro (1,1,1,0,0) no debe cambiar ni un píxel (ni el alfa)"


def test_retouch_brillo_aumenta_la_luz(tmp_path, client):
    src = _make_image(tmp_path / "brillo.png", "RGB")
    r = _post(client, "retouch", [src], brightness=2, contrast=1,
              saturation=1, shadows=0, highlights=0)
    j = r.get_json()
    res = j["results"][0]
    assert res["success"], j["results"]

    out = _download(client, res).convert("RGB")
    orig = Image.open(src).convert("RGB")
    assert out.getpixel((80, 60)) != orig.getpixel((80, 60)), \
        "brillo 2 debe cambiar el píxel del rectángulo (220,40,40)"
    assert out.getpixel((80, 60))[0] == 255, "220*2 -> 255 (ToUint8)"


def test_retouch_con_alfa_usa_opencv(tmp_path, client):
    """Con RGBA el camino OpenCV debe aplicarse (no el fallback PIL)."""
    src = _make_image(tmp_path / "alfa.png", "RGBA")
    r = _post(client, "retouch", [src], brightness=1, contrast=1,
              saturation=1, shadows=0.5, highlights=0)
    j = r.get_json()
    res = j["results"][0]
    assert res["success"], j["results"]
    out = _download(client, res)
    assert out.mode == "RGBA"
    # El rectángulo tiene alfa 128: sombras debe aclararlo (20*0.5=10 añadidos)
    # sin tocar el alfa.
    assert out.getpixel((80, 60))[3] == 128, "el alfa no se toca"
    orig = Image.open(src).convert("RGB")
    assert out.convert("RGB").getpixel((80, 60)) != orig.getpixel((80, 60)), \
        "las sombras deben aplicarse aunque la imagen lleve alfa"


def test_individual_quita_fondo(client, tmp_path):
    src = _make_image(tmp_path / "sujeto.png", "RGB")
    r = _post(client, "individual", [src])
    j = r.get_json()
    assert j["mode"] == "individual"
    res = j["results"][0]
    assert res["success"], j["results"]
    assert res["output"].endswith("_sin_fondo.png"), res["output"]

    out = _download(client, res)
    assert out.mode == "RGBA", "la salida debe llevar alfa"
    hist = out.getchannel("A").histogram()
    assert hist[0] > 0, "debe haber fondo transparente"
    assert hist[255] > 0, "debe haber sujeto opaco"


def test_batch_dos_imagenes(client, tmp_path):
    files = [_make_image(tmp_path / "a.png", "RGB"),
             _make_image(tmp_path / "b.png", "RGB")]
    r = _post(client, "batch", files)
    j = r.get_json()
    assert j["mode"] == "batch"
    assert len(j["results"]) == 2
    for res in j["results"]:
        assert res["success"], res
        assert res["output"].endswith("_sin_fondo.png"), res["output"]
        out = _download(client, res)
        assert out.mode == "RGBA"
