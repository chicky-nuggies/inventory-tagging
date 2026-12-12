from langfuse import Langfuse

from app.config import Settings


def create_langfuse_client(settings: Settings) -> Langfuse:
    """The one Langfuse client for the app, created in the lifespan.

    Disabled unless both keys are set in settings, so a deployment without
    Langfuse still runs and every observation is a no-op. Credentials come from
    settings, not the process environment, because pydantic-settings loads
    backend/.env without exporting it.
    """
    enabled = bool(settings.langfuse_public_key and settings.langfuse_secret_key)
    return Langfuse(
        public_key=settings.langfuse_public_key or None,
        secret_key=settings.langfuse_secret_key or None,
        base_url=settings.langfuse_base_url,
        environment=settings.langfuse_environment,
        tracing_enabled=enabled,
    )
