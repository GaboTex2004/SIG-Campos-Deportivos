# Contrato de base de datos pendiente
No se recibió SQL oficial completo de los 22 grupos. migrations y seeds no contienen SQL inventado. No hay migraciones remotas ejecutadas ni registros ficticios.
Entidades objetivo: grupo, sede, area, edificio, unidad, tipo_area, tipo_punto, tipo_via, punto_interes, via, via_nodo, foto. geom EPSG:4326; MultiPolygon/Point/LineString; superficies geography, códigos únicos, FK, auditoría, grupo_id y GiST según contrato oficial.
Recibir/versionar/revisar SQL, comprobar columnas, permisos de lectura y criterios de publicación antes de implementar repositories. La API solo ejecuta SELECT 1 para salud; los datos devuelven SCHEMA_PENDING tras comprobar conexión.
No se concede acceso a conexiones privilegiadas desde el frontend. Usar rol de lectura y permisos mínimos. Escrituras solo por ETL revisado y autorizado, no en esta fase.
