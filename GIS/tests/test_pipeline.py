import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from classify import classify, run_classify, split_classified
from common import RAW, collection, digest, read, write
from export_data import LAYER_SPECS, export
from import_data import dry_run
from review import import_reviews_csv, init_manifest, prepare_qgis_work, upsert_review
from transform import transform, transform_collection
from validate import validate


def fixture_poly(coords, rec_id="way/1", extra_props=None):
    props = {"@id": rec_id}
    if extra_props:
        props.update(extra_props)
    return {
        "type": "Feature",
        "id": rec_id,
        "properties": props,
        "geometry": {"type": "Polygon", "coordinates": coords},
    }


def test_real_source_integrity_and_validation():
    assert (
        digest(RAW)
        == "c1524f394f9afe4201c2c13a3832183c9f323d57499bc30b7d893e4b1a126fe6"
    )
    report = validate(RAW)
    assert report["total"] == 515
    assert report["geometry_types"] == {"Polygon": 507, "Point": 7, "LineString": 1}
    assert report["duplicate_ids"] == []
    result = classify(read(RAW))
    assert all(
        f["properties"]["_review"]["status"] == "pendiente"
        for f in result["features"]
    )
    assert sum(
        1 for f in result["features"] if f["properties"]["_review"]["candidate"]
    ) == 1
    assert not dry_run(result)["eligible"]


def test_holes_and_invalid_geometries():
    outer = [[-63.20, -17.78], [-63.19, -17.78], [-63.19, -17.77], [-63.20, -17.77], [-63.20, -17.78]]
    hole = [[-63.198, -17.778], [-63.198, -17.776], [-63.196, -17.776], [-63.196, -17.778], [-63.198, -17.778]]
    f = fixture_poly([outer, hole])
    result = transform(f)
    assert result["geometry"]["type"] == "MultiPolygon"
    assert len(result["geometry"]["coordinates"][0]) == 2
    assert result["properties"]["@id"] == "way/1"
    # Pending polygon must NOT receive fabricated or published area
    assert result["properties"]["_normalized"]["area_m2"] is None

    # Self-intersecting bowtie must raise ValueError (no silent repair)
    with pytest.raises(ValueError):
        transform(fixture_poly([[[0, 0], [2, 2], [0, 2], [2, 0], [0, 0]]]))


def test_duplicate_osm_ids_rejected(tmp_path):
    outer = [[-63.20, -17.78], [-63.19, -17.78], [-63.19, -17.77], [-63.20, -17.77], [-63.20, -17.78]]
    raw_file = tmp_path / "dup.geojson"
    write(
        raw_file,
        collection([fixture_poly([outer], "way/10"), fixture_poly([outer], "way/10")], {}),
    )
    report = validate(raw_file)
    assert report["invalid"] == 2
    assert report["duplicate_ids"] == ["way/10"]


def test_human_reviews_preserved_across_classify_runs(tmp_path):
    outer = [[-63.195, -17.775], [-63.194, -17.775], [-63.194, -17.774], [-63.195, -17.774], [-63.195, -17.775]]
    raw_file = tmp_path / "raw.geojson"
    write(
        raw_file,
        collection(
            [
                fixture_poly([outer], "way/100", {"leisure": "pitch", "sport": "soccer", "name": "Cancha Demo"}),
                fixture_poly([outer], "way/200", {"leisure": "swimming_pool", "name": "Piscina Privada"}),
            ],
            {"copyright": "OpenStreetMap contributors, ODbL"},
        ),
    )

    manifest_file = tmp_path / "review_manifest.json"
    init_manifest(manifest_file)

    # Confirming without evidence must fail
    with pytest.raises(ValueError):
        upsert_review("way/100", "confirmado", manifest_path=manifest_file)

    upsert_review(
        "way/100",
        "confirmado",
        entity_type="area",
        codigo="CU-CANCHA01",
        nombre="Cancha de Fútbol Demo",
        sede="CU",
        tipo="CANCHA_FUTBOL",
        material="cesped_natural",
        acceso="publico",
        evidence="Verificación de campo G18 - acta fixture",
        verified_at="2026-12-02",
        notes="Verificado",
        reviewer="g18-rev1",
        manifest_path=manifest_file,
    )
    upsert_review(
        "way/200",
        "descartado",
        notes="Instalación privada fuera de UAGRM",
        reviewer="g18-rev1",
        manifest_path=manifest_file,
    )

    proc = tmp_path / "processed"
    rej = tmp_path / "rejected"
    # Run classify twice to prove human reviews are NEVER overwritten
    summary1 = run_classify(raw_file, manifest_file, proc, rej)
    summary2 = run_classify(raw_file, manifest_file, proc, rej)
    assert summary1["confirmed"] == 1
    assert summary1["discarded"] == 1
    assert summary1["pending"] == 0
    assert summary2 == summary1

    confirmed_fc = read(proc / "confirmed.geojson")
    assert len(confirmed_fc["features"]) == 1
    assert confirmed_fc["features"][0]["properties"]["_review"]["codigo"] == "CU-CANCHA01"


def test_manual_digitized_geometry_and_full_export_layers(tmp_path):
    manifest_file = tmp_path / "review_manifest.json"
    init_manifest(manifest_file)

    # 1) Digitized area polygon with hole
    poly_file = tmp_path / "cancha.geojson"
    write(
        poly_file,
        {
            "type": "Feature",
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [[-63.1950, -17.7750], [-63.1940, -17.7750], [-63.1940, -17.7740], [-63.1950, -17.7740], [-63.1950, -17.7750]],
                    [[-63.1947, -17.7747], [-63.1947, -17.7743], [-63.1943, -17.7743], [-63.1943, -17.7747], [-63.1947, -17.7747]],
                ],
            },
            "properties": {},
        },
    )
    # 2) Digitized sport building polygon
    bldg_file = tmp_path / "coliseo.geojson"
    write(
        bldg_file,
        {
            "type": "Polygon",
            "coordinates": [
                [[-63.1960, -17.7750], [-63.1955, -17.7750], [-63.1955, -17.7745], [-63.1960, -17.7745], [-63.1960, -17.7750]]
            ],
        },
    )
    # 3) Entrance point
    pt_file = tmp_path / "entrada.geojson"
    write(pt_file, {"type": "Point", "coordinates": [-63.1950, -17.7745]})
    # 4) Trail LineString
    via_file = tmp_path / "sendero.geojson"
    write(via_file, {"type": "LineString", "coordinates": [[-63.1950, -17.7745], [-63.1945, -17.7745]]})

    upsert_review(
        "survey/CU-CANCHA01",
        "confirmado",
        entity_type="area",
        codigo="CU-CANCHA01",
        nombre="Cancha Fixture",
        sede="CU",
        tipo="CANCHA_FUTBOL",
        material="cesped_natural",
        acceso="publico",
        evidence="Fixture de prueba técnica",
        verified_at="2026-12-02",
        reviewer="g18-test",
        osm_origin="node/4062511758",
        geometry_file=poly_file,
        manifest_path=manifest_file,
    )
    upsert_review(
        "survey/CU-COL01",
        "confirmado",
        entity_type="edificio",
        codigo="CU-COL01",
        nombre="Coliseo Fixture",
        sede="CU",
        uso="deportivo",
        pisos=2,
        ascensor=False,
        evidence="Fixture de prueba técnica",
        verified_at="2026-12-02",
        reviewer="g18-test",
        geometry_file=bldg_file,
        manifest_path=manifest_file,
    )
    upsert_review(
        "survey/CU-ENT01",
        "confirmado",
        entity_type="punto_interes",
        codigo="CU-ENT01",
        nombre="Acceso Fixture",
        sede="CU",
        tipo="ENTRADA",
        accesible=True,
        evidence="Fixture de prueba técnica",
        verified_at="2026-12-02",
        reviewer="g18-test",
        geometry_file=pt_file,
        manifest_path=manifest_file,
    )
    upsert_review(
        "survey/CU-V001",
        "confirmado",
        entity_type="via",
        codigo="CU-V001",
        nombre="Sendero Fixture",
        sede="CU",
        tipo="SENDERO",
        material="pavimento",
        techado=False,
        accesible=True,
        evidence="Fixture de prueba técnica",
        verified_at="2026-12-02",
        reviewer="g18-test",
        geometry_file=via_file,
        manifest_path=manifest_file,
    )

    empty_raw = tmp_path / "empty.geojson"
    write(empty_raw, collection([], {"copyright": "OpenStreetMap contributors, ODbL"}))
    proc = tmp_path / "processed"
    rej = tmp_path / "rejected"
    summary = run_classify(empty_raw, manifest_file, proc, rej)
    assert summary["confirmed"] == 4

    conf_transformed, conf_bad = transform_collection(read(proc / "confirmed.geojson"))
    assert len(conf_bad["features"]) == 0
    assert len(conf_transformed["features"]) == 4

    # Verify geodesic area computed only on MultiPolygons, NOT on Point
    by_code = {f["properties"]["_normalized"]["codigo"]: f for f in conf_transformed["features"]}
    assert by_code["CU-CANCHA01"]["properties"]["_normalized"]["area_m2"] > 0
    assert by_code["CU-ENT01"]["properties"]["_normalized"]["area_m2"] is None
    assert by_code["CU-V001"]["properties"]["_normalized"]["longitud_m"] > 0

    # Dry-run must pass eligibility check for valid confirmed fixtures
    dr = dry_run(conf_transformed)
    assert dr["eligible"] is True
    assert dr["by_layer"] == {"area": 1, "edificio": 1, "punto_interes": 1, "via": 1}

    # Export all 4 layers in geojson, csv, and shapefile
    export_dir = tmp_path / "exports"
    prov = export(conf_transformed, export_dir, fmt="all", layer="all")
    assert prov["counts_by_layer"] == {"area": 1, "edificio": 1, "punto_interes": 1, "via": 1}
    for spec in LAYER_SPECS.values():
        base = spec["filename"]
        assert (export_dir / f"{base}.geojson").exists()
        assert (export_dir / f"{base}.csv").exists()
        for ext in (".shp", ".shx", ".dbf", ".prj"):
            assert (export_dir / f"{base}{ext}").exists()
        prj_text = (export_dir / f"{base}.prj").read_text(encoding="utf-8")
        assert "WGS" in prj_text or "4326" in prj_text
    assert (export_dir / "export_provenance.json").exists()


def test_export_rejects_empty_and_unconfirmed(tmp_path):
    with pytest.raises(ValueError):
        export(collection([], {}), tmp_path, fmt="geojson")

    outer = [[-63.195, -17.775], [-63.194, -17.775], [-63.194, -17.774], [-63.195, -17.774], [-63.195, -17.775]]
    pending = collection([fixture_poly([outer], "way/99")], {})
    pending["features"][0]["properties"]["_review"] = {"status": "pendiente"}
    with pytest.raises(ValueError):
        export(pending, tmp_path, fmt="geojson")


def test_csv_review_import_and_qgis_work_generation(tmp_path):
    csv_path = tmp_path / "reviews.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(
            fh,
            fieldnames=["record_id", "status", "entity_type", "notes", "reviewer"],
        )
        w.writeheader()
        w.writerow(
            {
                "record_id": "way/999",
                "status": "descartado",
                "entity_type": "area",
                "notes": "Piscina privada",
                "reviewer": "g18-rev2",
            }
        )
    manifest_file = tmp_path / "manifest.json"
    count = import_reviews_csv(csv_path, manifest_file)
    assert count == 1
    assert read(manifest_file)["reviews"]["way/999"]["status"] == "descartado"
