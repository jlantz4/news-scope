"""Bearer token authentication dependency for state-changing endpoints."""
import json

from fastapi import Depends, HTTPException, Request, status

from .config import Settings, get_settings


async def require_api_token(
    request: Request, settings: Settings = Depends(get_settings)
):
    if request.method in ("GET", "HEAD", "OPTIONS"):
        return

    token = settings.API_TOKEN
    if not token:
        return

    auth_header = request.headers.get("Authorization", "")
    if auth_header == f"Bearer {token}":
        return

    body_token = None
    content_type = request.headers.get("content-type", "")

    if "application/x-www-form-urlencoded" in content_type or "multipart/form-data" in content_type:
        form = await request.form()
        body_token = form.get("api_token")
    else:
        try:
            raw = await request.body()
            if raw:
                body = json.loads(raw)
                if isinstance(body, dict):
                    body_token = body.get("api_token")
        except Exception:
            pass

    if body_token == token:
        return

    raise HTTPException(
        status_code=status.HTTP_401_UNAUTHORIZED,
        detail="Unauthorized - invalid or missing API token",
    )
