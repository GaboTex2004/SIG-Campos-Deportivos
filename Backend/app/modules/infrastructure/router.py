from typing import Annotated
from fastapi import APIRouter, Depends, Query, Path
from sqlalchemy.orm import Session
from app.core.database import get_db
from .schemas import Filters
from .repository import list_infrastructure

router = APIRouter(tags=["Infraestructura"])
@router.get("/areas")
def areas(filters: Annotated[Filters, Query()], db: Session = Depends(get_db)):
    return list_infrastructure(db, filters)

@router.get("/edificios")
def edificios(filters: Annotated[Filters, Query()], db: Session = Depends(get_db)):
    return list_infrastructure(db, filters, "edificio")

@router.get("/areas/{codigo}")
def area(codigo: Annotated[str, Path(pattern=r"^[A-Z0-9-]+$", max_length=80)], db: Session = Depends(get_db)):
    return list_infrastructure(db, {"codigo": codigo})
