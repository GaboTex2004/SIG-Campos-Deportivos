from fastapi import APIRouter, Depends
from sqlalchemy.orm import Session
from app.core.database import get_db, schema_pending

router = APIRouter(tags=["Cartografía"])
@router.get("/puntos-interes")
@router.get("/vias")
@router.get("/mapa/geojson")
def layers(db: Session = Depends(get_db)):
    return schema_pending(db)
