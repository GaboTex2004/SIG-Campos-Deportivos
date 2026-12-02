from fastapi import HTTPException

def unavailable(code: str, message: str):
    raise HTTPException(503, detail={"code": code, "message": message})
