from sqlalchemy import BigInteger, Column, String, Text, Date, DateTime
from sqlalchemy.sql import func
from database import Base


class Vocabulary(Base):
    __tablename__ = "vocabulary"

    id          = Column(BigInteger, primary_key=True, index=True)
    domain      = Column(String(20), nullable=False, index=True)
    domain_code = Column(String(2),  nullable=False, index=True)
    en          = Column(Text, nullable=True)
    ar          = Column(Text, nullable=True)
    es          = Column(Text, nullable=True)
    ja          = Column(Text, nullable=True)
    zh          = Column(Text, nullable=True)
    date        = Column(Date, nullable=False, server_default=func.curdate())
    created_at  = Column(DateTime, server_default=func.now())
    updated_at  = Column(DateTime, server_default=func.now(), onupdate=func.now())
