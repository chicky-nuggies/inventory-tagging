from typing import Annotated

import instructor
from fastapi import Depends, HTTPException, status

from app.config import Settings, get_settings


def get_instructor_client(
    settings: Annotated[Settings, Depends(get_settings)],
) -> instructor.Instructor:
    # Pass the key from settings. If it is empty, Instructor falls back to the
    # OPENROUTER_API_KEY environment variable; with neither set, building the
    # client raises and the request gets a 502.
    # The pinned provider routing is sent with each request in service.identify_items,
    # where the request itself is built.
    try:
        return instructor.from_provider(
            f"openrouter/{settings.openrouter_model}",
            mode=instructor.Mode.JSON_SCHEMA,
            api_key=settings.openrouter_api_key,
        )
    except Exception as exc:
        raise HTTPException(
            status_code=status.HTTP_502_BAD_GATEWAY,
            detail="Tagging model is not configured",
        ) from exc
