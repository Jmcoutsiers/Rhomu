"""Pruebas unitarias de lógica core (normalizer, WebP processor, Drive scanner, storage, Excel parser, keyring)."""

from __future__ import annotations

import importlib.util
import shutil
import sys
from pathlib import Path

from openpyxl import load_workbook
from PIL import Image

ADMIN_ROOT = Path(__file__).resolve().parents[1]
REPO_ROOT = ADMIN_ROOT.parent
if str(ADMIN_ROOT) not in sys.path:
    sys.path.insert(0, str(ADMIN_ROOT))

from app.config import ConfigManager
from app.images.drive_scanner import scan_drive_folder
from app.images.processor import process_image_to_webp
from app.images.storage import LocalWebStorage, SupabaseStorageBackend
from app.normalizer import normalize_display_text, suggest_codigo, suggest_slug


def _load_importer():
    path = REPO_ROOT / "database" / "scripts" / "importar_excel_maestro.py"
    spec = importlib.util.spec_from_file_location("importar_excel_maestro", path)
    mod = importlib.util.module_from_spec(spec)  # type: ignore[arg-type]
    sys.modules[spec.name] = mod  # type: ignore[union-attr]
    spec.loader.exec_module(mod)  # type: ignore[union-attr]
    return mod


def test_normalizer_preserves_acronyms_and_builds_valid_identifiers() -> None:
    assert normalize_display_text("  lámpara  led  e14  en  pla  3d ") == "Lámpara LED E14 en PLA 3D"
    assert normalize_display_text("velador g9 con foco 7w") == "Velador G9 con Foco 7W"
    assert suggest_codigo("Lámpara Cumulus 3D") == "lamparaCumulus3d"
    assert suggest_codigo("Caño roscado M10") == "canoRoscadoM10"
    assert suggest_slug("Lámpara Cumulus 3D") == "lampara-cumulus-3d"
    assert suggest_slug("Mesa de Luz Ñandú") == "mesa-de-luz-nandu"


def test_webp_processor_resizes_under_1600_under_300kb_and_fixes_exif(tmp_path: Path) -> None:
    # 1) Imagen grande 2800x1800 con ruido moderado -> debe quedar <=1600px y <=300KB
    import random

    rng = random.Random(42)
    big_path = tmp_path / "grande.jpg"
    img = Image.new("RGB", (2800, 1800))
    # Patrón de bloques de color (realista para foto con textura)
    px = img.load()
    for y in range(0, 1800, 8):
        for x in range(0, 2800, 8):
            col = (rng.randint(20, 235), rng.randint(20, 235), rng.randint(20, 235))
            for dy in range(8):
                for dx in range(8):
                    if x + dx < 2800 and y + dy < 1800:
                        px[x + dx, y + dy] = col
    img.save(big_path, format="JPEG", quality=92)
    orig_bytes = big_path.read_bytes()

    proc = process_image_to_webp(big_path)
    assert max(proc.width, proc.height) <= 1600
    assert proc.size_bytes <= 300 * 1024
    assert proc.webp_bytes[:4] == b"RIFF" and proc.webp_bytes[8:12] == b"WEBP"
    assert len(proc.sha256) == 64
    # El archivo original no fue tocado
    assert big_path.read_bytes() == orig_bytes
    # Determinismo del SHA-256
    proc2 = process_image_to_webp(big_path)
    assert proc2.sha256 == proc.sha256

    # 2) Imagen con EXIF Orientation = 6 (rotada 90° CW): 400x200 debe transponerse a 200x400
    exif_path = tmp_path / "rotada.jpg"
    rot_img = Image.new("RGB", (400, 200), (180, 120, 90))
    exif = rot_img.getexif()
    exif[274] = 6  # Orientation = Rotate 90 CW
    rot_img.save(exif_path, format="JPEG", exif=exif)

    proc_rot = process_image_to_webp(exif_path)
    assert (proc_rot.width, proc_rot.height) == (200, 400)


def test_drive_scanner_diagnostics_and_never_modifies_originals(tmp_path: Path) -> None:
    drive = tmp_path / "DriveRhomu"
    (drive / "lampara016").mkdir(parents=True)
    (drive / "veladorTio").mkdir(parents=True)
    (drive / "_marca").mkdir(parents=True)
    (drive / "CarpetaExtra").mkdir(parents=True)

    f1 = drive / "lampara016" / "lampara016_02.jpg"
    f2 = drive / "lampara016" / "lampara016_01.png"
    f2_dark = drive / "lampara016" / "lampara016_01_dark.jpg"
    f3 = drive / "lampara016" / "IMG_4821.jpg"
    f_brand = drive / "_marca" / "hero.jpg"

    for p in (f1, f2, f2_dark, f3, f_brand):
        Image.new("RGB", (100, 100), (200, 200, 200)).save(p)

    report = scan_drive_folder(drive, ["lampara016", "veladorTio", "lampara055"])

    assert "lampara016" in report.matched_products
    assert "lampara055" in report.missing_product_folders
    assert "CarpetaExtra" in report.unmatched_folders
    assert len(report.brand_images) == 1

    cands = report.matched_products["lampara016"].candidates
    assert [c.target_filename for c in cands] == [
        "lampara016_01.webp",
        "lampara016_02.webp",
        "lampara016_03.webp",
        "lampara016_01_dark.webp",
    ]
    assert cands[0].conforms_naming is True and cands[0].is_dark is False
    assert cands[1].conforms_naming is True and cands[1].is_dark is False
    assert cands[2].conforms_naming is False and cands[2].is_dark is False
    assert cands[3].conforms_naming is True and cands[3].is_dark is True and cands[3].suggested_order == 101
    assert "lampara016_03.jpg" in cands[2].diagnostic

    # Jamás se renombra ni modifica el archivo original de Drive
    assert f3.exists() and f3.name == "IMG_4821.jpg"


def test_local_storage_and_supabase_backend(tmp_path: Path, monkeypatch) -> None:
    import io
    import json
    import urllib.request

    public_root = tmp_path / "public"
    products_dir = public_root / "images" / "products"
    storage = LocalWebStorage(products_dir, public_root=public_root)

    url = storage.save_product_webp("lampara016", "lampara016_01.webp", b"RIFF0000WEBP")
    assert url == "/images/products/lampara016/lampara016_01.webp"
    resolved = storage.resolve_local_preview_path(url)
    assert resolved is not None and resolved.exists()
    assert storage.resolve_local_preview_path("/images/../../etc/passwd") is None
    assert storage.delete_by_url(url) is True
    assert not resolved.exists()

    # Probar SupabaseStorageBackend interceptando urllib.request.urlopen (sin red)
    captured: list[dict[str, object]] = []

    class _FakeResp:
        def __init__(self, body: bytes) -> None:
            self._buf = io.BytesIO(body)

        def read(self) -> bytes:
            return self._buf.read()

        def __enter__(self):
            return self

        def __exit__(self, *args):
            return False

    def _fake_urlopen(req, timeout=None):
        headers = {k.lower(): v for k, v in req.header_items()}
        captured.append(
            {
                "url": req.full_url,
                "method": req.get_method(),
                "headers": headers,
                "data": req.data,
            }
        )
        if req.get_method() == "GET" and "/bucket/" in req.full_url:
            return _FakeResp(json.dumps({"id": "products", "name": "products", "public": True}).encode("utf-8"))
        return _FakeResp(b'{"Key":"products/lampara016/lampara016_01.webp"}')

    monkeypatch.setattr(urllib.request, "urlopen", _fake_urlopen)

    sb = SupabaseStorageBackend("https://demo.supabase.co/", "sb_secret_test", bucket="products")
    info = sb.test_bucket()
    assert info["public"] is True
    assert captured[-1]["url"] == "https://demo.supabase.co/storage/v1/bucket/products"

    pub_url = sb.save_product_webp("lampara016", "lampara016_01.webp", b"RIFF1234WEBP")
    assert pub_url == "https://demo.supabase.co/storage/v1/object/public/products/lampara016/lampara016_01.webp"
    assert captured[-1]["method"] == "POST"
    assert captured[-1]["headers"]["x-upsert"] == "true"  # type: ignore[index]
    assert captured[-1]["headers"]["content-type"] == "image/webp"  # type: ignore[index]
    assert captured[-1]["headers"]["apikey"] == "sb_secret_test"  # type: ignore[index]

    brand_url = sb.save_brand_webp("hero.webp", b"RIFFBRAND")
    assert brand_url == "https://demo.supabase.co/storage/v1/object/public/products/_marca/hero.webp"

    # delete_by_url ignora URLs locales y elimina URLs del propio bucket
    assert sb.delete_by_url("/images/products/lampara016/lampara016_01.webp") is False
    assert sb.delete_by_url(pub_url) is True
    assert captured[-1]["method"] == "DELETE"
    assert json.loads(captured[-1]["data"].decode("utf-8")) == {  # type: ignore[union-attr]
        "prefixes": ["lampara016/lampara016_01.webp"]
    }


def test_excel_parser_validates_master_and_reports_exact_errors(tmp_path: Path) -> None:
    mod = _load_importer()
    master = REPO_ROOT / "docs" / "CARGA_MAESTRA_RHOMU.xlsx"
    parsed_ok = mod.parse_excel_workbook(master)
    assert parsed_ok.errors == []
    assert len(parsed_ok.categorias) >= 2
    assert len(parsed_ok.insumos) >= 16
    assert len(parsed_ok.productos) >= 29
    assert len(parsed_ok.producto_componentes) > 0
    # Asegurar que ningún producto/variante parseado incluye 'stock' (se ignora si viene en el Excel)
    assert all("stock" not in p for p in parsed_ok.productos)
    assert all("stock" not in v for v in parsed_ok.producto_variantes)

    # Verificar que un Excel SIN columna 'stock' también valida 100% limpio
    no_stock_xl = tmp_path / "sin_stock.xlsx"
    shutil.copy2(master, no_stock_xl)
    wb_ns = load_workbook(no_stock_xl, data_only=True)
    for sheet_name in ("productos", "producto_variantes"):
        if sheet_name in wb_ns.sheetnames:
            ws = wb_ns[sheet_name]
            hdrs = [c.value for c in ws[1]]
            if "stock" in hdrs:
                ws.delete_cols(hdrs.index("stock") + 1, 1)
    wb_ns.save(no_stock_xl)
    parsed_ns = mod.parse_excel_workbook(no_stock_xl)
    assert parsed_ns.errors == []
    assert len(parsed_ns.productos) == len(parsed_ok.productos)

    # Crear copia con errores deliberados y verificar reporte por hoja/fila
    sample_code = parsed_ok.productos[0]["codigo"]
    bad_xl = tmp_path / "bad_master.xlsx"
    shutil.copy2(master, bad_xl)
    wb = load_workbook(bad_xl, data_only=True)
    wb["insumos"]["A2"] = "cañoInvalido"  # ñ prohibida
    wb["insumos"]["F2"] = 999999  # merma >= cantidad_compra
    wb["productos"]["C2"] = "Slug Malo!"  # slug inválido
    # Limpiar imagenes previas del producto de muestra para probar doble portada en filas exactas 2 y 3
    ws_img = wb["producto_imagenes"]
    if ws_img.max_row > 1:
        ws_img.delete_rows(2, ws_img.max_row - 1)
    ws_img.append([sample_code, "/images/a.webp", 1, "SI"])
    ws_img.append([sample_code, "/images/b.webp", 2, "SI"])  # doble portada
    wb.save(bad_xl)

    parsed_bad = mod.parse_excel_workbook(bad_xl)
    formatted = "\n".join(e.format() for e in parsed_bad.errors)
    assert "Hoja 'insumos', fila 2 (codigo)" in formatted
    assert "Hoja 'insumos', fila 2 (merma_cantidad)" in formatted
    assert "Hoja 'productos', fila 2 (slug)" in formatted
    assert "Hoja 'producto_imagenes', fila 3 (es_portada)" in formatted


class _MemoryCredStore:
    def __init__(self) -> None:
        self._data: dict[tuple[str, str], str] = {}

    def get_password(self, service: str, key: str) -> str | None:
        return self._data.get((service, key))

    def set_password(self, service: str, key: str, value: str) -> None:
        self._data[(service, key)] = value

    def delete_password(self, service: str, key: str) -> None:
        self._data.pop((service, key), None)


def test_config_manager_credential_roundtrip_and_badge(tmp_path: Path) -> None:
    cm = ConfigManager(
        config_path=tmp_path / "cfg.json",
        cred_store=_MemoryCredStore(),
        service_name="RhomuAdminTool_UnitTest",
    )
    cm.set_database_url("postgresql://admin_app:secret_test@127.0.0.1:5433/rhomu_dev")
    assert cm.get_database_url() == "postgresql://admin_app:secret_test@127.0.0.1:5433/rhomu_dev"
    badge, is_local = cm.get_connection_badge_text()
    assert is_local is True
    assert "rhomu_dev" in badge and "admin_app" in badge
    assert "secret_test" not in badge
    cm.set_database_url("")
    assert cm.get_database_url() == ""
