import csv
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "scripts"))
from classify import classify, run_classify
from common import (
    BOUNDARIES_RAW,
    RAW,
    VALLECITO_RAW,
    collection,
    digest,
    load_deduplicated_sports_sources,
    preliminary_area_m2,
    read,
    write,
)
from export_data import LAYER_SPECS, export
from extract_vallecito import build_overpass_query, overpass_json_to_geojson
from import_data import dry_run
from review import (
    DEFAULT_PREVIEW_TILE_URL,
    import_digitized_geojson,
    import_reviews_csv,
    init_manifest,
    prepare_qgis_work,
    upsert_review,
)
from spatial_select import run_spatial_selection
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
    assert (
        sum(1 for f in result["features"] if f["properties"]["_review"]["candidate"])
        == 1
    )
    assert not dry_run(result)["eligible"]


def test_holes_and_invalid_geometries():
    outer = [
        [-63.20, -17.78],
        [-63.19, -17.78],
        [-63.19, -17.77],
        [-63.20, -17.77],
        [-63.20, -17.78],
    ]
    hole = [
        [-63.198, -17.778],
        [-63.198, -17.776],
        [-63.196, -17.776],
        [-63.196, -17.778],
        [-63.198, -17.778],
    ]
    f = fixture_poly([outer, hole])
    result = transform(f)
    assert result["geometry"]["type"] == "MultiPolygon"
    assert len(result["geometry"]["coordinates"][0]) == 2
    assert result["properties"]["@id"] == "way/1"
    assert result["properties"]["_normalized"]["area_m2"] is None

    with pytest.raises(ValueError):
        transform(fixture_poly([[[0, 0], [2, 2], [0, 2], [2, 0], [0, 0]]]))


def test_mixed_geometry_model_points_and_lines_are_not_polygonized():
    def confirmed(rec_id, entity_type, geom, codigo, tipo):
        return {
            "type": "Feature",
            "id": rec_id,
            "properties": {
                "@id": rec_id,
                "_review": {
                    "status": "confirmado",
                    "entity_type": entity_type,
                    "codigo": codigo,
                    "nombre": codigo,
                    "sede": "CU",
                    "tipo": tipo,
                    "evidence": "Fixture de prueba técnica",
                    "verified_at": "2026-12-02",
                },
            },
            "geometry": geom,
        }

    point = confirmed(
        "survey/CU-ENT01",
        "punto_interes",
        {"type": "Point", "coordinates": [-63.1949, -17.7744]},
        "CU-ENT01",
        "ENTRADA",
    )
    out_point = transform(point)
    assert out_point["geometry"]["type"] == "Point"
    assert out_point["properties"]["_normalized"]["area_m2"] is None

    line = confirmed(
        "survey/CU-V001",
        "via",
        {
            "type": "LineString",
            "coordinates": [
                [-63.1950, -17.7745],
                [-63.1945, -17.7745],
                [-63.1940, -17.7744],
            ],
        },
        "CU-V001",
        "SENDERO",
    )
    out_line = transform(line)
    assert out_line["geometry"]["type"] == "LineString"
    assert out_line["properties"]["_normalized"]["longitud_m"] > 0
    assert out_line["properties"]["_normalized"]["area_m2"] is None

    polygonized_line = confirmed(
        "survey/CU-V002",
        "via",
        {
            "type": "Polygon",
            "coordinates": [
                [
                    [-63.1950, -17.7745],
                    [-63.1945, -17.7745],
                    [-63.1945, -17.7744],
                    [-63.1950, -17.7744],
                    [-63.1950, -17.7745],
                ]
            ],
        },
        "CU-V002",
        "SENDERO",
    )
    with pytest.raises(ValueError):
        transform(polygonized_line)


def test_duplicate_osm_ids_rejected(tmp_path):
    outer = [
        [-63.20, -17.78],
        [-63.19, -17.78],
        [-63.19, -17.77],
        [-63.20, -17.77],
        [-63.20, -17.78],
    ]
    raw_file = tmp_path / "dup.geojson"
    write(
        raw_file,
        collection(
            [fixture_poly([outer], "way/10"), fixture_poly([outer], "way/10")], {}
        ),
    )
    report = validate(raw_file)
    assert report["invalid"] == 2
    assert report["duplicate_ids"] == ["way/10"]


def test_human_reviews_preserved_across_classify_runs(tmp_path):
    outer = [
        [-63.195, -17.775],
        [-63.194, -17.775],
        [-63.194, -17.774],
        [-63.195, -17.774],
        [-63.195, -17.775],
    ]
    raw_file = tmp_path / "raw.geojson"
    write(
        raw_file,
        collection(
            [
                fixture_poly(
                    [outer],
                    "way/100",
                    {"leisure": "pitch", "sport": "soccer", "name": "Cancha Demo"},
                ),
                fixture_poly(
                    [outer],
                    "way/200",
                    {"leisure": "swimming_pool", "name": "Piscina Privada"},
                ),
            ],
            {"copyright": "OpenStreetMap contributors, ODbL"},
        ),
    )

    manifest_file = tmp_path / "review_manifest.json"
    init_manifest(manifest_file)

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

    poly_file = tmp_path / "cancha.geojson"
    write(
        poly_file,
        {
            "type": "Feature",
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [-63.1950, -17.7750],
                        [-63.1940, -17.7750],
                        [-63.1940, -17.7740],
                        [-63.1950, -17.7740],
                        [-63.1950, -17.7750],
                    ],
                    [
                        [-63.1947, -17.7747],
                        [-63.1947, -17.7743],
                        [-63.1943, -17.7743],
                        [-63.1943, -17.7747],
                        [-63.1947, -17.7747],
                    ],
                ],
            },
            "properties": {},
        },
    )
    bldg_file = tmp_path / "coliseo.geojson"
    write(
        bldg_file,
        {
            "type": "Polygon",
            "coordinates": [
                [
                    [-63.1960, -17.7750],
                    [-63.1955, -17.7750],
                    [-63.1955, -17.7745],
                    [-63.1960, -17.7745],
                    [-63.1960, -17.7750],
                ]
            ],
        },
    )
    pt_file = tmp_path / "entrada.geojson"
    write(
        pt_file,
        {
            "type": "Point",
            "coordinates": [-63.1949, -17.7744],
        },
    )
    via_file = tmp_path / "sendero.geojson"
    write(
        via_file,
        {
            "type": "LineString",
            "coordinates": [
                [-63.1950, -17.7745],
                [-63.1945, -17.7745],
                [-63.1940, -17.7744],
            ],
        },
    )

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

    by_code = {f["properties"]["_normalized"]["codigo"]: f for f in conf_transformed["features"]}
    assert by_code["CU-CANCHA01"]["geometry"]["type"] == "MultiPolygon"
    assert by_code["CU-CANCHA01"]["properties"]["_normalized"]["area_m2"] > 0
    assert by_code["CU-ENT01"]["geometry"]["type"] == "Point"
    assert by_code["CU-ENT01"]["properties"]["_normalized"]["area_m2"] is None
    assert by_code["CU-V001"]["geometry"]["type"] == "LineString"
    assert by_code["CU-V001"]["properties"]["_normalized"]["area_m2"] is None
    assert by_code["CU-V001"]["properties"]["_normalized"]["longitud_m"] > 0

    dr = dry_run(conf_transformed)
    assert dr["eligible"] is True
    assert dr["by_layer"] == {"area": 1, "edificio": 1, "punto_interes": 1, "via": 1}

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


def test_import_digitized_geojson_from_qgis(tmp_path):
    manifest_file = tmp_path / "review_manifest.json"
    init_manifest(manifest_file)

    qgis_layer = tmp_path / "canchas_qgis.geojson"
    write(
        qgis_layer,
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "properties": {
                        "CODIGO": "CU-CANCHA99",
                        "NOMBRE": "Cancha Digitalizada Fixture",
                        "SEDE": "CU",
                        "TIPO": "CANCHA_MULTIPLE",
                        "MATERIAL": "cemento",
                        "ACCESO": "publico",
                        "ESTADO": "confirmado",
                        "EVIDENCIA": "Verificación técnica fixture",
                        "VERIFICADO": "2026-12-02",
                        "NOTA": "Digitalizado en QGIS",
                        "OSM_ID": "node/4062511758",
                        "GRUPO": 18,
                    },
                    "geometry": {
                        "type": "Polygon",
                        "coordinates": [
                            [
                                [-63.1950, -17.7750],
                                [-63.1945, -17.7750],
                                [-63.1945, -17.7745],
                                [-63.1950, -17.7745],
                                [-63.1950, -17.7750],
                            ]
                        ],
                    },
                }
            ],
        },
    )

    ids = import_digitized_geojson(
        qgis_layer, default_entity_type="area", default_reviewer="g18-rev1", manifest_path=manifest_file
    )
    assert ids == ["survey/CU-CANCHA99"]
    saved = read(manifest_file)["reviews"]["survey/CU-CANCHA99"]
    assert saved["status"] == "confirmado"
    assert saved["codigo"] == "CU-CANCHA99"
    assert saved["grupo_id"] == 18
    assert saved["osm_origin"] == "node/4062511758"

    # Reject wrong grupo_id
    bad_group = tmp_path / "bad_group.geojson"
    write(
        bad_group,
        {
            "type": "Feature",
            "properties": {"CODIGO": "CU-X1", "GRUPO": 99},
            "geometry": {
                "type": "Polygon",
                "coordinates": [
                    [
                        [-63.195, -17.775],
                        [-63.194, -17.775],
                        [-63.194, -17.774],
                        [-63.195, -17.774],
                        [-63.195, -17.775],
                    ]
                ],
            },
        },
    )
    with pytest.raises(ValueError):
        import_digitized_geojson(bad_group, manifest_path=manifest_file)


def test_spatial_selection_relations_validation_and_non_confirmation(tmp_path):
    # Boundary box roughly 1km x 1km in Santa Cruz de la Sierra
    boundary_coords = [
        [
            [-63.1950, -17.7780],
            [-63.1850, -17.7780],
            [-63.1850, -17.7700],
            [-63.1950, -17.7700],
            [-63.1950, -17.7780],
        ]
    ]
    boundaries_file = tmp_path / "boundaries.geojson"
    write(
        boundaries_file,
        {
            "type": "FeatureCollection",
            "features": [
                {
                    "type": "Feature",
                    "id": "way/90001",
                    "properties": {"@id": "way/90001", "name": "Limite Fixture"},
                    "geometry": {"type": "Polygon", "coordinates": boundary_coords},
                }
            ],
        },
    )

    sports_file = tmp_path / "sports.geojson"
    write(
        sports_file,
        collection(
            [
                # 1. Contained inside boundary
                fixture_poly(
                    [
                        [
                            [-63.1920, -17.7750],
                            [-63.1910, -17.7750],
                            [-63.1910, -17.7740],
                            [-63.1920, -17.7740],
                            [-63.1920, -17.7750],
                        ]
                    ],
                    "way/1",
                    {"leisure": "pitch", "name": "Dentro"},
                ),
                # 2. Intersects east edge (-63.1850)
                fixture_poly(
                    [
                        [
                            [-63.1855, -17.7750],
                            [-63.1845, -17.7750],
                            [-63.1845, -17.7740],
                            [-63.1855, -17.7740],
                            [-63.1855, -17.7750],
                        ]
                    ],
                    "way/2",
                    {"leisure": "pitch", "name": "Borde"},
                ),
                # 3. Near (~50m east of -63.1850: 0.0005 deg lon ~ 53m)
                {
                    "type": "Feature",
                    "id": "node/3",
                    "properties": {"@id": "node/3", "leisure": "stadium", "name": "Cerca"},
                    "geometry": {"type": "Point", "coordinates": [-63.1845, -17.7740]},
                },
                # 4. Far exterior (~2km away)
                {
                    "type": "Feature",
                    "id": "node/4",
                    "properties": {"@id": "node/4", "leisure": "pitch", "name": "Lejos"},
                    "geometry": {"type": "Point", "coordinates": [-63.1650, -17.7740]},
                },
            ],
            {"copyright": "OpenStreetMap contributors, ODbL"},
        ),
    )

    manifest_file = tmp_path / "review_manifest.json"
    init_manifest(manifest_file)
    before_manifest = read(manifest_file)

    work_dir = tmp_path / "qgis_work"
    report_path = tmp_path / "spatial_report.json"
    report = run_spatial_selection(
        sports_file,
        boundaries_file,
        buffer_m=150.0,
        manifest_path=manifest_file,
        work_dir=work_dir,
        report_path=report_path,
    )

    assert report["counts"] == {
        "contenido": 1,
        "intersectado": 1,
        "cercano": 1,
        "exterior": 1,
    }
    assert report["spatial_candidates_total"] == 3
    assert report["auto_confirmed"] == 0
    # Must NOT alter review_manifest.json
    assert read(manifest_file) == before_manifest

    cand_fc = read(work_dir / "spatial_candidates_work.geojson")
    assert len(cand_fc["features"]) == 3
    assert all(f["properties"]["ownership_confirmed"] is False for f in cand_fc["features"])
    assert (work_dir / "spatial_candidates_review.csv").exists()

    # Reject non-EPSG:4326 CRS
    bad_crs = tmp_path / "bad_crs.geojson"
    write(
        bad_crs,
        {
            "type": "FeatureCollection",
            "crs": {"type": "name", "properties": {"name": "EPSG:32720"}},
            "features": read(boundaries_file)["features"],
        },
    )
    with pytest.raises(ValueError):
        run_spatial_selection(sports_file, bad_crs, manifest_path=manifest_file, work_dir=work_dir, report_path=report_path)

    # Reject invalid bowtie boundary geometry
    bad_geom = tmp_path / "bad_boundary.geojson"
    write(
        bad_geom,
        {
            "type": "FeatureCollection",
            "features": [
                fixture_poly([[[0, 0], [2, 2], [0, 2], [2, 0], [0, 0]]], "way/999")
            ],
        },
    )
    with pytest.raises(ValueError):
        run_spatial_selection(sports_file, bad_geom, manifest_path=manifest_file, work_dir=work_dir, report_path=report_path)


def test_preview_html_uses_official_osm_url_and_error_handling(tmp_path):
    classified = tmp_path / "classified.geojson"
    write(
        classified,
        collection(
            [
                {
                    "type": "Feature",
                    "id": "node/4062511758",
                    "properties": {
                        "@id": "node/4062511758",
                        "name": "Estadio Universitario",
                        "_review": {"status": "pendiente", "candidate": True, "reason": "Indicio nominal"},
                    },
                    "geometry": {"type": "Point", "coordinates": [-63.1983, -17.7739]},
                }
            ],
            {},
        ),
    )
    preview_file = tmp_path / "preview.html"
    res = prepare_qgis_work(
        classified_path=classified,
        work_dir=tmp_path / "qgis_work",
        preview_path=preview_file,
    )
    assert res["tile_url"] == DEFAULT_PREVIEW_TILE_URL
    html_text = preview_file.read_text(encoding="utf-8")
    assert "https://tile.openstreetmap.org/{z}/{x}/{y}.png" in html_text
    assert 'name="referrer" content="strict-origin-when-cross-origin"' in html_text
    assert "tileerror" in html_text
    assert "window.location.protocol === 'file:'" in html_text


def test_export_rejects_empty_and_unconfirmed(tmp_path):
    with pytest.raises(ValueError):
        export(collection([], {}), tmp_path, fmt="geojson")

    outer = [
        [-63.195, -17.775],
        [-63.194, -17.775],
        [-63.194, -17.774],
        [-63.195, -17.774],
        [-63.195, -17.775],
    ]
    pending = collection([fixture_poly([outer], "way/99")], {})
    pending["features"][0]["properties"]["_review"] = {"status": "pendiente"}
    with pytest.raises(ValueError):
        export(pending, tmp_path, fmt="geojson")


def test_csv_review_import(tmp_path):
    csv_path = tmp_path / "reviews.csv"
    with csv_path.open("w", encoding="utf-8-sig", newline="") as fh:
        w = csv.DictWriter(
            fh,
            fieldnames=["record_id", "status", "entity_type", "notes", "reviewer", "grupo_id"],
        )
        w.writeheader()
        w.writerow(
            {
                "record_id": "way/999",
                "status": "descartado",
                "entity_type": "area",
                "notes": "Piscina privada",
                "reviewer": "g18-rev2",
                "grupo_id": "18",
            }
        )
    manifest_file = tmp_path / "manifest.json"
    count = import_reviews_csv(csv_path, manifest_file)
    assert count == 1
    assert read(manifest_file)["reviews"]["way/999"]["status"] == "descartado"


def test_preliminary_areas_and_duplicate_audit_on_real_osm():
    raw = read(RAW)
    by_id = {f["properties"]["@id"]: f for f in raw["features"]}

    # Verify exact reproducible EPSG:32720 preliminary areas on real geometries
    assert preliminary_area_m2(by_id["way/250692718"]["geometry"]) == 7122.07
    assert preliminary_area_m2(by_id["way/1210825968"]["geometry"]) == 1175.94
    assert preliminary_area_m2(by_id["way/1210825969"]["geometry"]) == 1175.94
    # Point must NEVER receive 0 m² — strictly None
    assert preliminary_area_m2(by_id["node/4062511758"]["geometry"]) is None

    # Verify way/1210825968 and way/1210825969 are distinct non-overlapping polygons
    from shapely.geometry import shape

    g1 = shape(by_id["way/1210825968"]["geometry"])
    g2 = shape(by_id["way/1210825969"]["geometry"])
    assert not g1.equals(g2)
    assert g1.intersection(g2).area == 0.0


def test_multi_source_deduplication_and_overpass_converter(tmp_path):
    outer = [
        [-63.145, -17.698],
        [-63.144, -17.698],
        [-63.144, -17.697],
        [-63.145, -17.697],
        [-63.145, -17.698],
    ]
    src1 = tmp_path / "src1.geojson"
    src2 = tmp_path / "src2.geojson"
    write(src1, collection([fixture_poly([outer], "way/1"), fixture_poly([outer], "way/2")], {}))
    write(src2, collection([fixture_poly([outer], "way/2"), fixture_poly([outer], "way/3")], {}))

    _, combined, meta = load_deduplicated_sports_sources(src1, [src2])
    assert len(combined) == 3
    assert meta[1]["duplicates_skipped"] == 1

    # Verify Overpass query and JSON->GeoJSON converter
    q = build_overpass_query()
    assert "-17.703,-63.152,-17.692,-63.138" in q
    assert 'leisure"="pitch"' in q
    gj = overpass_json_to_geojson(
        {
            "elements": [
                {
                    "type": "node",
                    "id": 42,
                    "lat": -17.698,
                    "lon": -63.145,
                    "tags": {"leisure": "pitch", "sport": "soccer"},
                }
            ]
        },
        "2026-12-02T00:00:00Z",
    )
    assert len(gj["features"]) == 1
    assert gj["features"][0]["properties"]["@id"] == "node/42"

    # Real regression: original 21 candidates (without extra sources)
    if BOUNDARIES_RAW.exists():
        rep_orig = run_spatial_selection(
            RAW,
            BOUNDARIES_RAW,
            extra_sports_paths=[],
            manifest_path=tmp_path / "m.json",
            work_dir=tmp_path / "w_orig",
            report_path=tmp_path / "r_orig.json",
        )
        assert rep_orig["counts"]["contenido"] == 11
        assert rep_orig["counts"]["cercano"] == 10
        assert rep_orig["spatial_candidates_total"] == 21

        # With El Vallecito raw if extracted
        if VALLECITO_RAW.exists():
            rep_all = run_spatial_selection(
                RAW,
                BOUNDARIES_RAW,
                extra_sports_paths=[VALLECITO_RAW],
                manifest_path=tmp_path / "m.json",
                work_dir=tmp_path / "w_all",
                report_path=tmp_path / "r_all.json",
            )
            assert rep_all["spatial_candidates_total"] >= 21
            assert rep_all["total_sports_evaluated"] == 515 + len(read(VALLECITO_RAW)["features"])

