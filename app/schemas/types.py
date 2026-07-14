from typing import Annotated, Any

from pydantic import BeforeValidator


def _as_str(value: Any) -> Any:
    """Coerce UUID (and similar) values from Postgres/SQLAlchemy into strings."""
    if value is None:
        return value
    return str(value)


StrId = Annotated[str, BeforeValidator(_as_str)]
