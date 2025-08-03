from fastapi import Header, HTTPException, Depends
from app.core.config import settings

async def verify_api_key(api_key: str = Header(..., alias="X-API-Key")):
    if api_key != settings.api_key:
        raise HTTPException(
            status_code=401,
            detail="Invalid API Key"
        )
    return api_key