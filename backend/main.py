import math
from datetime import date as Date
from typing import Optional

from fastapi import Depends, FastAPI, HTTPException, Query
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy.orm import Session

import crud
import schemas
from database import get_db

app = FastAPI(title="词汇数据管理平台 API", version="1.0.0")

# CORS: allow browser to call API directly when opening index.html as a file
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)


# --- Health check ---
@app.get("/health")
def health():
    return {"status": "ok"}


# --- Domain counts ---
@app.get("/domains/counts", response_model=schemas.DomainCountsResponse)
def get_domain_counts(db: Session = Depends(get_db)):
    counts = crud.get_domain_counts(db)
    total = sum(c["count"] for c in counts)
    return {"counts": counts, "total": total}


# --- Records: list + search + filter ---
@app.get("/records", response_model=schemas.RecordsResponse)
def get_records(
    domain:    Optional[str]  = Query(None, description="Domain code, e.g. '01'"),
    keyword:   Optional[str]  = Query(None, description="Keyword to search in en/ar/es/ja/zh"),
    date_from: Optional[Date] = Query(None, description="Filter by date >= (YYYY-MM-DD)"),
    date_to:   Optional[Date] = Query(None, description="Filter by date <= (YYYY-MM-DD)"),
    page:      int            = Query(1, ge=1),
    limit:     int            = Query(50, ge=1, le=500),
    db: Session = Depends(get_db),
):
    records, total = crud.get_records(db, domain, keyword, date_from, date_to, page, limit)
    return {
        "data":  records,
        "total": total,
        "page":  page,
        "limit": limit,
        "pages": math.ceil(total / limit) if total else 0,
    }


# --- Create record ---
@app.post("/records", response_model=schemas.VocabularyOut, status_code=201)
def create_record(data: schemas.VocabularyCreate, db: Session = Depends(get_db)):
    try:
        return crud.create_record(db, data)
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))


# --- Update record ---
@app.put("/records/{record_id}", response_model=schemas.VocabularyOut)
def update_record(
    record_id: int, data: schemas.VocabularyUpdate, db: Session = Depends(get_db)
):
    record = crud.update_record(db, record_id, data)
    if not record:
        raise HTTPException(status_code=404, detail="Record not found")
    return record


# --- Delete record ---
@app.delete("/records/{record_id}")
def delete_record(record_id: int, db: Session = Depends(get_db)):
    success = crud.delete_record(db, record_id)
    if not success:
        raise HTTPException(status_code=404, detail="Record not found")
    return {"message": "Deleted successfully", "id": record_id}
