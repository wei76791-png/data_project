from pydantic import BaseModel, field_validator
from datetime import date as Date
from typing import Optional, Union

# --- Domain registry (single source of truth) ---
DOMAIN_MAP = {
    "医疗":  "01", "制造业": "02", "能源": "03",
    "法律":  "04", "国际":   "05", "教育": "06",
    "金融":  "07", "科技":   "08", "汽车": "09",
    "体育":  "10", "游戏":   "11",
}
DOMAINS = list(DOMAIN_MAP.keys())


# --- Response schemas ---
class VocabularyOut(BaseModel):
    id:          int
    domain:      str
    domain_code: str
    en:          Optional[str] = None
    ar:          Optional[str] = None
    es:          Optional[str] = None
    ja:          Optional[str] = None
    zh:          Optional[str] = None
    date:        Optional[Date] = None

    model_config = {"from_attributes": True}


class DomainCount(BaseModel):
    domain:      str
    domain_code: str
    count:       int


class DomainCountsResponse(BaseModel):
    counts: list[DomainCount]
    total:  int


class RecordsResponse(BaseModel):
    data:  list[VocabularyOut]
    total: int
    page:  int
    limit: int
    pages: int


# --- Request schemas ---
class VocabularyCreate(BaseModel):
    domain: str
    en:     Optional[str] = None
    ar:     Optional[str] = None
    es:     Optional[str] = None
    ja:     Optional[str] = None
    zh:     Optional[str] = None
    date:   Optional[Date] = None

    @field_validator('domain')
    @classmethod
    def domain_must_be_valid(cls, v):
        if v not in DOMAIN_MAP:
            raise ValueError(f"domain must be one of: {DOMAINS}")
        return v


class VocabularyUpdate(BaseModel):
    en:   Optional[str] = None
    ar:   Optional[str] = None
    es:   Optional[str] = None
    ja:   Optional[str] = None
    zh:   Optional[str] = None
    date: Optional[Date] = None
    # domain is NOT updatable — the ID encodes the domain permanently
