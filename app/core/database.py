"""
데이터베이스 설정 및 연결 관리
"""

from sqlalchemy import create_engine
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker, Session
from app.core.config import get_settings

settings = get_settings()

# 데이터베이스 엔진 생성
engine = create_engine(settings.database_url, echo=settings.debug)

# 세션 팩토리 생성
SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

# ORM Base 클래스
Base = declarative_base()


def get_db() -> Session:
    """데이터베이스 세션 의존성 주입"""
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    """데이터베이스 테이블 초기화"""
    # 모델 import (테이블 생성을 위해 필요)
    from app.models import Cafe, Menu, ReviewAnalysisCache
    Base.metadata.create_all(bind=engine)
