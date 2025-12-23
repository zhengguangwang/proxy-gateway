from pydantic import BaseModel, Field
from typing import Optional
from uuid import uuid4


class RouteRule(BaseModel):
    id: str = Field(default_factory=lambda: str(uuid4()))
    source_url: str
    target_url: str
    description: str
    enabled: bool = True
    priority: int = 100
    created_at: Optional[float] = None
    updated_at: Optional[float] = None

