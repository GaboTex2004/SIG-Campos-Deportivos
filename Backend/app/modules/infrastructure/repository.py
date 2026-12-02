from app.core.database import schema_pending

def list_infrastructure(db, filters, layer="area"):
    # Fail closed until the official schema and publication criteria are available.
    schema_pending(db)
