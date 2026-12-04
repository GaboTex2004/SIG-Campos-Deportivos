# Reconciliación OSM vs digitalización manual (Grupo 18)

> **Advertencia:** la coincidencia espacial es referencial. No confirma pertenencia UAGRM.

- Registros digitalizados comparados: **15**
- Elementos OSM comparados: **534**
- Método: Intersección/IoU y distancia en EPSG:32720 (WGS84 / UTM 20S).

## Resumen por relación

| Relación | Registros |
|---|---:|
| `cercano_10m` | 1 |
| `cercano_50m` | 1 |
| `coincide` | 8 |
| `sin_coincidencia` | 2 |
| `solapa_parcial` | 1 |
| `solapa_principal` | 2 |

## Detalle

| Código | Tipo | Área m² | Mejor OSM | Nombre OSM | IoU | Dist. m | Relación |
|---|---|---:|---|---|---:|---:|---|
| CAMPUS-CANCHA01 | area | 4391.33 | way/310183794 | — | 0.723 | 0.00 | `coincide` |
| CU-ESTADIO01 | area | 8915.29 | way/250692718 | — | 0.790 | 0.00 | `coincide` |
| CU-CANCHA01 | area | 428.59 | way/1210825969 | — | 0.364 | 0.00 | `solapa_principal` |
| CU-CANCHA02 | area | 402.14 | way/1210825968 | — | 0.342 | 0.00 | `solapa_principal` |
| CU-CANCHA03 | area | 586.94 | way/1210825959 | — | 0.701 | 0.00 | `coincide` |
| CU-CANCHA04 | area | 399.79 | way/1210826005 | — | 0.510 | 0.00 | `coincide` |
| CU-CANCHA05 | area | 2138.14 | way/315893186 | — | 0.735 | 0.00 | `coincide` |
| CU-CANCHA06 | area | 1036.02 | way/250729700 | — | 0.603 | 0.00 | `coincide` |
| CU-CANCHA07 | area | 1367.52 | way/576077688 | — | 0.883 | 0.00 | `coincide` |
| CU-GIM01 | edificio | 692.85 | way/403957514 | — | 0.000 | 82.31 | `sin_coincidencia` |
| CU-FITNESS01 | area | 117.17 | way/1210826005 | — | 0.085 | 0.00 | `solapa_parcial` |
| CU-FITNESS02 | area | 415.34 | way/576077688 | — | 0.000 | 4.87 | `cercano_10m` |
| CAMPUS-POLI01 | area | 1628.72 | way/310141580 | Cancha Municipal | 0.849 | 0.00 | `coincide` |
| CU-POLI01 | edificio | 3939.67 | way/250692718 | — | 0.000 | 13.79 | `cercano_50m` |
| CAMPUS-CANCHA02 | area | 1518.55 | way/310141580 | Cancha Municipal | 0.000 | 166.85 | `sin_coincidencia` |

## Cómo usar este informe

1. Revisar los registros con relación `sin_coincidencia` o `cercano_*`: pueden ser
   instalaciones no mapeadas en OSM y requerir evidencia de campo.
2. Revisar `solapa_parcial`: puede haber duplicados o digitalizaciones imprecisas.
3. No cambiar el estado del manifiesto solo por coincidir con OSM.
