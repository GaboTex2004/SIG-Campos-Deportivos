"""Servicio de solo lectura para distribuir el paquete ArcGIS (.zip) generado por Python/GeoPandas.

Reglas estrictas de vigencia y seguridad:
- Prioriza el paquete definitivo (`GIS/cartography/exports/paquete_arcgis_definitivo_uagrm_g18.zip`)
  ÚNICAMENTE si pasa la verificación de vigencia contra `export_provenance.json`,
  `review_manifest.json` (`manifest_sha256`) y `transformed_confirmed.geojson`
  (`confirmed_total > 0` y `confirmed_fingerprint_sha256`).
- Nunca permite servir un ZIP definitivo obsoleto si el inventario cambió, se revirtió una
  confirmación, se descartó una instalación o cambió una geometría.
- En desarrollo/trabajo local, sirve el paquete preliminar claramente identificado como tal
  (`conciliado` o `osm`) coherente con la variante elegida.
- En producción (`APP_ENV=production`), jamás expone paquetes preliminares ni definitivos obsoletos.
"""

import hashlib
import json
from pathlib import Path
from fastapi import HTTPException
from fastapi.responses import FileResponse
from app.core.config import is_production, settings
from app.core.errors import unavailable

DEFINITIVE_ZIP = "exports/paquete_arcgis_definitivo_uagrm_g18.zip"
DEFINITIVE_PROV = "exports/export_provenance.json"
PRELIM_CONCIL_ZIP = "preliminar/paquete_arcgis_preliminar_uagrm_g18.zip"
PRELIM_OSM_ZIP = "preliminar/paquete_arcgis_osm_only_preliminar_uagrm_g18.zip"
PRELIM_PROV = "preliminar/preliminar_provenance.json"


def _read_json_safe(path: Path) -> dict:
    if not path.exists():
        return {}
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
        return data if isinstance(data, dict) else {}
    except (OSError, json.JSONDecodeError):
        return {}


def _sha256_file(path: Path) -> str | None:
    if not path.exists():
        return None
    try:
        return hashlib.sha256(path.read_bytes()).hexdigest()
    except OSError:
        return None


def _confirmed_fingerprint(confirmed_fc: dict) -> str:
    features = confirmed_fc.get("features") if isinstance(confirmed_fc, dict) else []
    if not isinstance(features, list):
        features = []
    payload = json.dumps(
        sorted(
            [
                {
                    "id": f.get("id") or f.get("properties", {}).get("@id"),
                    "codigo": f.get("properties", {}).get("_normalized", {}).get("codigo"),
                    "entity_type": f.get("properties", {}).get("_normalized", {}).get("entity_type")
                    or f.get("properties", {}).get("_review", {}).get("entity_type"),
                    "status": f.get("properties", {}).get("_review", {}).get("status"),
                    "evidence": f.get("properties", {}).get("_review", {}).get("evidence"),
                    "verified_at": f.get("properties", {}).get("_review", {}).get("verified_at"),
                    "geometry": f.get("geometry"),
                }
                for f in features
            ],
            key=lambda x: str(x.get("codigo") or x.get("id") or ""),
        ),
        sort_keys=True,
        ensure_ascii=False,
    ).encode("utf-8")
    return hashlib.sha256(payload).hexdigest()


def _evaluate_definitive_package(
    cart_root: Path, data_root: Path
) -> tuple[str, dict, str | None]:
    """Evalúa el estado del paquete definitivo: ('valid' | 'missing' | 'stale', prov, reason)."""
    def_zip = cart_root / DEFINITIVE_ZIP
    if not def_zip.exists():
        return "missing", {}, None

    prov_path = cart_root / DEFINITIVE_PROV
    prov = _read_json_safe(prov_path)
    if not prov:
        return (
            "stale",
            {},
            "Falta export_provenance.json para verificar la vigencia del paquete definitivo.",
        )

    counts = prov.get("counts_by_layer") if isinstance(prov.get("counts_by_layer"), dict) else {}
    confirmed_total = prov.get("confirmed_total")
    if confirmed_total is None:
        confirmed_total = sum(
            int(v)
            for k, v in counts.items()
            if k in {"area", "edificio", "punto_interes", "via"} and isinstance(v, int)
        )
    if not isinstance(confirmed_total, int) or confirmed_total <= 0:
        return (
            "stale",
            prov,
            "El paquete definitivo no declara instalaciones confirmadas (> 0).",
        )

    # 1) Verificar si cambió review_manifest.json desde la exportación
    manifest_path = data_root / "review/review_manifest.json"
    expected_manifest_hash = prov.get("manifest_sha256")
    if manifest_path.exists() and expected_manifest_hash:
        current_manifest_hash = _sha256_file(manifest_path)
        if current_manifest_hash != expected_manifest_hash:
            return (
                "stale",
                prov,
                "El manifiesto de revisión cambió tras generar el ZIP definitivo; regenera con `sync_canonical.py --dataset confirmado`.",
            )

    # 2) Verificar vigencia contra transformed_confirmed.geojson (evita servir ZIP cuando se revirtieron confirmaciones)
    conf_path = data_root / "processed/transformed_confirmed.geojson"
    if conf_path.exists():
        conf_fc = _read_json_safe(conf_path)
        conf_features = conf_fc.get("features") if isinstance(conf_fc.get("features"), list) else []
        if len(conf_features) == 0:
            return (
                "stale",
                prov,
                "El conjunto confirmado actual tiene 0 instalaciones; el ZIP definitivo previo quedó obsoleto.",
            )
        expected_fp = prov.get("confirmed_fingerprint_sha256")
        if expected_fp and _confirmed_fingerprint(conf_fc) != expected_fp:
            return (
                "stale",
                prov,
                "Las geometrías o atributos confirmados cambiaron tras generar el ZIP definitivo; regenera la exportación.",
            )

    return "valid", prov, None


def get_arcgis_package_info() -> dict:
    cart_root = Path(settings.gis_cartography_dir)
    data_root = Path(settings.gis_data_dir)
    def_zip = cart_root / DEFINITIVE_ZIP

    def_state, def_prov, stale_reason = _evaluate_definitive_package(cart_root, data_root)
    if def_state == "valid":
        def_variant = def_prov.get("dataset_variant", "conciliado")
        return {
            "available": True,
            "status": "definitivo",
            "filename": def_zip.name,
            "size_bytes": def_zip.stat().st_size,
            "crs": def_prov.get("crs", "EPSG:4326"),
            "counts": def_prov.get("counts_by_layer", {}),
            "variants": ["definitivo"] if def_variant != "osm" else ["definitivo", "osm"],
            "dataset_variant": def_variant,
            "manifest_sha256": def_prov.get("manifest_sha256"),
            "warning": None,
            "download_url": "/api/cartografia/paquete-arcgis.zip",
        }

    if is_production():
        return {
            "available": False,
            "status": "paquete_definitivo_obsoleto"
            if def_state == "stale"
            else "no_disponible_en_produccion",
            "filename": None,
            "size_bytes": 0,
            "crs": "EPSG:4326",
            "counts": {},
            "variants": [],
            "warning": stale_reason
            or (
                "Aún no existe un paquete definitivo confirmado vigente; las exportaciones "
                "preliminares están bloqueadas en producción."
            ),
            "download_url": None,
        }

    prelim_zip = cart_root / PRELIM_CONCIL_ZIP
    osm_zip = cart_root / PRELIM_OSM_ZIP
    if not prelim_zip.exists() and not osm_zip.exists():
        return {
            "available": False,
            "status": "paquete_definitivo_obsoleto" if def_state == "stale" else "no_generado",
            "filename": None,
            "size_bytes": 0,
            "crs": "EPSG:4326",
            "counts": {},
            "variants": [],
            "warning": stale_reason
            or (
                "Ejecuta `docker compose run --rm gis python scripts/sync_canonical.py` "
                "para generar el paquete ArcGIS preliminar."
            ),
            "download_url": None,
        }

    prov = _read_json_safe(cart_root / PRELIM_PROV)
    variants = []
    if prelim_zip.exists():
        variants.append("conciliado")
    if osm_zip.exists():
        variants.append("osm")
    active = prelim_zip if prelim_zip.exists() else osm_zip
    base_warning = (
        "Paquete ArcGIS PRELIMINAR de trabajo (0 instalaciones confirmadas con evidencia). "
        "No constituye publicación oficial UAGRM."
    )
    if def_state == "stale" and stale_reason:
        base_warning = f"Paquete definitivo obsoleto ignorado ({stale_reason}) · {base_warning}"

    return {
        "available": True,
        "status": "preliminar",
        "filename": active.name,
        "size_bytes": active.stat().st_size,
        "crs": prov.get("crs", "EPSG:4326"),
        "counts": prov.get("counts", {}),
        "variants": variants,
        "warning": base_warning,
        "download_url": "/api/cartografia/paquete-arcgis.zip",
    }


def build_arcgis_package_response(variant: str = "conciliado") -> FileResponse:
    cart_root = Path(settings.gis_cartography_dir)
    data_root = Path(settings.gis_data_dir)
    def_zip = cart_root / DEFINITIVE_ZIP

    def_state, def_prov, stale_reason = _evaluate_definitive_package(cart_root, data_root)
    if def_state == "valid":
        def_variant = def_prov.get("dataset_variant", "conciliado")
        # Si el usuario pide explícitamente la variante 100% OSM y el definitivo incluye digitalización manual,
        # no mezclar fuentes silenciosamente.
        if variant == "osm" and def_variant != "osm":
            if is_production():
                unavailable(
                    "PACKAGE_VARIANT_MISMATCH",
                    "El paquete definitivo vigente corresponde al conjunto combinado y no a la variante exclusivamente OSM.",
                )
        else:
            return FileResponse(
                path=def_zip,
                media_type="application/zip",
                filename=def_zip.name,
                headers={
                    "X-SIG-Package-Status": "definitivo",
                    "X-SIG-Package-Variant": def_variant,
                },
            )

    if is_production():
        if def_state == "stale":
            unavailable(
                "PACKAGE_STALE",
                stale_reason
                or "El paquete definitivo existente está desactualizado respecto al inventario vigente.",
            )
        unavailable(
            "LOCAL_MODE_FORBIDDEN_IN_PROD",
            "Los paquetes preliminares de trabajo están deshabilitados en producción.",
        )

    rel_target = PRELIM_OSM_ZIP if variant == "osm" else PRELIM_CONCIL_ZIP
    target = cart_root / rel_target
    if not target.exists():
        raise HTTPException(
            404,
            detail={
                "code": "PACKAGE_NOT_FOUND",
                "message": (
                    "Paquete ArcGIS aún no generado. Ejecuta "
                    "`docker compose run --rm gis python scripts/sync_canonical.py`."
                ),
            },
        )

    return FileResponse(
        path=target,
        media_type="application/zip",
        filename=target.name,
        headers={
            "X-SIG-Package-Status": "preliminar",
            "X-SIG-Package-Variant": variant,
        },
    )
