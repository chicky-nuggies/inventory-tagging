from typing import Annotated

import instructor
from fastapi import Depends, HTTPException, status

from app.config import Settings, get_settings


def get_instructor_client(
    settings: Annotated[Settings, Depends(get_settings)],
) -> instructor.Instructor:
    # Instructor does not read the environment, so pass the key from settings.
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
