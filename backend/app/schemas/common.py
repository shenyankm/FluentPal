from typing import Any

from pydantic import BaseModel


class APIEnvelope(BaseModel):
    code: int = 0
    message: str = "ok"
    data: Any = None
    trace_id: str | None = None
