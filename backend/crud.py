import datetime
from typing import Optional

from sqlalchemy import func, and_, or_
from sqlalchemy.orm import Session

import models
import schemas


def get_domain_counts(db: Session) -> list[dict]:
    """Returns count per domain_code. Includes all 11 domains even if count=0."""
    rows = (
        db.query(
            models.Vocabulary.domain,
            models.Vocabulary.domain_code,
            func.count(models.Vocabulary.id).label("count"),
        )
        .group_by(models.Vocabulary.domain_code, models.Vocabulary.domain)
        .all()
    )
    result_map = {r.domain_code: {"domain": r.domain, "count": r.count} for r in rows}
    output = []
    for name, code in schemas.DOMAIN_MAP.items():
        entry = result_map.get(code, {"domain": name, "count": 0})
        output.append({"domain": name, "domain_code": code, "count": entry["count"]})
    return output


def get_records(
    db: Session,
    domain_code: Optional[str],
    keyword: Optional[str],
    date_from: Optional[datetime.date],
    date_to: Optional[datetime.date],
    page: int,
    limit: int,
) -> tuple[list, int]:
    """Returns (records, total_count) with all filters applied."""
    q = db.query(models.Vocabulary)

    if domain_code:
        q = q.filter(models.Vocabulary.domain_code == domain_code)

    if keyword:
        kw = f"%{keyword}%"
        q = q.filter(
            or_(
                models.Vocabulary.en.like(kw),
                models.Vocabulary.ar.like(kw),
                models.Vocabulary.es.like(kw),
                models.Vocabulary.ja.like(kw),
                models.Vocabulary.zh.like(kw),
            )
        )

    if date_from:
        q = q.filter(models.Vocabulary.date >= date_from)
    if date_to:
        q = q.filter(models.Vocabulary.date <= date_to)

    total = q.count()
    records = (
        q.order_by(models.Vocabulary.id)
        .offset((page - 1) * limit)
        .limit(limit)
        .all()
    )
    return records, total


def _generate_id(db: Session, domain_code: str, year: int) -> int:
    """Generate next available ID for the given domain+year combination."""
    yy = year % 100                       # 2026 → 26
    code = int(domain_code)              # "01" → 1
    range_min = yy * 100_000_000 + code * 1_000_000 + 1
    range_max = yy * 100_000_000 + code * 1_000_000 + 999_999

    max_id = (
        db.query(func.max(models.Vocabulary.id))
        .filter(
            and_(
                models.Vocabulary.id >= range_min,
                models.Vocabulary.id <= range_max,
            )
        )
        .scalar()
    )

    if max_id is None:
        return range_min          # First record: sequence = 000001
    if max_id >= range_max:
        raise ValueError(
            f"Domain {domain_code} has reached the maximum record limit for year {year}"
        )
    return max_id + 1


def create_record(db: Session, data: schemas.VocabularyCreate) -> models.Vocabulary:
    domain_code = schemas.DOMAIN_MAP[data.domain]
    record_date = data.date or datetime.date.today()
    year = record_date.year
    new_id = _generate_id(db, domain_code, year)

    record = models.Vocabulary(
        id          = new_id,
        domain      = data.domain,
        domain_code = domain_code,
        en          = data.en,
        ar          = data.ar,
        es          = data.es,
        ja          = data.ja,
        zh          = data.zh,
        date        = record_date,
    )
    db.add(record)
    db.commit()
    db.refresh(record)
    return record


def update_record(
    db: Session, record_id: int, data: schemas.VocabularyUpdate
) -> Optional[models.Vocabulary]:
    record = (
        db.query(models.Vocabulary)
        .filter(models.Vocabulary.id == record_id)
        .first()
    )
    if not record:
        return None
    for field, value in data.model_dump(exclude_unset=True).items():
        setattr(record, field, value)
    db.commit()
    db.refresh(record)
    return record


def delete_record(db: Session, record_id: int) -> bool:
    record = (
        db.query(models.Vocabulary)
        .filter(models.Vocabulary.id == record_id)
        .first()
    )
    if not record:
        return False
    db.delete(record)
    db.commit()
    return True
