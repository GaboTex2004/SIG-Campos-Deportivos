"""Servicio de solo lectura para distribuir el paquete ArcGIS (.zip) generado por Python/GeoPandas.

Prioriza siempre el paquete definitivo confirmado (`GIS/cartography/exports/paquete_arcgis_definitivo_uagrm_g18.zip`).
En desarrollo/trabajo local, permite descargar el paquete preliminar claramente identificado como tal
(`GIS/cartography/preliminar/paquete_arcgis_preliminar_uagrm_g18.zip` o variante `osm`).
En producción (`APP_ENV=production`), jamás expone paquetes preliminares.
"""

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


def get_arcgis_package_info() -> dict:
    root = Path(settings.gis_cartography_dir)
    def_zip = root / DEFINITIVE_ZIP
    if def_zip.exists():
        prov = _read_json_safe(root / DEFINITIVE_PROV)
        return {
            "available": True,
            "status": "definitivo",
            "filename": def_zip.name,
            "size_bytes": def_zip.stat().st_size,
            "crs": prov.get("crs", "EPSG:4326"),
            "counts": prov.get("counts_by_layer", {}),
            "variants": ["definitivo"],
            "warning": None,
            "download_url": "/api/cartografia/paquete-arcgis.zip",
        }

    if is_production():
        return {
            "available": False,
            "status": "no_disponible_en_produccion",
            "filename": None,
            "size_bytes": 0,
            "crs": "EPSG:4326",
            "counts": {},
            "variants": [],
            "warning": (
                "Aún no existe un paquete definitivo confirmado; las exportaciones "
                "preliminares están bloqueadas en producción."
            ),
            "download_url": None,
        }

    prelim_zip = root / PRELIM_CONCIL_ZIP
    osm_zip = root / PRELIM_OSM_ZIP
    if not prelim_zip.exists() and not osm_zip.exists():
        return {
            "available": False,
            "status": "no_generado",
            "filename": None,
            "size_bytes": 0,
            "crs": "EPSG:4326",
            "counts": {},
            "variants": [],
            "warning": (
                "Ejecuta `docker compose run --rm gis python scripts/sync_canonical.py` "
                "para generar el paquete ArcGIS preliminar."
            ),
            "download_url": None,
        }

    prov = _read_json_safe(root / PRELIM_PROV)
    variants = []
    if prelim_zip.exists():
        variants.append("conciliado")
    if osm_zip.exists():
        variants.append("osm")
    active = prelim_zip if prelim_zip.exists() else osm_zip
    return {
        "available": True,
        "status": "preliminar",
        "filename": active.name,
        "size_bytes": active.stat().st_size,
        "crs": prov.get("crs", "EPSG:4326"),
        "counts": prov.get("counts", {}),
        "variants": variants,
        "warning": (
            "Paquete ArcGIS PRELIMINAR de trabajo (0 instalaciones confirmadas con evidencia). "
            "No constituye publicación oficial UAGRM."
        ),
        "download_url": "/api/cartografia/paquete-arcgis.zip",
    }


def build_arcgis_package_response(variant: str = "conciliado") -> FileResponse:
    root = Path(settings.gis_cartography_dir)
    def_zip = root / DEFINITIVE_ZIP
    if def_zip.exists():
        return FileResponse(
            path=def_zip,
            media_type="application/zip",
            filename=def_zip.name,
            headers={"X-SIG-Package-Status": "definitivo"},
        )

    if is_production():
        unavailable(
            "LOCAL_MODE_FORBIDDEN_IN_PROD",
            "Los paquetes preliminares de trabajo están deshabilitados en producción.",
        )

    rel_target = PRELIM_OSM_ZIP if variant == "osm" else PRELIM_CONCIL_ZIP
    target = root / rel_target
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
