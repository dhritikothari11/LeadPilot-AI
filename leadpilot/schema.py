from typing import Literal
from pydantic import BaseModel, ConfigDict, Field

class Qualification(BaseModel):
    model_config = ConfigDict(extra='forbid', strict=True)
    need: Literal['website','app','automation','marketing','other'] | None = None
    budget_inr: int | None = Field(default=None, ge=0, le=100_000_000)
    timeline_days: int | None = Field(default=None, ge=0, le=3650)
    decision_maker: bool | None = None
    company: str | None = Field(default=None, max_length=120)
    location: str | None = Field(default=None, max_length=120)
    intent: Literal['buying','browsing','irrelevant','unknown'] = 'unknown'
    sensitive: bool = False

class LeadInput(BaseModel):
    source: Literal['instagram','website']
    event_id: str = Field(min_length=1,max_length=120)
    message: str = Field(min_length=1,max_length=8000)
    email: str | None = None
    phone: str | None = None
    handle: str | None = None
    name: str | None = None
